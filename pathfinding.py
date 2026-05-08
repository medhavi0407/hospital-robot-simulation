"""
pathfinding.py
BFS pathfinder over the hospital grid's walkable cells.
Returns a list of (col, row) grid positions from start to goal.
"""

from collections import deque
from hospital_map import WALKABLE, COLS, ROWS


def bfs(start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]]:
    """
    Breadth-first search from start to goal on the walkable grid.
    Returns the path as a list of (col, row) tuples (inclusive of start & goal).
    Returns [] if no path found.
    """
    if start == goal:
        return [start]

    queue = deque()
    queue.append(start)
    came_from = {start: None}

    while queue:
        current = queue.popleft()
        if current == goal:
            return _reconstruct(came_from, goal)

        col, row = current
        for dc, dr in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nb = (col + dc, row + dr)
            if nb not in came_from and nb in WALKABLE:
                came_from[nb] = current
                queue.append(nb)

    return []   # unreachable


def _reconstruct(came_from: dict, goal: tuple[int, int]) -> list[tuple[int, int]]:
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
