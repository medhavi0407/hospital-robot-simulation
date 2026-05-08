"""
hospital_map.py
Defines the hospital grid, rooms, and walkable corridors.
Grid cell size = 20px. Grid = 60 cols x 40 rows (1200x800 window).
"""

CELL = 20          # pixels per grid cell
COLS = 60
ROWS = 40

# ── Colour palette ──────────────────────────────────────────────────────────
C_BG         = (245, 245, 250)   # off-white background
C_WALL       = (60,  70,  90)    # dark-blue walls
C_CORRIDOR   = (210, 215, 225)   # light-grey corridors
C_ROOM       = (180, 210, 240)   # soft-blue rooms
C_ROOM_LABEL = (30,  50,  90)    # room text
C_GRID       = (220, 222, 228)   # faint grid lines

# ── Room definitions ─────────────────────────────────────────────────────────
# Each room: { name, grid rect (col, row, w, h), colour override (optional) }
ROOMS = [
    {"name": "ICU",        "rect": (1,  1,  10, 7),  "color": (255, 200, 200)},
    {"name": "OPD",        "rect": (1, 11,  10, 7),  "color": (200, 240, 200)},
    {"name": "Pharmacy",   "rect": (1, 21,  10, 7),  "color": (255, 240, 180)},
    {"name": "Ward A",     "rect": (1, 31,  10, 7),  "color": (210, 195, 255)},

    {"name": "Lab",        "rect": (49, 1,  10, 7),  "color": (255, 220, 180)},
    {"name": "Radiology",  "rect": (49, 11, 10, 7),  "color": (180, 235, 255)},
    {"name": "Ward B",     "rect": (49, 21, 10, 7),  "color": (210, 195, 255)},
    {"name": "Morgue",     "rect": (49, 31, 10, 7),  "color": (200, 200, 200)},

    {"name": "ER",         "rect": (24, 1,  12, 7),  "color": (255, 170, 170)},
    {"name": "Surgery",    "rect": (24, 31, 12, 7),  "color": (170, 220, 255)},
    {"name": "Reception",  "rect": (24, 17, 12, 6),  "color": (240, 240, 200)},
]

# ── Corridor spines (horizontal + vertical strips on the grid) ──────────────
# Format: (col, row, w, h)  — these are walkable cells
CORRIDORS = [
    # Horizontal main spine (mid height ~row 9-10)
    (0, 9,  60, 2),
    # Horizontal lower spine (row 27-28)
    (0, 27, 60, 2),
    # Vertical central spine (col 22-24)
    (22, 0, 3, 40),
    # Vertical right spine (col 47-49)
    (47, 0, 3, 40),
    # Vertical left spine (col 10-12)
    (10, 0, 3, 40),
]

def room_center(room: dict) -> tuple[int, int]:
    """Return grid (col, row) of a room's center."""
    c, r, w, h = room["rect"]
    return (c + w // 2, r + h // 2)

def get_room_by_name(name: str) -> dict | None:
    for room in ROOMS:
        if room["name"] == name:
            return room
    return None

def build_walkable_set() -> set[tuple[int, int]]:
    """Return the set of all walkable grid cells (corridors + room interiors)."""
    walkable = set()
    for (c, r, w, h) in CORRIDORS:
        for dc in range(w):
            for dr in range(h):
                nc, nr = c + dc, r + dr
                if 0 <= nc < COLS and 0 <= nr < ROWS:
                    walkable.add((nc, nr))
    for room in ROOMS:
        c, r, w, h = room["rect"]
        for dc in range(w):
            for dr in range(h):
                walkable.add((c + dc, r + dr))
    return walkable

WALKABLE = build_walkable_set()
