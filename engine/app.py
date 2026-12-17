import random
import time

import pygame

from config import (
    APP_TITLE,
    BASE_TILE_SIZE,
    BOTTOM_BAR_HEIGHT,
    DEFAULT_CIVILIZATIONS,
    DEFAULT_MAX_HEIGHT,
    DEFAULT_MAX_WIDTH,
    DEFAULT_MIN_HEIGHT,
    DEFAULT_MIN_WIDTH,
    FPS,
    MAX_ZOOM,
    MIN_ZOOM,
    PANEL_WIDTH,
    TOP_BAR_HEIGHT,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from engine.world import BIOMES, RESOURCE_COLORS, World

BG = (22, 27, 33)
PANEL = (31, 38, 46)
TEXT = (229, 234, 239)
MUTED = (158, 169, 180)
ACCENT = (89, 166, 220)

class SimulatorApp:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(APP_TITLE + " | Milestone 2")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 16)
        self.small = pygame.font.SysFont("segoeui", 13)
        self.title_font = pygame.font.SysFont("segoeui", 20, bold=True)
        self.civ_count = DEFAULT_CIVILIZATIONS
        self.seed = random.randint(10000, 99999999)
        self.world = None
        self.zoom = 1.0
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.dragging = False
        self.last_mouse = (0, 0)
        self.show_grid = False
        self.show_starts = True
        self.show_minimap = True
        self.show_territory = True
        self.show_resources = True
        self.selected_civ_id = 1
        self.selected_tile = None
        self.status = "Ready"
        self.generation_ms = 0.0
        self.generate_world()

    def generate_world(self):
        started = time.perf_counter()
        self.seed = random.randint(10000, 99999999)
        self.width = random.randint(DEFAULT_MIN_WIDTH, DEFAULT_MAX_WIDTH)
        self.height = random.randint(DEFAULT_MIN_HEIGHT, DEFAULT_MAX_HEIGHT)
        self.world = World(self.width, self.height, self.seed, self.civ_count)
        self.generation_ms = (time.perf_counter() - started) * 1000
        self.selected_civ_id = self.world.civilizations[0].civilization_id if self.world.civilizations else 0
        self.selected_tile = None
        self.fit_map()
        self.status = f"Generated {len(self.world.civilizations)} civilizations"

    def map_rect(self):
        w, h = self.screen.get_size()
        return pygame.Rect(12, TOP_BAR_HEIGHT + 10, max(100, w - PANEL_WIDTH - 30),
                          max(100, h - TOP_BAR_HEIGHT - BOTTOM_BAR_HEIGHT - 22))

    def tile_size(self):
        return max(2, BASE_TILE_SIZE * self.zoom)

    def draw_text(self, text, x, y, color=TEXT, font=None):
        surface = (font or self.font).render(str(text), True, color)
        self.screen.blit(surface, (x, y))
        return surface.get_height()

    def fit_map(self):
        rect = self.map_rect()
        scale = min(rect.width / (self.width * BASE_TILE_SIZE), rect.height / (self.height * BASE_TILE_SIZE))
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM, scale))
        self.camera_x = 0.0
        self.camera_y = 0.0

    def draw(self):
        self.screen.fill(BG)
        self.draw_topbar()
        self.draw_map()
        self.draw_sidebar()
        self.draw_bottom_bar()
        pygame.display.flip()

    def draw_topbar(self):
        w = self.screen.get_width()
        pygame.draw.rect(self.screen, PANEL, (0, 0, w, TOP_BAR_HEIGHT))
        self.draw_text("CIVILIZATION WAR SIMULATOR", 18, 7, TEXT, self.title_font)
        self.draw_text("MILESTONE 2  |  CIVILIZATIONS, TERRITORY AND RESOURCES", 20, 34, MUTED, self.small)
        buttons = [
            (pygame.Rect(w - 370, 12, 105, 34), "New world [N]"),
            (pygame.Rect(w - 255, 12, 110, 34), "Territory [T]"),
            (pygame.Rect(w - 135, 12, 117, 34), "Resources [R]")
        ]
        for rect, label in buttons:
            color = ACCENT if ("Territory" not in label or self.show_territory) and ("Resources" not in label or self.show_resources) else (75, 87, 98)
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            surf = self.small.render(label, True, (255, 255, 255))
            self.screen.blit(surf, surf.get_rect(center=rect.center))

    def _blend(self, base, overlay, alpha=0.34):
        return tuple(int(base[i] * (1 - alpha) + overlay[i] * alpha) for i in range(3))

    def draw_map(self):
        rect = self.map_rect()
        pygame.draw.rect(self.screen, (15, 20, 24), rect)
        pygame.draw.rect(self.screen, (65, 76, 86), rect, 1)
        tile = self.tile_size()
        start_x = max(0, int(self.camera_x // tile))
        start_y = max(0, int(self.camera_y // tile))
        end_x = min(self.width, int((self.camera_x + rect.width) // tile) + 2)
        end_y = min(self.height, int((self.camera_y + rect.height) // tile) + 2)
        for y in range(start_y, end_y):
            for x in range(start_x, end_x):
                sx = rect.x + x * tile - self.camera_x
                sy = rect.y + y * tile - self.camera_y
                biome = self.world.tiles[y][x]
                color = BIOMES[biome]
                owner = self.world.ownership[y][x]
                if self.show_territory and owner:
                    civ_color = self.world.civilizations[owner - 1].color
                    color = self._blend(color, civ_color, 0.43)
                cell = pygame.Rect(round(sx), round(sy), max(1, round(tile + 0.5)), max(1, round(tile + 0.5)))
                pygame.draw.rect(self.screen, color, cell)
                if self.show_grid and tile >= 7:
                    pygame.draw.rect(self.screen, (0, 0, 0), cell, 1)
        if self.show_resources:
            for node in self.world.resources:
                sx = rect.x + (node.x + 0.5) * tile - self.camera_x
                sy = rect.y + (node.y + 0.5) * tile - self.camera_y
                if rect.collidepoint(sx, sy):
                    radius = max(2, min(5, int(tile * 0.28)))
                    pygame.draw.circle(self.screen, RESOURCE_COLORS[node.resource_type], (round(sx), round(sy)), radius)
        for settlement in self.world.settlements:
            sx = rect.x + (settlement.x + 0.5) * tile - self.camera_x
            sy = rect.y + (settlement.y + 0.5) * tile - self.camera_y
            if not rect.collidepoint(sx, sy):
                continue
            civ = self.world.civilizations[settlement.civilization_id - 1]
            size = max(4, min(10, int(tile * (0.65 if settlement.settlement_type == "capital" else 0.42))))
            if settlement.settlement_type == "capital":
                points = [(sx, sy - size), (sx + size, sy), (sx, sy + size), (sx - size, sy)]
                pygame.draw.polygon(self.screen, (25, 28, 32), [(round(px), round(py)) for px, py in points])
                points = [(sx, sy - size + 1), (sx + size - 1, sy), (sx, sy + size - 1), (sx - size + 1, sy)]
                pygame.draw.polygon(self.screen, civ.color, [(round(px), round(py)) for px, py in points])
            else:
                pygame.draw.circle(self.screen, (24, 27, 30), (round(sx), round(sy)), size + 1)
                pygame.draw.circle(self.screen, civ.color, (round(sx), round(sy)), size)
        if self.selected_tile:
            tx, ty = self.selected_tile
            sx = rect.x + tx * tile - self.camera_x
            sy = rect.y + ty * tile - self.camera_y
            pygame.draw.rect(self.screen, (255, 255, 255),
                             (round(sx), round(sy), max(2, round(tile)), max(2, round(tile))), 2)
        if self.show_minimap:
            self.draw_minimap()

    def draw_minimap(self):
        rect = self.map_rect()
        mini_w, mini_h = 160, 112
        mini = pygame.Rect(rect.right - mini_w - 10, rect.y + 10, mini_w, mini_h)
        pygame.draw.rect(self.screen, (16, 20, 24), mini)
        sx, sy = mini_w / self.width, mini_h / self.height
        for y in range(self.height):
            for x in range(self.width):
                color = BIOMES[self.world.tiles[y][x]]
                owner = self.world.ownership[y][x]
                if self.show_territory and owner:
                    color = self._blend(color, self.world.civilizations[owner - 1].color, 0.43)
                pygame.draw.rect(self.screen, color,
                                 (mini.x + int(x * sx), mini.y + int(y * sy),
                                  max(1, int(sx + 0.5)), max(1, int(sy + 0.5))))
        for settlement in self.world.settlements:
            px = mini.x + int((settlement.x + 0.5) * sx)
            py = mini.y + int((settlement.y + 0.5) * sy)
            color = self.world.civilizations[settlement.civilization_id - 1].color
            pygame.draw.circle(self.screen, color, (px, py), 2 if settlement.settlement_type == "capital" else 1)
        pygame.draw.rect(self.screen, (230, 235, 240), mini, 1)

    def draw_sidebar(self):
        w, h = self.screen.get_size()
        x = w - PANEL_WIDTH
        pygame.draw.rect(self.screen, PANEL, (x, TOP_BAR_HEIGHT, PANEL_WIDTH, h - TOP_BAR_HEIGHT - BOTTOM_BAR_HEIGHT))
        px, y = x + 15, TOP_BAR_HEIGHT + 14
        self.draw_text("WORLD INSPECTOR", px, y, TEXT, self.title_font)
        y += 34
        self.draw_text(f"Map: {self.width} × {self.height}", px, y, MUTED, self.small)
        y += 18
        self.draw_text(f"Seed: {self.seed}", px, y, MUTED, self.small)
        y += 27
        self.draw_text(f"CIVILIZATIONS ({len(self.world.civilizations)})", px, y, TEXT, self.title_font)
        y += 31
        for civ in self.world.civilizations:
            row = pygame.Rect(px - 5, y - 2, PANEL_WIDTH - 20, 27)
            if civ.civilization_id == self.selected_civ_id:
                pygame.draw.rect(self.screen, (54, 65, 77), row, border_radius=4)
            pygame.draw.circle(self.screen, civ.color, (px + 7, y + 9), 6)
            self.draw_text(civ.name, px + 20, y, TEXT, self.small)
            self.draw_text(f"{civ.territory_tiles:,}", x + PANEL_WIDTH - 54, y, MUTED, self.small)
            y += 29
        civ = next((c for c in self.world.civilizations if c.civilization_id == self.selected_civ_id), None)
        if civ:
            y += 6
            pygame.draw.line(self.screen, (65, 76, 86), (px, y), (w - 15, y), 1)
            y += 12
            self.draw_text("CIVILIZATION DETAILS", px, y, TEXT, self.title_font)
            y += 29
            self.draw_text(civ.name, px, y, civ.color, self.font)
            y += 25
            self.draw_text(f"Capital: {civ.capital[0]}, {civ.capital[1]}", px, y, MUTED, self.small)
            y += 20
            self.draw_text(f"Territory: {civ.territory_tiles:,} tiles", px, y, MUTED, self.small)
            y += 20
            self.draw_text(f"Settlements: {len(civ.settlements)}", px, y, MUTED, self.small)
            y += 26
            self.draw_text("STARTING RESOURCES", px, y, TEXT, self.title_font)
            y += 29
            for resource, amount in civ.resources.items():
                self.draw_text(resource.title(), px, y, MUTED, self.small)
                self.draw_text(str(amount), x + PANEL_WIDTH - 48, y, TEXT, self.small)
                y += 21
        if self.selected_tile:
            y = max(y + 8, h - 185)
            pygame.draw.line(self.screen, (65, 76, 86), (px, y), (w - 15, y), 1)
            y += 10
            tx, ty = self.selected_tile
            self.draw_text("SELECTED TILE", px, y, TEXT, self.title_font)
            y += 26
            self.draw_text(f"Position: {tx}, {ty}", px, y, MUTED, self.small)
            y += 19
            self.draw_text(f"Terrain: {self.world.tiles[ty][tx].title()}", px, y, MUTED, self.small)
            y += 19
            owner = self.world.civilization_at(tx, ty)
            self.draw_text(f"Owner: {owner.name if owner else 'Unclaimed'}", px, y, MUTED, self.small)
            y += 19
            resource = self.world.resource_at(tx, ty)
            if resource:
                self.draw_text(f"Deposit: {resource.resource_type.title()} ({resource.amount})", px, y, MUTED, self.small)

    def draw_bottom_bar(self):
        h = self.screen.get_height()
        pygame.draw.rect(self.screen, PANEL, (0, h - BOTTOM_BAR_HEIGHT, self.screen.get_width(), BOTTOM_BAR_HEIGHT))
        self.draw_text(self.status, 14, h - 26, MUTED, self.small)
        right = f"Zoom {self.zoom:.2f}x  |  {len(self.world.settlements)} settlements  |  {len(self.world.resources)} deposits  |  {self.clock.get_fps():.0f} FPS"
        surf = self.small.render(right, True, MUTED)
        self.screen.blit(surf, (self.screen.get_width() - surf.get_width() - 14, h - 26))

    def zoom_at(self, mouse_pos, factor):
        rect = self.map_rect()
        if not rect.collidepoint(mouse_pos):
            return
        old_tile = self.tile_size()
        world_x = (mouse_pos[0] - rect.x + self.camera_x) / old_tile
        world_y = (mouse_pos[1] - rect.y + self.camera_y) / old_tile
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom * factor))
        new_tile = self.tile_size()
        self.camera_x = world_x * new_tile - (mouse_pos[0] - rect.x)
        self.camera_y = world_y * new_tile - (mouse_pos[1] - rect.y)
        self.clamp_camera()

    def clamp_camera(self):
        rect = self.map_rect()
        self.camera_x = max(0, min(max(0, self.width * self.tile_size() - rect.width), self.camera_x))
        self.camera_y = max(0, min(max(0, self.height * self.tile_size() - rect.height), self.camera_y))

    def select_at(self, pos):
        rect = self.map_rect()
        if not rect.collidepoint(pos):
            return
        tile = self.tile_size()
        tx = int((pos[0] - rect.x + self.camera_x) // tile)
        ty = int((pos[1] - rect.y + self.camera_y) // tile)
        if 0 <= tx < self.width and 0 <= ty < self.height:
            self.selected_tile = (tx, ty)
            civ = self.world.civilization_at(tx, ty)
            settlement = self.world.settlement_at(tx, ty)
            if settlement:
                self.selected_civ_id = settlement.civilization_id
            elif civ:
                self.selected_civ_id = civ.civilization_id
            self.status = f"Selected tile ({tx}, {ty})"

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.VIDEORESIZE:
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            self.fit_map()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_n:
                self.generate_world()
            elif event.key == pygame.K_f:
                self.fit_map()
            elif event.key == pygame.K_g:
                self.show_grid = not self.show_grid
            elif event.key == pygame.K_m:
                self.show_minimap = not self.show_minimap
            elif event.key == pygame.K_t:
                self.show_territory = not self.show_territory
            elif event.key == pygame.K_r:
                self.show_resources = not self.show_resources
        elif event.type == pygame.MOUSEWHEEL:
            self.zoom_at(pygame.mouse.get_pos(), 1.15 if event.y > 0 else 1 / 1.15)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button in (2, 3):
                self.dragging = True
                self.last_mouse = event.pos
            elif event.button == 1:
                w = self.screen.get_width()
                if pygame.Rect(w - 370, 12, 105, 34).collidepoint(event.pos):
                    self.generate_world()
                elif pygame.Rect(w - 255, 12, 110, 34).collidepoint(event.pos):
                    self.show_territory = not self.show_territory
                elif pygame.Rect(w - 135, 12, 117, 34).collidepoint(event.pos):
                    self.show_resources = not self.show_resources
                else:
                    self.select_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button in (2, 3):
                self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            dx = self.last_mouse[0] - event.pos[0]
            dy = self.last_mouse[1] - event.pos[1]
            self.camera_x += dx
            self.camera_y += dy
            self.last_mouse = event.pos
            self.clamp_camera()
        return True

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if not self.handle_event(event):
                    running = False
                    break
            if running:
                self.draw()
                self.clock.tick(FPS)
