"""
auction.py
Auction-Based Task Allocation.

Each idle robot submits a BID for every pending (unassigned) task.
  bid = distance_to_pickup / priority_weight

Lower bid wins → robot closest to pickup, adjusted for urgency.
Winner is assigned the task immediately (greedy sequential auction).
"""

from task import Task, Priority
from robot import Robot


# Higher priority → robot is more willing to "pay" → lower effective cost
PRIORITY_WEIGHT = {
    Priority.LOW:    1.0,
    Priority.MEDIUM: 1.8,
    Priority.HIGH:   3.5,
}


def run_auction(robots: list[Robot], pending_tasks: list[Task]) -> list[tuple[Robot, Task]]:
    """
    Run one auction round.
    Returns a list of (robot, task) assignments made this round.
    Modifies robots and tasks in-place (calls robot.assign_task).
    """
    assignments = []

    # Sort tasks by priority descending so STAT tasks are auctioned first
    sorted_tasks = sorted(pending_tasks, key=lambda t: t.priority, reverse=True)

    available_robots = [r for r in robots if r.is_idle]

    for task in sorted_tasks:
        if not available_robots:
            break   # no robots left to assign

        bids = _collect_bids(available_robots, task)
        if not bids:
            continue

        # Winner = lowest bid
        winner, winning_bid = min(bids, key=lambda x: x[1])
        winner.assign_task(task)
        assignments.append((winner, task))
        available_robots.remove(winner)   # can't bid on next task

    return assignments


def _collect_bids(robots: list[Robot], task: Task) -> list[tuple[Robot, float]]:
    """Each robot computes its bid for the given task."""
    bids = []
    weight = PRIORITY_WEIGHT[task.priority]

    for robot in robots:
        dist = robot.dist_to_room(task.source)
        # A robot very far away bids high; high priority deflates the bid
        bid = dist / weight
        bids.append((robot, bid))

    return bids


def bid_breakdown(robots: list[Robot], task: Task) -> str:
    """Human-readable bid table for a task (for logging/debugging)."""
    weight = PRIORITY_WEIGHT[task.priority]
    lines  = [f"Auction for {task}"]
    for robot in robots:
        dist = robot.dist_to_room(task.source)
        bid  = dist / weight
        lines.append(f"  {robot.name}: dist={dist}, bid={bid:.2f}")
    return "\n".join(lines)
