import math

from config import (
    CHARGE_DISTANCE,
    CHARGE_MULTIPLIER,
    CHASE_LEASH,
    DETECTION_RANGE,
    SPEAR_VS_CAVALRY,
)

CELL = 8


class SpatialHash:
    def __init__(self):
        self.cells = {}

    def rebuild(self, units):
        self.cells = {}
        for u in units:
            self.cells.setdefault((int(u.x) // CELL, int(u.y) // CELL), []).append(u)

    def nearby(self, x, y, radius):
        r2 = radius * radius
        for cy in range(int(y - radius) // CELL, int(y + radius) // CELL + 1):
            for cx in range(int(x - radius) // CELL, int(x + radius) // CELL + 1):
                for u in self.cells.get((cx, cy), ()):
                    if (u.x - x) ** 2 + (u.y - y) ** 2 <= r2 and u.health > 0:
                        yield u


def acquire_target(unit, spatial):
    best, best_distance = None, 1e18
    for other in spatial.nearby(unit.x, unit.y, DETECTION_RANGE):
        if other.civilization_id == unit.civilization_id:
            continue
        d = (other.x - unit.x) ** 2 + (other.y - unit.y) ** 2
        if unit.unit_type == "cavalry" and other.unit_type == "archer":
            d *= 0.6
        if d < best_distance:
            best, best_distance = other, d
    unit.target_id = best.unit_id if best else 0


def damage_for(attacker, defender):
    damage = attacker.attack_damage
    if attacker.unit_type == "spearman" and defender.unit_type == "cavalry":
        damage *= SPEAR_VS_CAVALRY
    if (attacker.unit_type == "cavalry" and defender.unit_type != "spearman"
            and attacker.charge >= CHARGE_DISTANCE):
        damage *= CHARGE_MULTIPLIER
    return damage


def attack(attacker, defender):
    if attacker.civilization_id == defender.civilization_id or attacker.cooldown_left > 0:
        return False
    if not attacker.alive or not defender.alive:
        return False
    defender.health = max(0, defender.health - damage_for(attacker, defender))
    attacker.cooldown_left = attacker.attack_cooldown
    attacker.charge = 0.0
    return True


def in_reach(unit, target, grid):
    if math.hypot(target.x - unit.x, target.y - unit.y) > unit.attack_range:
        return False
    return unit.attack_range <= 2 or grid.line_of_sight(unit.x, unit.y, target.x, target.y)


def may_chase(army, target):
    if army.order == "retreat":
        return False
    if army.order == "defend" and army.destination:
        dx, dy = army.destination[0] - target.x, army.destination[1] - target.y
        return dx * dx + dy * dy <= CHASE_LEASH ** 2
    return True


