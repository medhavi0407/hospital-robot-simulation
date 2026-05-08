"""
robot.py (Flask stub)
auction.py references Robot for type hints.
The actual robot logic lives in sim_engine.SimRobot.
This stub satisfies the import without pulling in Pygame.
"""

class Robot:
    """Minimal interface expected by auction.py"""
    def __init__(self):
        self.name      = ""
        self.is_idle   = True
        self.task      = None

    def dist_to_room(self, name: str) -> int:
        return 9999

    def assign_task(self, task):
        pass
