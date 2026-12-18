import math
from dataclasses import dataclass, field

from military.units import Unit

FRONT_ORDER = {
    "defensive": ("spearman", "infantry", "cavalry", "archer"),
    "offensive": ("cavalry", "infantry", "spearman", "archer"),
    "balanced": ("infantry", "spearman", "archer", "cavalry"),
}


@dataclass(eq=False)
class Army:
    army_id: int
    civilization_id: int
    role: str
    x: float
    y: float
    units: list = field(default_factory=list)
    destination: tuple = None
    order: str = "defend"
    formation: str = "balanced"
    target: str = ""
    path: list = field(default_factory=list)
    offsets: dict = field(default_factory=dict)
    heading: tuple = (0.0, 1.0)
    waited: float = 0.0
    arrived_for: float = 0.0
    dirty: bool = True

    @property
    def strength(self):
        return sum(u.strength for u in self.units)

    def rebuild_formation(self):
        rank = FRONT_ORDER[self.formation]
        ordered = sorted(self.units, key=lambda u: (rank.index(u.unit_type), u.unit_id))
        self.offsets = {}
        count = len(ordered)
        columns = max(1, math.ceil(math.sqrt(count * 1.8)))
        for i, unit in enumerate(ordered):
            row, column = divmod(i, columns)
            side = (column - (columns - 1) / 2) * 1.1
            forward = 1.5 - row * 1.1
            if self.formation == "offensive":
                forward -= abs(side) * 0.5
            elif self.formation == "defensive":
                angle = math.tau * i / max(1, min(count, 20))
                radius = 3.0 if i < 20 else 1.5
                side, forward = math.cos(angle) * radius, math.sin(angle) * radius
            self.offsets[unit.unit_id] = (side, forward)
        self.dirty = False

    def slot(self, unit):
        side, forward = self.offsets.get(unit.unit_id, (0.0, 0.0))
        hx, hy = self.heading
        return (self.x + hx * forward - hy * side, self.y + hy * forward + hx * side)


class Military:
    def __init__(self):
        self.units = {}
        self.armies = {}
        self.next_unit_id = 1
        self.next_army_id = 1
        self.deaths = 0

    def create_army(self, civ_id, role, position):
        army = Army(self.next_army_id, civ_id, role, position[0] + 0.5, position[1] + 0.5)
        self.armies[army.army_id] = army
        self.next_army_id += 1
        return army

    def create_unit(self, army, unit_type, tile):
        unit = Unit(self.next_unit_id, army.civilization_id, unit_type, tile[0] + 0.5, tile[1] + 0.5)
        unit.army_id = army.army_id
        self.next_unit_id += 1
        self.units[unit.unit_id] = unit
        army.units.append(unit)
        army.dirty = True
        return unit

    def civ_units(self, civ_id):
        return [u for u in self.units.values() if u.civilization_id == civ_id]

    def civ_armies(self, civ_id):
        return [a for a in self.armies.values() if a.civilization_id == civ_id]

    def remove_dead(self):
        dead = [u for u in self.units.values() if not u.alive]
        for unit in dead:
            del self.units[unit.unit_id]
            army = self.armies.get(unit.army_id)
            if army:
                army.units.remove(unit)
                army.dirty = True
        for army_id in [a.army_id for a in self.armies.values() if not a.units]:
            del self.armies[army_id]
        self.deaths += len(dead)


