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
from engine.world import BIOMES, World

BG = (22, 27, 33)
PANEL = (31, 38, 46)
PANEL_ALT = (39, 47, 56)
TEXT = (229, 234, 239)
MUTED = (158, 169, 180)
ACCENT = (89, 166, 220)

class SimulatorApp:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(APP_TITLE + " | Milestone 1")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 16)
        self.small = pygame.font.SysFont("segoeui", 13)
        self.title_font = pygame.font.SysFont("segoeui", 21, bold=True)
        self.width = 180
        self.height = 140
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
        self.zoom = min(1.0, self._available_map_width() / (self.width * BASE_TILE_SIZE))
        self.zoom = max(MIN_ZOOM, self.zoom)
        self.camera_x = 0
        self.camera_y = 0
        self.fit_map()
        self.status = f"Generated world with seed {self.seed}"

    def _available_map_width(self):
        return max(300, self.screen.get_width() - PANEL_WIDTH - 24)

    def fit_map(self):
        map_area = self.map_rect()
        base = BASE_TILE_SIZE
        scale = min(map_area.width / (self.width * base), map_area.height / (self.height * base))
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM, scale))
        self.camera_x = 0.0
        self.camera_y = 0.0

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
        self.draw_text("CIVILIZATION WAR SIMULATOR", 18, 8, TEXT, self.title_font)
        self.draw_text("MILESTONE 1  |  PROCEDURAL WORLD GENERATOR", 20, 34, MUTED, self.small)
        button = pygame.Rect(w - 172, 12, 154, 34)
        pygame.draw.rect(self.screen, ACCENT, button, border_radius=5)
        label = self.font.render("Generate new world  [N]", True, (255, 255, 255))
        self.screen.blit(label, label.get_rect(center=button.center))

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
                color = BIOMES[self.world.tiles[y][x]]
                cell = pygame.Rect(round(sx), round(sy), max(1, round(tile + 0.5)), max(1, round(tile + 0.5)))
                pygame.draw.rect(self.screen, color, cell)
                if self.show_grid and tile >= 7:
                    pygame.draw.rect(self.screen, (0, 0, 0, 35), cell, 1)
        if self.show_starts:
            for start in self.world.starts:
                sx = rect.x + (start.x + 0.5) * tile - self.camera_x
                sy = rect.y + (start.y + 0.5) * tile - self.camera_y
                if rect.collidepoint(sx, sy):
                    radius = max(4, min(11, int(tile * 0.65)))
                    pygame.draw.circle(self.screen, (25, 28, 32), (round(sx), round(sy)), radius + 2)
                    pygame.draw.circle(self.screen, start.color, (round(sx), round(sy)), radius)
                    pygame.draw.circle(self.screen, (245, 245, 245), (round(sx), round(sy)), radius, 1)
                    if tile >= 9:
                        label = self.small.render(str(start.civilization_id), True, (255, 255, 255))
                        self.screen.blit(label, label.get_rect(center=(round(sx), round(sy))))
        if self.show_minimap:
            self.draw_minimap()

    def draw_minimap(self):
        rect = self.map_rect()
        mini_w, mini_h = 160, 112
        mini = pygame.Rect(rect.right - mini_w - 10, rect.y + 10, mini_w, mini_h)
        pygame.draw.rect(self.screen, (16, 20, 24), mini)
        sx = mini_w / self.width
        sy = mini_h / self.height
        for y in range(self.height):
            for x in range(self.width):
                color = BIOMES[self.world.tiles[y][x]]
                pygame.draw.rect(self.screen, color,
                                 (mini.x + int(x * sx), mini.y + int(y * sy),
                                  max(1, int(sx + 0.5)), max(1, int(sy + 0.5))))
        for start in self.world.starts:
            px = mini.x + int((start.x + 0.5) * sx)
            py = mini.y + int((start.y + 0.5) * sy)
            pygame.draw.circle(self.screen, start.color, (px, py), 3)
        pygame.draw.rect(self.screen, (230, 235, 240), mini, 1)

    def draw_sidebar(self):
        w, h = self.screen.get_size()
        x = w - PANEL_WIDTH
        pygame.draw.rect(self.screen, PANEL, (x, TOP_BAR_HEIGHT, PANEL_WIDTH, h - TOP_BAR_HEIGHT - BOTTOM_BAR_HEIGHT))
        px = x + 16
        y = TOP_BAR_HEIGHT + 16
        self.draw_text("WORLD INSPECTOR", px, y, TEXT, self.title_font)
        y += 38
        self.draw_text("World dimensions", px, y, MUTED, self.small)
        y += 19
        self.draw_text(f"{self.width} × {self.height} tiles", px, y)
        y += 28
        self.draw_text("World seed", px, y, MUTED, self.small)
        y += 19
        self.draw_text(str(self.seed), px, y)
        y += 28
        self.draw_text("Civilization starting sites", px, y, MUTED, self.small)
        y += 22
        for start in self.world.starts:
            pygame.draw.circle(self.screen, start.color, (px + 7, y + 8), 6)
            self.draw_text(f"Civilization {start.civilization_id}", px + 20, y)
            self.draw_text(f"({start.x}, {start.y})", px + 145, y, MUTED, self.small)
            y += 23
        y += 8
        pygame.draw.line(self.screen, (65, 76, 86), (px, y), (w - 16, y), 1)
        y += 14
        self.draw_text("BIOME DISTRIBUTION", px, y, TEXT, self.title_font)
        y += 34
        counts = self.world.biome_counts()
        total = self.width * self.height
        for biome, color in BIOMES.items():
            count = counts[biome]
            if count == 0:
                continue
            pygame.draw.rect(self.screen, color, (px, y + 3, 10, 10))
            self.draw_text(biome.title(), px + 18, y, MUTED)
            pct = count * 100 / total
            self.draw_text(f"{pct:4.1f}%", w - 65, y, TEXT, self.small)
            y += 21
        y += 8
        pygame.draw.line(self.screen, (65, 76, 86), (px, y), (w - 16, y), 1)
        y += 14
        self.draw_text("VIEW CONTROLS", px, y, TEXT, self.title_font)
        y += 31
        controls = [
            ("Wheel", "Zoom"),
            ("Right / middle drag", "Pan"),
            ("F", "Fit entire map"),
            ("G", "Toggle grid"),
            ("M", "Toggle minimap"),
            ("N", "New random world"),
            ("Esc", "Quit"),
        ]
        for key, action in controls:
            self.draw_text(key, px, y, ACCENT, self.small)
            self.draw_text(action, px + 112, y, MUTED, self.small)
            y += 21

    def draw_bottom_bar(self):
        h = self.screen.get_height()
        pygame.draw.rect(self.screen, PANEL, (0, h - BOTTOM_BAR_HEIGHT, self.screen.get_width(), BOTTOM_BAR_HEIGHT))
        self.draw_text(self.status, 14, h - 26, MUTED, self.small)
        right = f"Zoom {self.zoom:.2f}x   |   Generation {self.generation_ms:.1f} ms   |   {self.clock.get_fps():.0f} FPS"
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
        max_x = max(0, self.width * self.tile_size() - rect.width)
        max_y = max(0, self.height * self.tile_size() - rect.height)
        self.camera_x = max(0, min(max_x, self.camera_x))
        self.camera_y = max(0, min(max_y, self.camera_y))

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
        elif event.type == pygame.MOUSEWHEEL:
            self.zoom_at(pygame.mouse.get_pos(), 1.15 if event.y > 0 else 1 / 1.15)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button in (2, 3):
                self.dragging = True
                self.last_mouse = event.pos
            elif event.button == 1:
                w = self.screen.get_width()
                button = pygame.Rect(w - 172, 12, 154, 34)
                if button.collidepoint(event.pos):
                    self.generate_world()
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
