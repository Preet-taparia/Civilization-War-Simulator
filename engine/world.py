import random
from dataclasses import dataclass

from generation.noise import fractal_noise

BIOMES = {
    "water": (42, 105, 158),
    "grass": (105, 158, 83),
    "forest": (48, 112, 69),
    "mountain": (133, 133, 126),
    "desert": (202, 177, 112),
    "swamp": (91, 119, 91),
    "snow": (215, 224, 225),
}

@dataclass
class CivilizationStart:
    civilization_id: int
    x: int
    y: int
    color: tuple

class World:
    def __init__(self, width, height, seed, civilization_count):
        self.width = width
        self.height = height
        self.seed = seed
        self.civilization_count = civilization_count
        self.tiles = []
        self.starts = []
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
                e = elevation[y][x]
                m = moisture[y][x]
                t = temperature[y][x]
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
        self._place_civilizations(rng)

    def _place_civilizations(self, rng):
        palette = [
            (224, 82, 76), (70, 135, 220), (230, 190, 65),
            (165, 105, 205), (65, 185, 160), (224, 135, 55),
            (190, 90, 145), (155, 175, 80), (100, 190, 210),
            (190, 150, 110), (130, 130, 220), (205, 205, 205),
        ]
        candidates = []
        for y in range(3, self.height - 3, 3):
            for x in range(3, self.width - 3, 3):
                if self.tiles[y][x] != "water":
                    candidates.append((x, y))
        rng.shuffle(candidates)
        self.starts = []
        min_distance = max(12, int(min(self.width, self.height) * 0.19))
        for civ_id in range(self.civilization_count):
            chosen = None
            for point in candidates:
                if all((point[0] - s.x) ** 2 + (point[1] - s.y) ** 2 >= min_distance ** 2 for s in self.starts):
                    chosen = point
                    break
            if chosen is None and candidates:
                chosen = candidates[0]
            if chosen is None:
                chosen = (self.width // 2, self.height // 2)
            self.starts.append(CivilizationStart(civ_id + 1, chosen[0], chosen[1], palette[civ_id % len(palette)]))
            if chosen in candidates:
                candidates.remove(chosen)

    def biome_counts(self):
        counts = {name: 0 for name in BIOMES}
        for row in self.tiles:
            for biome in row:
                counts[biome] += 1
        return counts
