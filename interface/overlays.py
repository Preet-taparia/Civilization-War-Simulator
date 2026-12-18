import math

import pygame

from engine.world import BIOMES, RESOURCE_COLORS

DARK = (18, 20, 24)


def blend(base, overlay, alpha=0.43):
    return tuple(int(base[i] * (1 - alpha) + overlay[i] * alpha) for i in range(3))


def draw_unit(screen, kind, color, x, y, r):
    if kind == "archer":
        pygame.draw.circle(screen, color, (x, y), r)
        pygame.draw.circle(screen, DARK, (x, y), r, 1)
        return
    if kind == "infantry":
        points = [(x - r + 1, y - r + 1), (x + r - 1, y - r + 1), (x + r - 1, y + r - 1), (x - r + 1, y + r - 1)]
    elif kind == "cavalry":
        points = [(x, y - r - 1), (x + r + 1, y + r), (x - r - 1, y + r)]
    else:
        points = [(x, y - r - 1), (x + r, y), (x, y + r + 1), (x - r, y)]
    pygame.draw.polygon(screen, color, points)
    pygame.draw.polygon(screen, DARK, points, 1)


class MapRenderer:
    def __init__(self, world):
        self.world = world
        size = (world.width, world.height)
        self.plain = pygame.Surface(size)
        self.claimed = pygame.Surface(size)
        for y in range(world.height):
            for x in range(world.width):
                color = BIOMES[world.tiles[y][x]]
                owner = world.ownership[y][x]
                self.plain.set_at((x, y), color)
                if owner:
                    color = blend(color, world.civilizations[owner - 1].color)
                self.claimed.set_at((x, y), color)
        self.minis = {}
        self.claimed_revision = world.territory_revision

    def refresh_territory(self):
        if self.claimed_revision == self.world.territory_revision:
            return
        for y in range(self.world.height):
            for x in range(self.world.width):
                color = BIOMES[self.world.tiles[y][x]]
                owner = self.world.ownership[y][x]
                if owner:
                    civ = self.world.civ_by_id(owner)
                    if civ:
                        color = blend(color, civ.color)
                self.claimed.set_at((x, y), color)
        self.claimed_revision = self.world.territory_revision
        self.minis.clear()

    def draw(self, screen, camera, sim, flags, selected_tile, selected_unit):
        self.refresh_territory()
        world, view, tile = self.world, camera.viewport, camera.tile
        screen.set_clip(view)
        screen.fill((15, 20, 24), view)
        gx0, gy0 = camera.screen_to_grid(view.topleft)
        gx1, gy1 = camera.screen_to_grid(view.bottomright)
        gx0, gy0 = max(0, gx0), max(0, gy0)
        gx1, gy1 = min(world.width, gx1 + 1), min(world.height, gy1 + 1)
        if gx1 > gx0 and gy1 > gy0:
            source = self.claimed if flags["territory"] else self.plain
            left, top = camera.grid_to_screen(gx0, gy0)
            right, bottom = camera.grid_to_screen(gx1, gy1)
            size = (round(right) - round(left), round(bottom) - round(top))
            part = source.subsurface((gx0, gy0, gx1 - gx0, gy1 - gy0))
            screen.blit(pygame.transform.scale(part, size), (round(left), round(top)))
        if flags["grid"] and tile >= 7:
            for x in range(gx0, gx1 + 1):
                sx = camera.grid_to_screen(x, 0)[0]
                pygame.draw.line(screen, DARK, (sx, view.top), (sx, view.bottom))
            for y in range(gy0, gy1 + 1):
                sy = camera.grid_to_screen(0, y)[1]
                pygame.draw.line(screen, DARK, (view.left, sy), (view.right, sy))
        if flags["influence"]:
            self.draw_influence(screen, camera, sim)
        if flags["resources"]:
            radius = max(2, min(5, int(tile * 0.28)))
            for node in world.resources:
                if gx0 <= node.x < gx1 and gy0 <= node.y < gy1:
                    pygame.draw.circle(screen, RESOURCE_COLORS[node.resource_type],
                                       camera.grid_to_screen(node.x + 0.5, node.y + 0.5), radius)
        self.draw_settlements(screen, camera, sim)
        if flags["units"]:
            self.draw_units(screen, camera, sim)
        if flags["destinations"]:
            for army in sim.military.armies.values():
                if army.destination:
                    color = world.civilizations[army.civilization_id - 1].color
                    start = camera.grid_to_screen(army.x, army.y)
                    end = camera.grid_to_screen(*army.destination)
                    pygame.draw.line(screen, color, start, end, 2)
                    pygame.draw.circle(screen, color, end, 6, 2)
        if flags["targets"]:
            for unit in sim.military.units.values():
                target = sim.military.units.get(unit.target_id)
                if target:
                    pygame.draw.line(screen, (255, 90, 80), camera.grid_to_screen(unit.x, unit.y),
                                     camera.grid_to_screen(target.x, target.y), 1)
        if selected_tile:
            x, y = camera.grid_to_screen(*selected_tile)
            pygame.draw.rect(screen, (255, 255, 255), (x, y, max(2, tile), max(2, tile)), 2)
        unit = sim.military.units.get(selected_unit)
        if unit:
            pygame.draw.circle(screen, (255, 255, 255), camera.grid_to_screen(unit.x, unit.y), 11, 2)
        screen.set_clip(None)
        pygame.draw.rect(screen, (65, 76, 86), view, 1)

    def draw_settlements(self, screen, camera, sim):
        for s in self.world.settlements:
            sx, sy = camera.grid_to_screen(s.x + 0.5, s.y + 0.5)
            if not camera.viewport.collidepoint(sx, sy):
                continue
            color = self.world.civ_by_id(s.civilization_id).color
            capital = s.settlement_type == "capital"
            size = max(4, min(10, int(camera.tile * (0.65 if capital else 0.42))))
            if capital:
                points = [(sx, sy - size), (sx + size, sy), (sx, sy + size), (sx - size, sy)]
                pygame.draw.polygon(screen, color, points)
                pygame.draw.polygon(screen, (255, 255, 255), points, 2)
            else:
                pygame.draw.circle(screen, color, (sx, sy), size)
                pygame.draw.circle(screen, DARK, (sx, sy), size + 1, 2)
            capture = sim.conquest.progress.get(s.settlement_id)
            if capture and capture["value"] > 0:
                attacker = self.world.civ_by_id(capture["attacker"])
                if attacker:
                    rect = pygame.Rect(sx - size - 4, sy - size - 4, (size + 4) * 2, (size + 4) * 2)
                    pygame.draw.arc(screen, attacker.color, rect, -math.pi / 2,
                                    -math.pi / 2 + math.tau * capture["value"], 3)

    def draw_units(self, screen, camera, sim):
        view = camera.viewport.inflate(20, 20)
        alpha = sim.alpha
        clusters = {}
        radius = max(3, min(7, int(camera.tile * 0.45)))
        for u in sim.military.units.values():
            x = u.previous_x + (u.x - u.previous_x) * alpha
            y = u.previous_y + (u.y - u.previous_y) * alpha
            sx, sy = camera.grid_to_screen(x, y)
            if not view.collidepoint(sx, sy):
                continue
            if camera.tile < 4:
                key = (u.civilization_id, int(x) // 4, int(y) // 4)
                entry = clusters.setdefault(key, [0, 0, 0])
                entry[0] += sx
                entry[1] += sy
                entry[2] += 1
                continue
            color = self.world.civilizations[u.civilization_id - 1].color
            draw_unit(screen, u.unit_type, color, int(sx), int(sy), radius)
            if u.health < u.max_health and camera.tile >= 9:
                width = radius * 2
                pygame.draw.rect(screen, DARK, (sx - radius, sy - radius - 5, width, 2))
                pygame.draw.rect(screen, (100, 220, 100),
                                 (sx - radius, sy - radius - 5, width * u.health / u.max_health, 2))
        for (civ_id, _, _), (sx, sy, count) in clusters.items():
            center = (sx / count, sy / count)
            size = min(7, 2 + int(math.sqrt(count)))
            pygame.draw.circle(screen, self.world.civilizations[civ_id - 1].color, center, size)
            pygame.draw.circle(screen, (255, 255, 255), center, size, 1)

    def draw_influence(self, screen, camera, sim):
        layer = pygame.Surface(camera.viewport.size, pygame.SRCALPHA)
        for army in sim.military.armies.values():
            x, y = camera.grid_to_screen(army.x, army.y)
            color = self.world.civilizations[army.civilization_id - 1].color
            radius = (4 + math.sqrt(len(army.units))) * camera.tile
            pygame.draw.circle(layer, (*color, 50), (x - camera.viewport.x, y - camera.viewport.y), radius)
        screen.blit(layer, camera.viewport.topleft)

    def draw_minimap(self, screen, camera, sim, flags):
        world = self.world
        mini = pygame.Rect(camera.viewport.right - 170, camera.viewport.y + 10, 160, 112)
        key = (flags["territory"], world.territory_revision)
        if key not in self.minis:
            self.minis[key] = pygame.transform.scale(self.claimed if flags["territory"] else self.plain, mini.size)
        screen.blit(self.minis[key], mini)
        sx, sy = mini.width / world.width, mini.height / world.height
        for s in world.settlements:
            pygame.draw.circle(screen, world.civilizations[s.civilization_id - 1].color,
                               (mini.x + (s.x + 0.5) * sx, mini.y + (s.y + 0.5) * sy),
                               3 if s.settlement_type == "capital" else 2)
        if flags["units"]:
            for army in sim.military.armies.values():
                pygame.draw.rect(screen, (255, 255, 255), (mini.x + army.x * sx, mini.y + army.y * sy, 2, 2))
        gx0, gy0 = camera.screen_to_grid(camera.viewport.topleft)
        gx1, gy1 = camera.screen_to_grid(camera.viewport.bottomright)
        window = pygame.Rect(mini.x + gx0 * sx, mini.y + gy0 * sy, (gx1 - gx0) * sx, (gy1 - gy0) * sy)
        pygame.draw.rect(screen, (255, 255, 255), window.clip(mini), 1)
        pygame.draw.rect(screen, (230, 235, 240), mini, 1)


