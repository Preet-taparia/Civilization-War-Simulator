from dataclasses import dataclass, field

from config import UNIT_STATS


@dataclass(eq=False)
class Unit:
    unit_id: int
    civilization_id: int
    unit_type: str
    x: float
    y: float
    health: float = 0.0
    max_health: float = 0.0
    attack_damage: float = 0.0
    speed: float = 0.0
    attack_range: float = 0.0
    attack_cooldown: float = 0.0
    cooldown_left: float = 0.0
    target_id: int = 0
    state: str = "idle"
    army_id: int = 0
    path: list = field(default_factory=list)
    path_goal: tuple = None
    charge: float = 0.0
    previous_x: float = 0.0
    previous_y: float = 0.0

    def __post_init__(self):
        stats = UNIT_STATS[self.unit_type]
        self.health = self.max_health = stats["health"]
        self.attack_damage = stats["damage"]
        self.speed = stats["speed"]
        self.attack_range = stats["range"]
        self.attack_cooldown = stats["cooldown"]
        self.previous_x, self.previous_y = self.x, self.y

    @property
    def alive(self):
        return self.health > 0

    @property
    def strength(self):
        return self.attack_damage / self.attack_cooldown * self.health / 100.0


def can_afford(resources, unit_type):
    return all(resources.get(k, 0) >= v for k, v in UNIT_STATS[unit_type]["cost"].items())


def pay(resources, unit_type):
    if not can_afford(resources, unit_type):
        return False
    for key, value in UNIT_STATS[unit_type]["cost"].items():
        resources[key] -= value
    return True


