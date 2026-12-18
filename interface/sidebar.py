import pygame

from config import BOTTOM_BAR_HEIGHT, PANEL_WIDTH, TOP_BAR_HEIGHT
from interface.theme import HIGHLIGHT, LINE, MUTED, PANEL, TEXT


class Sidebar:
    def __init__(self):
        self.scroll = 0
        self.content_height = 0
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.civ_rows = []

    def scroll_by(self, wheel):
        limit = max(0, self.content_height - self.rect.height)
        self.scroll = max(0, min(limit, self.scroll - wheel * 40))

    def click(self, position):
        for rect, civ_id in self.civ_rows:
            if rect.collidepoint(position):
                return civ_id
        return None

    def draw(self, app):
        screen, world, sim = app.screen, app.world, app.sim
        w, h = screen.get_size()
        self.rect = pygame.Rect(w - PANEL_WIDTH, TOP_BAR_HEIGHT, PANEL_WIDTH,
                                h - TOP_BAR_HEIGHT - BOTTOM_BAR_HEIGHT)
        pygame.draw.rect(screen, PANEL, self.rect)
        screen.set_clip(self.rect)
        px = self.rect.x + 15
        y = self.rect.y + 14 - self.scroll

        def line(text, color=MUTED, font=app.small, step=20):
            nonlocal y
            screen.blit(font.render(str(text), True, color), (px, y))
            y += step

        def heading(text):
            nonlocal y
            y += 6
            pygame.draw.line(screen, LINE, (px, y), (w - 15, y))
            y += 10
            line(text, TEXT, app.title_font, 30)

        line("WORLD INSPECTOR", TEXT, app.title_font, 32)
        line(f"Map: {world.width} × {world.height}")
        line(f"Seed: {world.seed}")
        unit = sim.military.units.get(app.selected_unit)
        if unit:
            army = sim.military.armies[unit.army_id]
            target = sim.military.units.get(unit.target_id)
            heading("SELECTED UNIT")
            line(f"{unit.unit_type.title()} #{unit.unit_id}", TEXT)
            line(world.civilizations[unit.civilization_id - 1].name)
            line(f"Health: {unit.health:.0f} / {unit.max_health:.0f}")
            line(f"Position: {int(unit.x)}, {int(unit.y)}")
            line(f"Order: {army.order.title()} ({unit.state})")
            line(f"Target: {target.unit_type.title() + ' #' + str(target.unit_id) if target else 'None'}")
            line(f"Army #{army.army_id}: {len(army.units)} units, {army.formation}")
        if app.selected_tile:
            tx, ty = app.selected_tile
            owner = world.civilization_at(tx, ty)
            node = world.resource_at(tx, ty)
            town = world.settlement_at(tx, ty)
            heading("SELECTED TILE")
            line(f"Position: {tx}, {ty}")
            line(f"Terrain: {world.tiles[ty][tx].title()}")
            line(f"Owner: {owner.name if owner else 'Unclaimed'}")
            if town:
                line(town.name)
                capture = app.sim.conquest.progress.get(town.settlement_id)
                if capture and capture["value"] > 0:
                    attacker = world.civ_by_id(capture["attacker"])
                    line(f"Under occupation: {capture['value'] * 100:.0f}%")
                    if attacker:
                        line(f"Occupying force: {attacker.name}")
            if node:
                line(f"Deposit: {node.resource_type.title()} ({node.amount})")
        heading(f"CIVILIZATIONS ({len(world.civilizations)})")
        self.civ_rows = []
        for civ in world.civilizations:
            row = pygame.Rect(px - 5, y - 2, PANEL_WIDTH - 20, 25)
            if civ.civilization_id == app.selected_civ_id:
                pygame.draw.rect(screen, HIGHLIGHT, row, border_radius=4)
            self.civ_rows.append((row.clip(self.rect), civ.civilization_id))
            pygame.draw.circle(screen, civ.color, (px + 7, y + 9), 6)
            screen.blit(app.small.render(civ.name, True, TEXT), (px + 20, y))
            screen.blit(app.small.render(f"{civ.territory_tiles:,}", True, MUTED), (w - 54, y))
            y += 27
        civ = next((c for c in world.civilizations if c.civilization_id == app.selected_civ_id), None)
        if civ:
            data = sim.summary(civ.civilization_id)
            heading("MILITARY")
            line(civ.name, civ.color, app.font, 24)
            line(f"Status: {data['status']}", TEXT)
            line(f"Total units: {data['total']}")
            line(f"Infantry: {data['counts']['infantry']}")
            line(f"Archers: {data['counts']['archer']}")
            line(f"Cavalry: {data['counts']['cavalry']}")
            line(f"Spearmen: {data['counts']['spearman']}")
            line(f"Armies: {len(data['armies'])}")
            line(f"Strength: {data['strength']:.0f}")
            for army in data["armies"]:
                y += 4
                line(f"#{army.army_id} {army.role.title()}: {len(army.units)} units, {army.strength:.0f}", TEXT)
                line(f"{army.order.title()}, {army.formation} formation")
                if army.destination:
                    line(f"To {int(army.destination[0])}, {int(army.destination[1])}")
            heading("CIVILIZATION DETAILS")
            line(f"Capital: {civ.capital[0]}, {civ.capital[1]}")
            line(f"Territory: {civ.territory_tiles:,} tiles")
            line(f"Settlements: {len(civ.settlements)}")
            line(f"Status: {'Eliminated' if civ.eliminated else 'Active'}")
            if civ.capital_lost:
                line("Capital lost", (230, 115, 85))
            heading("RESOURCES")
            for name, amount in civ.resources.items():
                line(f"{name.title()}: {amount}")
        heading("RECENT WAR EVENTS")
        events = list(reversed(sim.conquest.events[-9:]))
        if not events:
            line("No captures recorded")
        for event_time, message in events:
            line(f"{event_time:,.0f}s  {message}", TEXT, app.small, 28)
        self.content_height = y + self.scroll - self.rect.y + 10
        screen.set_clip(None)


