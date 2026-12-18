import math
import random
import time

from config import (
    BASE_INCOME,
    DEPOSIT_INCOME,
    ECONOMY_INTERVAL,
    MAX_UNITS_PER_CIV,
    PATHS_PER_STEP,
    RECRUIT_INTERVAL,
    RECRUIT_WEIGHTS,
    SIM_FRAME_BUDGET,
    SIM_STEP,
    STARTING_UNITS,
)
from engine.conquest import ConquestSystem
from military.armies import Military
from military.combat import SpatialHash, acquire_target, attack, in_reach, may_chase
from military.military_ai import MilitaryAI
from military.units import can_afford, pay


class Simulation:
    def __init__(self, world):
        self.world = world
        self.grid = world.grid
        self.military = Military()
        self.spatial = SpatialHash()
        self.ai = MilitaryAI(world, self.military, self.spatial)
        self.conquest = ConquestSystem(world, self.military)
        self.rng = random.Random(world.seed + 77)
        self.speed = 1
        self.paused = False
        self.time = 0.0
        self.ticks = 0
        self.accumulator = 0.0
        self.path_budget = PATHS_PER_STEP
        self.next_recruit = RECRUIT_INTERVAL
        self.next_economy = ECONOMY_INTERVAL
        for civ in world.civilizations:
            for i in range(STARTING_UNITS):
                kind = ("infantry", "spearman", "archer", "infantry", "cavalry", "archer")[i % 6]
                self.spawn(civ, kind, civ.capital)

    @property
    def alpha(self):
        return min(1.0, self.accumulator / SIM_STEP)

    def advance(self, elapsed):
        if self.paused:
            return
        self.accumulator += min(elapsed, 0.1) * self.speed
        started = time.perf_counter()
        while self.accumulator >= SIM_STEP:
            self.step(SIM_STEP)
            self.accumulator -= SIM_STEP
            if time.perf_counter() - started > SIM_FRAME_BUDGET:
                self.accumulator = min(self.accumulator, SIM_STEP)
                break

    def step(self, dt):
        self.time += dt
        self.world.simulation_time = self.time
        self.ticks += 1
        self.path_budget = PATHS_PER_STEP
        if self.time >= self.next_economy:
            self.next_economy += ECONOMY_INTERVAL
            self.collect_income()
        if self.time >= self.next_recruit:
            self.next_recruit += RECRUIT_INTERVAL
            self.recruit_all()
        self.spatial.rebuild(self.military.units.values())
        self.ai.update(self.time)
        for army in self.military.armies.values():
            self.move_army(army, dt)
        for unit in list(self.military.units.values()):
            if unit.alive:
                self.update_unit(unit, dt)
        self.military.remove_dead()
        self.conquest.update(self.time, dt)

    def collect_income(self):
        for civ in self.world.civilizations:
            if civ.eliminated:
                continue
            settlement_factor = max(0.55, min(2.0, 0.7 + len(civ.settlements) * 0.22))
            for key, value in BASE_INCOME.items():
                civ.resources[key] += int(value * settlement_factor)
        for node in self.world.resources:
            owner = self.world.civilization_at(node.x, node.y)
            if owner and node.amount > 0:
                gained = min(DEPOSIT_INCOME, node.amount)
                node.amount -= gained
                owner.resources[node.resource_type] += gained

    def recruit_all(self):
        for civ in self.world.civilizations:
            if civ.eliminated or not civ.settlements:
                continue
            if len(self.military.civ_units(civ.civilization_id)) >= MAX_UNITS_PER_CIV:
                continue
            options = [k for k in RECRUIT_WEIGHTS if can_afford(civ.resources, k)]
            if not options or not civ.settlements:
                continue
            kind = self.rng.choices(options, [RECRUIT_WEIGHTS[k] for k in options])[0]
            place = min(civ.settlements, key=lambda s: len(self.military.civ_units(civ.civilization_id)) if s.settlement_type == "capital" else 0)
            if len(civ.settlements) > 1 and self.rng.random() < 0.35:
                place = self.rng.choice(civ.settlements[1:])
            self.recruit(civ, kind, (place.x, place.y))

    def recruit(self, civ, kind, tile):
        if len(self.military.civ_units(civ.civilization_id)) >= MAX_UNITS_PER_CIV:
            return None
        if not pay(civ.resources, kind):
            return None
        return self.spawn(civ, kind, tile)

    def spawn(self, civ, kind, tile):
        home = min(civ.settlements, key=lambda s: (s.x - civ.capital[0]) ** 2 + (s.y - civ.capital[1]) ** 2) if civ.settlements else None
        if home is None:
            return None
        cx, cy = home.x, home.y
        spot = self.grid.nearest_walkable(tile[0], tile[1], self.grid.component[cy][cx])
        if spot is None:
            return None
        armies = self.military.civ_armies(civ.civilization_id)
        total = len(self.military.civ_units(civ.civilization_id))
        guard = next((a for a in armies if a.role == "guard"), None)
        if guard is None:
            army = self.military.create_army(civ.civilization_id, "guard", spot)
        elif len(guard.units) < max(4, total * 0.3):
            army = guard
        else:
            fields = [a for a in armies if a.role == "field"]
            army = min(fields, key=lambda a: len(a.units), default=None)
            if army is None or (len(army.units) >= 22 and len(fields) < 2):
                army = self.military.create_army(civ.civilization_id, "field", spot)
        return self.military.create_unit(army, kind, spot)

    def move_army(self, army, dt):
        if army.dirty:
            army.rebuild_formation()
        if not army.path:
            if army.order == "attack":
                army.arrived_for += dt
            return
        near = sum(1 for u in army.units if (u.x - army.x) ** 2 + (u.y - army.y) ** 2 < 64)
        if near < len(army.units) / 2 and army.waited < 6:
            army.waited += dt
            return
        if near >= len(army.units) / 2:
            army.waited = 0.0
        tx, ty = army.path[0][0] + 0.5, army.path[0][1] + 0.5
        dx, dy = tx - army.x, ty - army.y
        distance = math.hypot(dx, dy)
        pace = min(u.speed for u in army.units) * 0.9
        step = pace * dt / (self.grid.cost[int(army.y)][int(army.x)] or 1.0)
        if distance > 0.01:
            army.heading = (dx / distance, dy / distance)
        if distance <= step:
            army.x, army.y = tx, ty
            army.path.pop(0)
        else:
            army.x += dx / distance * step
            army.y += dy / distance * step

    def update_unit(self, unit, dt):
        unit.previous_x, unit.previous_y = unit.x, unit.y
        unit.cooldown_left = max(0.0, unit.cooldown_left - dt)
        army = self.military.armies[unit.army_id]
        if (self.ticks + unit.unit_id) % 4 == 0:
            acquire_target(unit, self.spatial)
        target = self.military.units.get(unit.target_id)
        if target and not target.alive:
            target, unit.target_id = None, 0
        if target and in_reach(unit, target, self.grid):
            unit.state = "fighting"
            unit.path = []
            attack(unit, target)
        elif target and may_chase(army, target):
            unit.state = "chasing"
            self.move_unit(unit, target.x, target.y, dt)
        else:
            x, y = army.slot(unit)
            if not self.grid.walkable(x, y):
                x, y = army.x, army.y
            if (x - unit.x) ** 2 + (y - unit.y) ** 2 > 0.09:
                unit.state = "retreating" if army.order == "retreat" else "marching"
                self.move_unit(unit, x, y, dt)
            else:
                unit.state = "holding"
                unit.charge = 0.0

    def move_unit(self, unit, gx, gy, dt):
        grid = self.grid
        direct = (gx - unit.x) ** 2 + (gy - unit.y) ** 2 < 100 and grid.line_clear(unit.x, unit.y, gx, gy)
        if direct:
            unit.path = []
            tx, ty = gx, gy
        else:
            goal = (int(gx), int(gy))
            stale = not unit.path or not unit.path_goal or math.dist(goal, unit.path_goal) > 3
            if stale:
                if self.path_budget <= 0:
                    return
                self.path_budget -= 1
                start = (int(unit.x), int(unit.y))
                path = grid.find_path(start, goal)
                if path is None:
                    unit.target_id = 0
                    unit.state = "no path"
                    return
                unit.path, unit.path_goal = [start] + path, goal
            tx, ty = unit.path[0][0] + 0.5, unit.path[0][1] + 0.5
        dx, dy = tx - unit.x, ty - unit.y
        distance = math.hypot(dx, dy)
        step = min(distance, unit.speed * dt / (grid.cost[int(unit.y)][int(unit.x)] or 1.0))
        if distance > 0:
            nx, ny = unit.x + dx / distance * step, unit.y + dy / distance * step
            if grid.walkable(nx, ny):
                unit.x, unit.y = nx, ny
                unit.charge += step
            else:
                unit.path = []
                unit.x, unit.y = int(unit.x) + 0.5, int(unit.y) + 0.5
        if not direct and unit.path and distance <= step + 0.01:
            unit.path.pop(0)

    def summary(self, civ_id):
        units = self.military.civ_units(civ_id)
        armies = self.military.civ_armies(civ_id)
        counts = {k: 0 for k in RECRUIT_WEIGHTS}
        for u in units:
            counts[u.unit_type] += 1
        civ = self.world.civ_by_id(civ_id)
        return {"total": len(units), "counts": counts, "armies": armies,
                "strength": sum(u.strength for u in units), "status": "Eliminated" if civ.eliminated else self.ai.status[civ_id]}


