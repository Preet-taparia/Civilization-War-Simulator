import random
from dataclasses import dataclass, field

from generation.noise import fractal_noise
from military.pathfinding import Grid

BIOMES = {
    "water": (42, 105, 158),
    "grass": (105, 158, 83),
    "forest": (48, 112, 69),
    "mountain": (133, 133, 126),
    "desert": (202, 177, 112),
    "swamp": (91, 119, 91),
    "snow": (215, 224, 225),
}

CIVILIZATION_NAMES = [
    "Aurelian League", "Veyran Dominion", "Kharad Clans", "Solari Republic",
    "Thornwood Pact", "Myridian Crown", "Ebon Confederacy", "Cindral Empire",
    "Lumerian States", "Orinth Collective", "Valewick Realm", "Zareth Union",
    "Duskfall Houses", "Arkenhold", "Namarri Coalition", "Caelthorn Realm"
]

CIVILIZATION_COLORS = [
    (224, 82, 76), (70, 135, 220), (230, 190, 65), (165, 105, 205),
    (65, 185, 160), (224, 135, 55), (190, 90, 145), (155, 175, 80),
    (100, 190, 210), (190, 150, 110), (130, 130, 220), (205, 205, 205),
    (190, 110, 70), (105, 170, 135), (180, 155, 215), (220, 120, 165)
]

RESOURCE_COLORS = {
    "food": (125, 205, 90),
    "wood": (42, 92, 48),
    "stone": (190, 190, 190),
    "iron": (105, 115, 130),
    "gold": (245, 205, 65),
}


@dataclass
class Settlement:
    settlement_id: int
    civilization_id: int
    name: str
    x: int
    y: int
    settlement_type: str
    founded_by: int = 0


@dataclass
class ResourceNode:
    resource_id: int
    resource_type: str
    x: int
    y: int
    amount: int


@dataclass
class Civilization:
    civilization_id: int
    name: str
    color: tuple
    capital: tuple
    territory_tiles: int = 0
    settlements: list = field(default_factory=list)
    eliminated: bool = False
    capital_lost: bool = False
    status: str = "Active"
    resources: dict = field(default_factory=lambda: {
        "food": 250, "wood": 180, "stone": 120, "iron": 40, "gold": 75
    })


