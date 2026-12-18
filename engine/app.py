import math
import random

import pygame

from config import (
    APP_TITLE,
    BOTTOM_BAR_HEIGHT,
    DEFAULT_CIVILIZATIONS,
    DEFAULT_MAX_HEIGHT,
    DEFAULT_MAX_WIDTH,
    DEFAULT_MIN_HEIGHT,
    DEFAULT_MIN_WIDTH,
    FPS,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    PANEL_WIDTH,
    SPEEDS,
    TOP_BAR_HEIGHT,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    ZOOM_STEP,
)
from engine.camera import Camera
from engine.simulation import Simulation
from engine.world import World
from interface.controls_panel import ControlsPanel
from interface.overlays import MapRenderer
from interface.sidebar import Sidebar
from interface.theme import ACCENT, BG, MUTED, OFF, PANEL, TEXT

TOGGLE_KEYS = {
    pygame.K_g: "grid", pygame.K_m: "minimap", pygame.K_t: "territory", pygame.K_r: "resources",
    pygame.K_u: "units", pygame.K_v: "destinations", pygame.K_x: "targets", pygame.K_i: "influence",
}
SPEED_KEYS = dict(zip((pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4), SPEEDS))


class SimulatorApp:
    def __init__(self, civilizations=DEFAULT_CIVILIZATIONS, seed=None):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(APP_TITLE + " | Milestone 4")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 16)
        self.small = pygame.font.SysFont("segoeui", 13)
        self.title_font = pygame.font.SysFont("segoeui", 18, bold=True)
        self.civ_count = civilizations
        self.flags = {"grid": False, "minimap": True, "territory": True, "resources": True,
                      "units": True, "destinations": False, "targets": False, "influence": False}
        self.controls = ControlsPanel()
        self.sidebar = Sidebar()
        self.drag_button = None
        self.last_mouse = (0, 0)
        self.sim = None
        self.generate_world(seed)

    def generate_world(self, seed=None):
        rng = random.Random(seed) if seed is not None else random.Random()
        seed = seed if seed is not None else rng.randint(10000, 99999999)
        width = rng.randint(DEFAULT_MIN_WIDTH, DEFAULT_MAX_WIDTH)
        height = rng.randint(DEFAULT_MIN_HEIGHT, DEFAULT_MAX_HEIGHT)
        speed = self.sim.speed if self.sim else 1
        self.world = World(width, height, seed, self.civ_count)
        self.sim = Simulation(self.world)
        self.sim.speed = speed
        self.renderer = MapRenderer(self.world)
        self.camera = Camera(width, height, self.map_rect())
        self.selected_civ_id = 1 if self.world.civilizations else 0
        self.selected_tile = None
        self.selected_unit = 0
        self.drag_button = None
        self.sidebar.scroll = 0
        self.status = f"Generated {len(self.world.civilizations)} civilizations"
        self.clock.tick()

    def map_rect(self):
        w, h = self.screen.get_size()
        return pygame.Rect(12, TOP_BAR_HEIGHT + 10, max(100, w - PANEL_WIDTH - 24),
                           max(100, h - TOP_BAR_HEIGHT - BOTTOM_BAR_HEIGHT - 20))

    def buttons(self):
        w = self.screen.get_width()
        return {"new": pygame.Rect(w - 474, 12, 105, 34), "territory": pygame.Rect(w - 361, 12, 110, 34),
                "resources": pygame.Rect(w - 243, 12, 117, 34), "controls": pygame.Rect(w - 118, 12, 104, 34)}

    def draw(self):
        self.screen.fill(BG)
        self.renderer.draw(self.screen, self.camera, self.sim, self.flags,
                           self.selected_tile, self.selected_unit)
        if self.flags["minimap"]:
            self.renderer.draw_minimap(self.screen, self.camera, self.sim, self.flags)
        self.sidebar.draw(self)
        self.draw_topbar()
        self.draw_bottom_bar()
        if self.controls.visible:
            self.controls.draw(self.screen, self.font, self.small, self.title_font)
        pygame.display.flip()

    def draw_topbar(self):
        pygame.draw.rect(self.screen, PANEL, (0, 0, self.screen.get_width(), TOP_BAR_HEIGHT))
        self.screen.blit(self.title_font.render("CIVILIZATION WAR SIMULATOR", True, TEXT), (18, 7))
        self.screen.blit(self.small.render("MILESTONE 4  |  SETTLEMENT CONQUEST AND DYNAMIC TERRITORY", True, MUTED), (20, 34))
        labels = {"new": "New world [N]", "territory": "Territory [T]",
                  "resources": "Resources [R]", "controls": "Controls"}
        for key, rect in self.buttons().items():
            pygame.draw.rect(self.screen, ACCENT if self.flags.get(key, True) else OFF, rect, border_radius=5)
            surface = self.small.render(labels[key], True, (255, 255, 255))
            self.screen.blit(surface, surface.get_rect(center=rect.center))

    def draw_bottom_bar(self):
        w, h = self.screen.get_size()
        pygame.draw.rect(self.screen, PANEL, (0, h - BOTTOM_BAR_HEIGHT, w, BOTTOM_BAR_HEIGHT))
        state = "PAUSED" if self.sim.paused else f"{self.sim.speed}x"
        outcome = "VICTORY" if self.world.victory else self.status
        left = f"{state}  |  Time {self.sim.time:.0f}s  |  {outcome}"
        right = (f"Zoom {self.camera.zoom:.2f}x  |  {len(self.sim.military.units)} units  |  "
                 f"{self.sim.military.deaths} fallen  |  {self.clock.get_fps():.0f} FPS")
        self.screen.blit(self.small.render(left, True, MUTED), (14, h - 26))
        surface = self.small.render(right, True, MUTED)
        self.screen.blit(surface, (w - surface.get_width() - 14, h - 26))

    def select_at(self, position):
        if not self.camera.viewport.collidepoint(position):
            return
        tx, ty = self.camera.screen_to_grid(position)
        if not (0 <= tx < self.world.width and 0 <= ty < self.world.height):
            return
        best, best_distance = None, 10.0
        if self.flags["units"]:
            for unit in self.sim.military.units.values():
                d = math.dist(position, self.camera.grid_to_screen(unit.x, unit.y))
                if d < best_distance:
                    best, best_distance = unit, d
        self.selected_unit = best.unit_id if best else 0
        self.selected_tile = (tx, ty)
        town = self.world.settlement_at(tx, ty)
        owner = self.world.civilization_at(tx, ty)
        if best:
            self.selected_civ_id = best.civilization_id
        elif town:
            self.selected_civ_id = town.civilization_id
        elif owner:
            self.selected_civ_id = owner.civilization_id
        self.sidebar.scroll = 0
        self.status = f"Selected tile ({tx}, {ty})"

    def left_click(self, position):
        if self.controls.visible:
            if self.controls.close_rect.collidepoint(position):
                self.controls.visible = False
            if self.controls.rect.collidepoint(position):
                return
        buttons = self.buttons()
        if buttons["new"].collidepoint(position):
            self.generate_world()
        elif buttons["territory"].collidepoint(position):
            self.flags["territory"] = not self.flags["territory"]
        elif buttons["resources"].collidepoint(position):
            self.flags["resources"] = not self.flags["resources"]
        elif buttons["controls"].collidepoint(position):
            if self.controls.visible:
                self.controls.visible = False
            else:
                self.controls.open(self.screen.get_size())
        elif self.sidebar.rect.collidepoint(position):
            self.selected_civ_id = self.sidebar.click(position) or self.selected_civ_id
        else:
            self.select_at(position)

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            if self.controls.visible:
                self.controls.visible = False
            elif self.selected_tile or self.selected_unit:
                self.selected_tile, self.selected_unit = None, 0
            else:
                return False
        elif key == pygame.K_n:
            self.generate_world()
        elif key == pygame.K_f:
            self.camera.fit()
        elif key == pygame.K_c:
            self.camera.center()
        elif key == pygame.K_SPACE:
            self.sim.paused = not self.sim.paused
        elif key in SPEED_KEYS:
            self.sim.speed = SPEED_KEYS[key]
        elif key in TOGGLE_KEYS:
            name = TOGGLE_KEYS[key]
            self.flags[name] = not self.flags[name]
        return True

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.VIDEORESIZE:
            size = (max(MIN_WINDOW_WIDTH, event.w), max(MIN_WINDOW_HEIGHT, event.h))
            if size != self.screen.get_size() or size != event.size:
                self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            self.camera.resize(self.map_rect())
            self.drag_button = None
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.drag_button = None
        elif event.type == pygame.KEYDOWN:
            return self.handle_key(event.key)
        elif event.type == pygame.MOUSEWHEEL:
            position = pygame.mouse.get_pos()
            if self.controls.visible and self.controls.rect.collidepoint(position):
                self.controls.scroll_by(event.y)
            elif self.sidebar.rect.collidepoint(position):
                self.sidebar.scroll_by(event.y)
            elif self.camera.viewport.collidepoint(position) and event.y:
                self.camera.zoom_at(position, ZOOM_STEP ** event.y)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            blocked = self.controls.visible and self.controls.rect.collidepoint(event.pos)
            if event.button in (2, 3):
                if self.drag_button is None and not blocked and self.camera.viewport.collidepoint(event.pos):
                    self.drag_button = event.button
                    self.last_mouse = event.pos
            elif event.button == 1:
                self.left_click(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == self.drag_button:
                self.drag_button = None
        elif event.type == pygame.MOUSEMOTION and self.drag_button is not None:
            if not event.buttons[self.drag_button - 1]:
                self.drag_button = None
            else:
                self.camera.pan(event.pos[0] - self.last_mouse[0], event.pos[1] - self.last_mouse[1])
                self.last_mouse = event.pos
        return True

    def run(self):
        running = True
        while running:
            elapsed = self.clock.tick(FPS) / 1000
            for event in pygame.event.get():
                if not self.handle_event(event):
                    running = False
                    break
            if running:
                self.sim.advance(elapsed)
                self.draw()


