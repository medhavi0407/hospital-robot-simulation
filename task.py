"""
task.py
Defines a hospital Task and its priority levels.
"""

from dataclasses import dataclass, field
from enum import IntEnum
import itertools
import time


class Priority(IntEnum):
    LOW    = 1
    MEDIUM = 2
    HIGH   = 3   # STAT / emergency


PRIORITY_COLORS = {
    Priority.LOW:    (100, 180, 100),   # green
    Priority.MEDIUM: (220, 160,  50),   # amber
    Priority.HIGH:   (210,  50,  50),   # red
}

PRIORITY_LABELS = {
    Priority.LOW:    "Routine",
    Priority.MEDIUM: "Urgent",
    Priority.HIGH:   "STAT",
}

_id_counter = itertools.count(1)


@dataclass
class Task:
    task_type:   str          # e.g. "Specimen Delivery", "Medicine Transport"
    source:      str          # room name
    destination: str          # room name
    priority:    Priority

    # set automatically
    task_id:     int          = field(default_factory=lambda: next(_id_counter))
    created_at:  float        = field(default_factory=time.time)
    assigned_to: int | None   = None   # robot id
    completed:   bool         = False
    started_at:  float | None = None
    finished_at: float | None = None

    @property
    def age(self) -> float:
        return time.time() - self.created_at

    def __str__(self):
        p = PRIORITY_LABELS[self.priority]
        return f"[T{self.task_id}] {p} | {self.task_type}: {self.source}→{self.destination}"


# ── Preset task templates for random generation ──────────────────────────────
TASK_TEMPLATES = [
    ("Specimen Delivery",   "ICU",      "Lab"),
    ("Specimen Delivery",   "OPD",      "Lab"),
    ("Medicine Transport",  "Pharmacy", "ICU"),
    ("Medicine Transport",  "Pharmacy", "Ward A"),
    ("Medicine Transport",  "Pharmacy", "Ward B"),
    ("Equipment Move",      "Surgery",  "ICU"),
    ("Waste Disposal",      "Ward A",   "Morgue"),
    ("Waste Disposal",      "Ward B",   "Morgue"),
    ("Patient Records",     "Reception","OPD"),
    ("Blood Transport",     "Lab",      "ER"),
    ("Linen Delivery",      "Reception","Ward A"),
    ("X-Ray Transport",     "Radiology","Surgery"),
]
