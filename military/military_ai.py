import math
import random

from config import (
    AI_INTERVAL,
    MIN_ATTACK_SIZE,
    PEACE_PERIOD,
    RETREAT_RATIO,
    THREAT_RADIUS,
)


class MilitaryAI:
    def __init__(self, world, military, spatial):
        self.world = world
        self.military = military
        self.spatial = spatial
        self.rng = {c.civilization_id: random.Random(world.seed * 101 + c.civilization_id)
                    for c in world.civilizations}
        self.aggression = {i: r.uniform(0.8, 1.45) for i, r in self.rng.items()}
        self.next_think = {c.civilization_id: 0.2 * n for n, c in enumerate(world.civilizations)}
        self.status = {c.civilization_id: "Mustering" for c in world.civilizations}

    def update(self, now):
        for civ in self.world.civilizations:
            if civ.eliminated:
                self.status[civ.civilization_id] = "Eliminated"
                continue
            if now >= self.next_think[civ.civilization_id]:
                self.next_think[civ.civilization_id] = now + AI_INTERVAL
                self.think(civ, now)

    def local_strength(self, x, y, civ_id):
        friendly = enemy = 0.0
        for u in self.spatial.nearby(x, y, THREAT_RADIUS):
            if u.civilization_id == civ_id:
                friendly += u.strength
            else:
                enemy += u.strength
        return friendly, enemy

    def threatened_settlement(self, civ):
        worst, score = None, 0.0
        for s in civ.settlements:
            _, enemy = self.local_strength(s.x, s.y, civ.civilization_id)
            enemy *= 2 if s.settlement_type == "capital" else 1
            if enemy > score:
                worst, score = s, enemy
        return worst

    def order(self, army, kind, tile, formation, target=""):
        grid = self.world.grid
        component = grid.component[int(army.y)][int(army.x)]
        goal = grid.nearest_walkable(tile[0], tile[1], component)
        if goal is None:
            return
        if army.formation != formation:
            army.formation = formation
            army.dirty = True
        destination = (goal[0] + 0.5, goal[1] + 0.5)
        unchanged = army.order == kind and army.destination == destination
        army.order, army.target = kind, target
        if unchanged and (army.path or math.dist(destination, (army.x, army.y)) < 2):
            return
        start = grid.nearest_walkable(army.x, army.y, component)
        path = grid.find_path(start, goal) if start else None
        if path is None:
            army.path, army.destination = [], None
            return
        army.destination = destination
        army.path = [start] + path
        army.arrived_for = 0.0

    def think(self, civ, now):
        civ_id = civ.civilization_id
        armies = self.military.civ_armies(civ_id)
        if not armies:
            self.status[civ_id] = "No military"
            return
        threat = self.threatened_settlement(civ)
        home = min(civ.settlements, key=lambda s: (s.x - civ.capital[0]) ** 2 + (s.y - civ.capital[1]) ** 2) if civ.settlements else None
        if home is None:
            self.status[civ_id] = "No settlements"
            return
        status = "Patrolling"
        for army in armies:
            friendly, enemy = self.local_strength(army.x, army.y, civ_id)
            if enemy > max(friendly, army.strength * 0.5) * RETREAT_RATIO:
                self.order(army, "retreat", (home.x, home.y), "defensive", home.name)
                status = "Retreating"
            elif army.role == "guard":
                near = threat and math.dist((threat.x, threat.y), (home.x, home.y)) <= 35
                post = (threat.x, threat.y) if near else (home.x, home.y)
                self.order(army, "defend", post, "defensive", threat.name if near else home.name)
                if near:
                    status = "Defending"
            elif threat:
                self.order(army, "reinforce", (threat.x, threat.y), "balanced", threat.name)
                status = "Defending"
            else:
                target = self.choose_target(army, civ, now)
                if target:
                    self.order(army, "attack", (target.x, target.y), "offensive", target.name)
                    status = "Attacking"
                else:
                    self.patrol(army, civ)
        self.status[civ_id] = status

    def choose_target(self, army, civ, now):
        if now < PEACE_PERIOD or len(army.units) < MIN_ATTACK_SIZE * 0.7:
            return None
        if army.order != "attack" and len(army.units) < MIN_ATTACK_SIZE:
            return None
        if army.arrived_for > 8:
            army.order, army.arrived_for = "patrol", 0.0
            return None
        grid = self.world.grid
        home = grid.component[civ.capital[1]][civ.capital[0]]
        options = [s for s in self.world.settlements
                   if s.civilization_id != civ.civilization_id
                   and not self.world.civ_by_id(s.civilization_id).eliminated
                   and grid.component[s.y][s.x] == home]
        if army.order == "attack":
            for s in options:
                if s.name == army.target:
                    return s
        options.sort(key=lambda s: math.dist((s.x, s.y), (army.x, army.y)))
        rng = self.rng[civ.civilization_id]
        nearest = options[:4]
        rng.shuffle(nearest)
        for s in nearest:
            _, defenders = self.local_strength(s.x, s.y, civ.civilization_id)
            if army.strength * self.aggression[civ.civilization_id] > defenders * 1.1:
                return s
        return None

    def patrol(self, army, civ):
        if army.order == "patrol" and army.path:
            return
        rng = self.rng[civ.civilization_id]
        home = min(civ.settlements, key=lambda s: (s.x - civ.capital[0]) ** 2 + (s.y - civ.capital[1]) ** 2) if civ.settlements else None
        if home is None:
            return
        cx, cy = home.x, home.y
        for _ in range(12):
            x, y = cx + rng.randint(-22, 22), cy + rng.randint(-22, 22)
            owner = self.world.civilization_at(x, y)
            if owner and owner.civilization_id == civ.civilization_id and self.world.grid.walkable(x, y):
                self.order(army, "patrol", (x, y), "balanced", "Territory")
                return


