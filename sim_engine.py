"""
sim_engine.py
Pure-Python simulation engine (no Pygame).
Runs the auction + robot movement logic as a background thread.
The Flask app reads state from this module to serve to the browser.
"""

import threading
import time
import math
import random
import csv
import os
from datetime import datetime
from collections import deque

from hospital_map import ROOMS, CORRIDORS, CELL, COLS, ROWS, build_walkable_set
from task import Task, Priority, TASK_TEMPLATES, PRIORITY_LABELS, PRIORITY_COLORS
from pathfinding import bfs, manhattan
from auction import run_auction

WALKABLE = build_walkable_set()

SPEED = 5.0          # cells per second
ROBOT_COLORS = ["#3498db","#9b59b6","#27ae60","#e67e22","#e74c3c","#1abc9c"]
ROBOT_START_ROOMS = ["Reception", "Pharmacy", "Ward A", "Lab"]

# ── Helpers ───────────────────────────────────────────────────────────────────

def room_center(room):
    c, r, w, h = room["rect"]
    return (c + w // 2, r + h // 2)

def get_room(name):
    for r in ROOMS:
        if r["name"] == name:
            return r
    return None

def to_pixel(col, row):
    return (col * CELL + CELL // 2, row * CELL + CELL // 2)


# ── Robot ─────────────────────────────────────────────────────────────────────

class SimRobot:
    def __init__(self, rid, start_room):
        self.rid    = rid
        self.name   = f"R{rid+1}"
        self.color  = ROBOT_COLORS[rid % len(ROBOT_COLORS)]
        room        = get_room(start_room)
        gc, gr      = room_center(room)
        self.grid   = [gc, gr]
        px, py      = to_pixel(gc, gr)
        self.px     = float(px)
        self.py     = float(py)
        self.path   = []
        self.task   = None
        self.status = "idle"

    def assign(self, task):
        self.task   = task
        self.status = "to_pickup"
        task.assigned_to = self.rid
        task.started_at  = time.time()
        room = get_room(task.source)
        goal = room_center(room)
        self.path = bfs(tuple(self.grid), goal)
        if self.path and self.path[0] == tuple(self.grid):
            self.path.pop(0)

    # auction.py calls assign_task — alias to assign
    def assign_task(self, task):
        self.assign(task)

    def update(self, dt):
        if not self.path:
            self._arrived()
            return
        target      = self.path[0]
        tx, ty      = to_pixel(*target)
        step        = SPEED * CELL * dt
        dx, dy      = tx - self.px, ty - self.py
        dist        = math.hypot(dx, dy)
        if dist <= step:
            self.px, self.py = float(tx), float(ty)
            self.grid        = list(target)
            self.path.pop(0)
            if not self.path:
                self._arrived()
        else:
            self.px += dx / dist * step
            self.py += dy / dist * step

    def _arrived(self):
        if not self.task:
            self.status = "idle"
            return
        if self.status == "to_pickup":
            self.status = "to_dropoff"
            room        = get_room(self.task.destination)
            goal        = room_center(room)
            self.path   = bfs(tuple(self.grid), goal)
            if self.path and self.path[0] == tuple(self.grid):
                self.path.pop(0)
        elif self.status == "to_dropoff":
            self.task.completed  = True
            self.task.finished_at = time.time()
            self.task   = None
            self.status = "idle"

    @property
    def is_idle(self):
        return self.status == "idle"

    def dist_to_room(self, name):
        room = get_room(name)
        if not room:
            return 9999
        return manhattan(tuple(self.grid), room_center(room))

    def to_dict(self):
        return {
            "id":     self.rid,
            "name":   self.name,
            "color":  self.color,
            "px":     round(self.px, 1),
            "py":     round(self.py, 1),
            "status": self.status,
            "task_id": self.task.task_id if self.task else None,
            "path":   [to_pixel(c, r) for c, r in self.path[:12]],
        }


# ── Simulation state ──────────────────────────────────────────────────────────

class Simulation:
    def __init__(self):
        self.robots     = [SimRobot(i, ROBOT_START_ROOMS[i % len(ROBOT_START_ROOMS)])
                           for i in range(4)]
        self.pending    = []
        self.completed  = []
        self.all_tasks  = []
        self.log        = deque(maxlen=60)
        self.paused     = False
        self._lock      = threading.Lock()
        self._running   = False
        self._thread    = None

    # ── Public API (called from Flask routes) ─────────────────────────────────

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def add_task(self, task: Task, source="nlp"):
        with self._lock:
            self.pending.append(task)
            self.all_tasks.append(task)
            p   = PRIORITY_LABELS[task.priority]
            tag = "NLP" if source == "nlp" else "AUTO"
            self.log.appendleft(
                f"[{tag}] T{task.task_id} | {task.task_type} | "
                f"{task.source} → {task.destination} | {p}"
            )

    def toggle_pause(self):
        with self._lock:
            self.paused = not self.paused

    def get_state(self):
        """Return a JSON-serialisable snapshot of simulation state."""
        with self._lock:
            return {
                "paused":    self.paused,
                "robots":    [r.to_dict() for r in self.robots],
                "pending":   [self._task_dict(t) for t in self.pending[-8:]],
                "completed": len(self.completed),
                "total":     len(self.all_tasks),
                "log":       list(self.log)[:20],
                "map":       self._map_data(),
            }

    def export_csv(self):
        folder   = os.path.dirname(os.path.abspath(__file__))
        stamp    = datetime.now().strftime("%Y%m%d_%H%M%S")
        path     = os.path.join(folder, f"hospital_log_{stamp}.csv")
        with self._lock:
            completed = list(self.completed)
            all_tasks = list(self.all_tasks)
            log_snap  = list(self.log)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Hospital Robot Simulation — Task Log"])
            w.writerow(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
            w.writerow([])
            w.writerow(["SUMMARY"])
            w.writerow(["Total tasks", len(all_tasks)])
            w.writerow(["Completed",   len(completed)])
            w.writerow(["Pending",     len(all_tasks) - len(completed)])
            w.writerow([])
            w.writerow(["COMPLETED TASKS"])
            w.writerow(["Task ID","Type","Priority","Source","Destination",
                         "Robot","Duration(s)","Completed At"])
            for t in completed:
                dur = round(t.finished_at - t.started_at, 2) if t.finished_at else "-"
                fin = datetime.fromtimestamp(t.finished_at).strftime("%H:%M:%S") if t.finished_at else "-"
                w.writerow([f"T{t.task_id}", t.task_type, PRIORITY_LABELS[t.priority],
                             t.source, t.destination,
                             f"R{t.assigned_to+1}" if t.assigned_to is not None else "-",
                             dur, fin])
            w.writerow([])
            w.writerow(["EVENT LOG"])
            for line in reversed(log_snap):
                w.writerow([line])
        return path

    # ── Internal loop ─────────────────────────────────────────────────────────

    def _loop(self):
        prev = time.time()
        while self._running:
            now = time.time()
            dt  = now - prev
            prev = now
            if not self.paused:
                with self._lock:
                    self._run_auction()
                    for robot in self.robots:
                        robot.update(dt)
                    self._collect_completed()
            time.sleep(0.033)   # ~30 fps tick

    def _run_auction(self):
        unassigned = [t for t in self.pending
                      if t.assigned_to is None and not t.completed]
        if not unassigned:
            return
        assignments = run_auction(self.robots, unassigned)
        for robot, task in assignments:
            p = PRIORITY_LABELS[task.priority]
            self.log.appendleft(
                f"{robot.name} ← T{task.task_id} ({p}) | "
                f"{task.source} → {task.destination}"
            )

    def _collect_completed(self):
        done = [t for t in self.pending if t.completed]
        for t in done:
            self.pending.remove(t)
            self.completed.append(t)
            dur = round(t.finished_at - t.started_at, 1)
            self.log.appendleft(
                f"✓ T{t.task_id} done by R{t.assigned_to+1} in {dur}s"
            )

    def _task_dict(self, t):
        return {
            "id":       t.task_id,
            "type":     t.task_type,
            "priority": PRIORITY_LABELS[t.priority],
            "pcolor":   {1:"#27ae60",2:"#e67e22",3:"#e74c3c"}[int(t.priority)],
            "source":   t.source,
            "dest":     t.destination,
            "assigned": t.assigned_to,
        }

    def _map_data(self):
        """Static map geometry sent once (cached by browser)."""
        rooms = []
        for room in ROOMS:
            c, r, w, h = room["rect"]
            rooms.append({
                "name":  room["name"],
                "x":     c * CELL,
                "y":     r * CELL,
                "w":     w * CELL,
                "h":     h * CELL,
                "color": "rgb({},{},{})".format(*room["color"]),
            })
        corridors = []
        for (c, r, w, h) in CORRIDORS:
            corridors.append({
                "x": c*CELL, "y": r*CELL,
                "w": w*CELL, "h": h*CELL,
            })
        return {
            "rooms":     rooms,
            "corridors": corridors,
            "width":     COLS * CELL,
            "height":    ROWS * CELL,
        }


# Global singleton
sim = Simulation()