class World:
    def __init__(self, width, height, seed, civilization_count):
        self.width = width
        self.height = height
        self.seed = seed
        self.civilization_count = civilization_count
        self.tiles = []
        self.civilizations = []
        self.starts = []
        self.ownership = []
        self.settlements = []
        self.resources = []
        self.territory_revision = 0
        self.simulation_time = 0.0
        self.victory = False
        self.generate()

    def generate(self):
        rng = random.Random(self.seed)
        elevation = fractal_noise(self.width, self.height, self.seed, 5)
        moisture = fractal_noise(self.width, self.height, self.seed + 9137, 4)
        temperature = fractal_noise(self.width, self.height, self.seed + 2819, 3)
        self.tiles = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                e, m, t = elevation[y][x], moisture[y][x], temperature[y][x]
                if e < 0.34:
                    biome = "water"
                elif e > 0.79:
                    biome = "snow" if t < 0.48 else "mountain"
                elif e > 0.69:
                    biome = "mountain"
                elif m > 0.68 and e < 0.62:
                    biome = "swamp"
                elif m > 0.58:
                    biome = "forest"
                elif m < 0.28 and t > 0.48:
                    biome = "desert"
                else:
                    biome = "grass"
                row.append(biome)
            self.tiles.append(row)
        self.grid = Grid(self.tiles)
        self._place_civilizations(rng)
        self._assign_territories()
        self._place_settlements(rng)
        self._place_resources(rng)
        self.recalculate_territory()

    def _land_candidates(self):
        if not self.grid.sizes:
            return []
        largest = max(self.grid.sizes, key=self.grid.sizes.get)
        return [
            (x, y)
            for y in range(2, self.height - 2)
            for x in range(2, self.width - 2)
            if self.grid.component[y][x] == largest
        ]

    def _place_civilizations(self, rng):
        candidates = self._land_candidates()
        rng.shuffle(candidates)
        self.civilizations = []
        min_distance = max(12, int(min(self.width, self.height) * 0.20))
        for index in range(self.civilization_count):
            chosen = None
            for point in candidates:
                if all(
                    (point[0] - civ.capital[0]) ** 2 + (point[1] - civ.capital[1]) ** 2 >= min_distance ** 2
                    for civ in self.civilizations
                ):
                    chosen = point
                    break
            if chosen is None:
                if not candidates:
                    break
                chosen = candidates[0]
            civ_id = index + 1
            name = CIVILIZATION_NAMES[index % len(CIVILIZATION_NAMES)]
            if index >= len(CIVILIZATION_NAMES):
                name = f"{name} {index // len(CIVILIZATION_NAMES) + 1}"
            color = CIVILIZATION_COLORS[index % len(CIVILIZATION_COLORS)]
            self.civilizations.append(Civilization(civ_id, name, color, chosen))
            candidates.remove(chosen)
        self.civilization_count = len(self.civilizations)
        self.starts = self.civilizations

    def _assign_territories(self):
        self.ownership = [[0 for _ in range(self.width)] for _ in range(self.height)]
        for civ in self.civilizations:
            civ.territory_tiles = 0
        if not self.civilizations:
            return
        radius = max(12, int(min(self.width, self.height) * 0.24))
        radius_sq = radius * radius
        for y in range(self.height):
            for x in range(self.width):
                if self.tiles[y][x] == "water":
                    continue
                nearest_id = 0
                nearest_distance = radius_sq + 1
                for civ in self.civilizations:
                    dx = x - civ.capital[0]
                    dy = y - civ.capital[1]
                    distance = dx * dx + dy * dy
                    if distance < nearest_distance:
                        nearest_distance = distance
                        nearest_id = civ.civilization_id
                if nearest_distance <= radius_sq:
                    self.ownership[y][x] = nearest_id
                    self.civilizations[nearest_id - 1].territory_tiles += 1

    def _find_land_near(self, x, y, rng, min_radius=2, max_radius=18, occupied=None):
        occupied = occupied or set()
        component = self.grid.component[y][x]
        for radius in range(min_radius, max_radius + 1):
            candidates = []
            for yy in range(max(1, y - radius), min(self.height - 1, y + radius + 1)):
                for xx in range(max(1, x - radius), min(self.width - 1, x + radius + 1)):
                    if abs(xx - x) + abs(yy - y) > radius + 2:
                        continue
                    if self.grid.component[yy][xx] == component and (xx, yy) not in occupied:
                        candidates.append((xx, yy))
            if candidates:
                return rng.choice(candidates)
        return None

    def _place_settlements(self, rng):
        self.settlements = []
        occupied = set()
        next_id = 1
        for civ in self.civilizations:
            cx, cy = civ.capital
            capital = Settlement(next_id, civ.civilization_id, f"{civ.name} Capital", cx, cy, "capital", civ.civilization_id)
            next_id += 1
            civ.settlements = [capital]
            self.settlements.append(capital)
            occupied.add((cx, cy))
            village_count = rng.randint(1, 3)
            for village_index in range(village_count):
                point = self._find_land_near(cx, cy, rng, 5, 22, occupied)
                if point is None:
                    continue
                settlement = Settlement(
                    next_id, civ.civilization_id,
                    f"{civ.name.split()[0]} Settlement {village_index + 1}",
                    point[0], point[1], "village"
                )
                next_id += 1
                civ.settlements.append(settlement)
                self.settlements.append(settlement)
                occupied.add(point)

    def _place_resources(self, rng):
        self.resources = []
        occupied = {(s.x, s.y) for s in self.settlements}
        resource_types = ["food", "wood", "stone", "iron", "gold"]
        weights = [30, 25, 22, 15, 8]
        target_count = max(40, (self.width * self.height) // 260)
        resource_id = 1
        attempts = 0
        while len(self.resources) < target_count and attempts < target_count * 12:
            attempts += 1
            x = rng.randint(1, self.width - 2)
            y = rng.randint(1, self.height - 2)
            biome = self.tiles[y][x]
            if biome == "water" or (x, y) in occupied:
                continue
            resource_type = rng.choices(resource_types, weights=weights, k=1)[0]
            if resource_type == "wood" and biome not in ("forest", "grass"):
                continue
            if resource_type == "stone" and biome not in ("mountain", "grass", "snow"):
                continue
            if resource_type == "food" and biome in ("mountain", "snow", "desert"):
                continue
            amount = rng.randint(60, 180)
            self.resources.append(ResourceNode(resource_id, resource_type, x, y, amount))
            occupied.add((x, y))
            resource_id += 1


    def civ_by_id(self, civ_id):
        if 1 <= civ_id <= len(self.civilizations):
            civ = self.civilizations[civ_id - 1]
            if civ.civilization_id == civ_id:
                return civ
        return next((c for c in self.civilizations if c.civilization_id == civ_id), None)

    def recalculate_territory(self):
        self.ownership = [[0 for _ in range(self.width)] for _ in range(self.height)]
        for civ in self.civilizations:
            civ.territory_tiles = 0
        sources = [s for s in self.settlements if not self.civ_by_id(s.civilization_id).eliminated]
        radius = max(15, int(min(self.width, self.height) * 0.13))
        radius_sq = radius * radius
        for y in range(self.height):
            for x in range(self.width):
                if self.tiles[y][x] == "water":
                    continue
                best_owner = 0
                best_score = radius_sq + 1
                for settlement in sources:
                    dx = x - settlement.x
                    dy = y - settlement.y
                    distance = dx * dx + dy * dy
                    if settlement.settlement_type == "capital":
                        distance *= 0.82
                    if distance < best_score:
                        best_score = distance
                        best_owner = settlement.civilization_id
                if best_owner and best_score <= radius_sq:
                    self.ownership[y][x] = best_owner
                    civ = self.civ_by_id(best_owner)
                    if civ:
                        civ.territory_tiles += 1
        self.territory_revision += 1

    def civilization_at(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            owner = self.ownership[y][x]
            if owner:
                civ = self.civ_by_id(owner)
                return civ if civ and not civ.eliminated else None
        return None

    def resource_at(self, x, y):
        for node in self.resources:
            if node.x == x and node.y == y:
                return node
        return None

    def settlement_at(self, x, y):
        for settlement in self.settlements:
            if settlement.x == x and settlement.y == y:
                return settlement
        return None

    def biome_counts(self):
        counts = {name: 0 for name in BIOMES}
        for row in self.tiles:
            for biome in row:
                counts[biome] += 1
        return counts


