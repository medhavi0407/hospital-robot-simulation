"""
nlp_parser.py
Rule-based NLP parser — no API needed, works offline.
Parses natural language input into structured Task objects.

Examples it handles:
  "Deliver blood samples from ICU to lab urgently"
  "Send medicine to Ward A immediately"
  "Clean Ward B, no rush"
  "Transport equipment from surgery to ICU stat"
  "Take specimens from OPD to radiology"
"""

import re
from task import Task, Priority, PRIORITY_LABELS
from hospital_map import ROOMS

# ── Room aliases ──────────────────────────────────────────────────────────────
# Maps keywords → canonical room name
ROOM_ALIASES = {
    "icu":          "ICU",
    "intensive care": "ICU",
    "intensive":    "ICU",
    "opd":          "OPD",
    "outpatient":   "OPD",
    "out patient":  "OPD",
    "pharmacy":     "Pharmacy",
    "pharma":       "Pharmacy",
    "medicines":    "Pharmacy",
    "ward a":       "Ward A",
    "ward-a":       "Ward A",
    "warda":        "Ward A",
    "ward b":       "Ward B",
    "ward-b":       "Ward B",
    "wardb":        "Ward B",
    "lab":          "Lab",
    "laboratory":   "Lab",
    "pathology":    "Lab",
    "er":           "ER",
    "emergency":    "ER",
    "emergency room": "ER",
    "radiology":    "Radiology",
    "xray":         "Radiology",
    "x-ray":        "Radiology",
    "x ray":        "Radiology",
    "imaging":      "Radiology",
    "surgery":      "Surgery",
    "operation":    "Surgery",
    "ot":           "Surgery",
    "operation theatre": "Surgery",
    "reception":    "Reception",
    "front desk":   "Reception",
    "morgue":       "Morgue",
    "mortuary":     "Morgue",
}

# ── Priority keywords ─────────────────────────────────────────────────────────
HIGH_KEYWORDS   = ["stat", "immediately", "urgent", "emergency", "asap",
                   "right now", "critical", "now", "rush", "fast", "quick"]
MEDIUM_KEYWORDS = ["soon", "when possible", "priority", "important", "needed"]
LOW_KEYWORDS    = ["routine", "no rush", "whenever", "low priority",
                   "not urgent", "normal", "regular", "later"]

# ── Task type keywords ────────────────────────────────────────────────────────
TASK_TYPES = {
    "Specimen Delivery":  ["specimen", "sample", "blood sample", "blood", "urine",
                           "swab", "culture", "biopsy", "test sample"],
    "Medicine Transport": ["medicine", "medication", "drug", "drugs", "tablet",
                           "injection", "dose", "prescription", "meds"],
    "Equipment Move":     ["equipment", "machine", "device", "ventilator",
                           "monitor", "wheelchair", "stretcher", "bed", "tool"],
    "Waste Disposal":     ["waste", "dispose", "garbage", "biomedical",
                           "biohazard", "trash", "linen", "dirty"],
    "Patient Records":    ["record", "file", "report", "document", "paperwork",
                           "form", "chart", "folder"],
    "Blood Transport":    ["blood bag", "blood bank", "transfusion", "plasma",
                           "platelets"],
    "X-Ray Transport":    ["xray", "x-ray", "x ray", "scan", "mri", "ct scan",
                           "imaging result", "film"],
    "Delivery":           ["deliver", "send", "take", "bring", "transport",
                           "carry", "move", "transfer", "shift"],
}


# ── Main parser ───────────────────────────────────────────────────────────────

def parse(text: str) -> tuple[Task | None, str]:
    """
    Parse a natural language string into a Task.
    Returns (Task, feedback_message) or (None, error_message).
    """
    text_lower = text.lower().strip()

    if not text_lower:
        return None, "Please type a task description."

    # 1. Detect priority
    priority = _detect_priority(text_lower)

    # 2. Detect task type
    task_type = _detect_task_type(text_lower)

    # 3. Detect rooms
    rooms_found = _detect_rooms(text_lower)

    # 4. Assign source / destination
    source, destination = _assign_rooms(text_lower, rooms_found)

    if source is None or destination is None:
        if len(rooms_found) == 0:
            return None, "❌ Couldn't find any room names. Try: 'Deliver medicine from Pharmacy to ICU'"
        if len(rooms_found) == 1:
            return None, f"❌ Only found one room ({rooms_found[0]}). Please mention both source and destination."
        return None, "❌ Couldn't figure out source and destination. Be more specific."

    if source == destination:
        return None, "❌ Source and destination can't be the same room."

    # 5. Build task
    task = Task(
        task_type=task_type,
        source=source,
        destination=destination,
        priority=priority,
    )

    p_label = PRIORITY_LABELS[priority]
    feedback = f"✓ Parsed: [{p_label}] {task_type} from {source} to {destination}"
    return task, feedback


# ── Helpers ───────────────────────────────────────────────────────────────────

def _detect_priority(text: str) -> Priority:
    for kw in HIGH_KEYWORDS:
        if kw in text:
            return Priority.HIGH
    for kw in MEDIUM_KEYWORDS:
        if kw in text:
            return Priority.MEDIUM
    for kw in LOW_KEYWORDS:
        if kw in text:
            return Priority.LOW
    return Priority.MEDIUM   # default


def _detect_task_type(text: str) -> str:
    for ttype, keywords in TASK_TYPES.items():
        for kw in keywords:
            if kw in text:
                return ttype
    return "Delivery"   # generic fallback


def _detect_rooms(text: str) -> list[str]:
    """Return list of canonical room names found in text (in order of appearance)."""
    found = []
    seen  = set()

    # Sort aliases longest-first so "ward a" matches before "ward"
    sorted_aliases = sorted(ROOM_ALIASES.keys(), key=len, reverse=True)

    for alias in sorted_aliases:
        if alias in text:
            canonical = ROOM_ALIASES[alias]
            if canonical not in seen:
                # record position for ordering
                pos = text.index(alias)
                found.append((pos, canonical))
                seen.add(canonical)

    # return sorted by position in text
    found.sort(key=lambda x: x[0])
    return [r for _, r in found]


def _assign_rooms(text: str, rooms: list[str]) -> tuple[str | None, str | None]:
    """
    Try to assign source and destination intelligently.
    Uses preposition clues: 'from X to Y', 'X to Y', etc.
    """
    if len(rooms) < 2:
        return (rooms[0] if rooms else None), None

    # Look for explicit "from X to Y" pattern
    from_match = re.search(r'\bfrom\b', text)
    to_match   = re.search(r'\bto\b',   text)

    if from_match and to_match:
        from_pos = from_match.start()
        to_pos   = to_match.start()

        # room closest after "from" = source
        # room closest after "to"   = destination
        after_from = [(r, text.index(_alias_for(r, text))) for r in rooms
                      if _alias_for(r, text) and text.index(_alias_for(r, text)) > from_pos]
        after_to   = [(r, text.index(_alias_for(r, text))) for r in rooms
                      if _alias_for(r, text) and text.index(_alias_for(r, text)) > to_pos]

        source = min(after_from, key=lambda x: x[1])[0] if after_from else rooms[0]
        dest   = min(after_to,   key=lambda x: x[1])[0] if after_to   else rooms[1]

        if source != dest:
            return source, dest

    # Fallback: first room = source, second = destination
    return rooms[0], rooms[1]


def _alias_for(canonical: str, text: str) -> str | None:
    """Find which alias of a canonical room name appears in text."""
    for alias, canon in ROOM_ALIASES.items():
        if canon == canonical and alias in text:
            return alias
    return None
