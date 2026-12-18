import pygame

from interface.theme import ACCENT, LINE, MUTED, PANEL, TEXT

SECTIONS = [
    (
        "Camera",
        [
            ("Pan camera", "Right mouse drag"),
            ("Alternative pan", "Middle mouse drag"),
            ("Zoom in", "Wheel up"),
            ("Zoom out", "Wheel down"),
            ("Fit world to screen", "F"),
            ("Center camera", "C"),
        ],
    ),
    (
        "World",
        [
            ("Generate new world", "N"),
            ("Toggle grid", "G"),
            ("Toggle minimap", "M"),
            ("Toggle territory overlay", "T"),
            ("Toggle resource overlay", "R"),
        ],
    ),
    (
        "Simulation",
        [
            ("Pause or resume", "Space"),
            ("Normal speed", "1"),
            ("2x speed", "2"),
            ("4x speed", "3"),
            ("8x speed", "4"),
        ],
    ),
    (
        "Military overlays",
        [
            ("Show units", "U"),
            ("Army destinations", "V"),
            ("Attack targets", "X"),
            ("Army influence", "I"),
        ],
    ),
    (
        "Conquest",
        [
            ("Capture a settlement", "Hold it with a larger force"),
            ("Stop an occupation", "Move defenders into the settlement"),
            ("Capital capture", "Takes longer and weakens the owner"),
            ("Civilization elimination", "Lose every settlement"),
            ("Victory", "Become the last surviving civilization"),
        ],
    ),
    (
        "Information",
        [
            ("Inspect tile or unit", "Left click"),
            ("Select civilization", "Click in sidebar"),
            ("Scroll sidebar or panel", "Wheel"),
            ("Open controls", "Controls button"),
            ("Close panel", "Escape"),
            ("Clear selection", "Escape"),
            ("Quit (nothing selected)", "Escape"),
        ],
    ),
]


class ControlsPanel:
    def __init__(self):
        self.visible = False
        self.scroll = 0
        self.max_scroll = 0
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.close_rect = pygame.Rect(0, 0, 0, 0)

    def layout(self, size):
        width, height = size
        self.rect = pygame.Rect(0, 0, 460, min(600, height - 120))
        self.rect.center = (width // 2, height // 2)
        self.close_rect = pygame.Rect(self.rect.right - 82, self.rect.y + 12, 68, 28)
        content = sum(40 + 30 * len(rows) for _, rows in SECTIONS)
        self.max_scroll = max(0, content - (self.rect.height - 64))
        self.scroll = max(0, min(self.scroll, self.max_scroll))

    def open(self, size):
        self.visible = True
        self.scroll = 0
        self.layout(size)

    def scroll_by(self, wheel):
        self.scroll = max(0, min(self.max_scroll, self.scroll - wheel * 40))

    def draw(self, screen, font, small, title):
        self.layout(screen.get_size())
        pygame.draw.rect(screen, PANEL, self.rect, border_radius=8)
        pygame.draw.rect(screen, ACCENT, self.rect, 1, border_radius=8)
        screen.blit(
            title.render("CONTROLS", True, TEXT), (self.rect.x + 18, self.rect.y + 12)
        )
        pygame.draw.rect(screen, LINE, self.close_rect, border_radius=4)
        label = small.render("Close", True, TEXT)
        screen.blit(label, label.get_rect(center=self.close_rect.center))
        body = pygame.Rect(
            self.rect.x + 8,
            self.rect.y + 52,
            self.rect.width - 16,
            self.rect.height - 60,
        )
        screen.set_clip(body)
        y = body.y - self.scroll
        for heading, rows in SECTIONS:
            screen.blit(font.render(heading, True, ACCENT), (body.x + 12, y + 8))
            y += 40
            for action, key in rows:
                screen.blit(small.render(action, True, MUTED), (body.x + 14, y + 4))
                text = small.render(key, True, TEXT)
                box = pygame.Rect(0, y, max(28, text.get_width() + 16), 25)
                box.right = body.right - 18
                pygame.draw.rect(screen, (48, 58, 69), box, border_radius=4)
                pygame.draw.rect(screen, LINE, box, 1, border_radius=4)
                screen.blit(text, text.get_rect(center=box.center))
                y += 30
        screen.set_clip(None)
        if self.max_scroll:
            track = body.height
            thumb = max(30, track * track // (track + self.max_scroll))
            top = body.y + (track - thumb) * self.scroll // self.max_scroll
            pygame.draw.rect(screen, ACCENT, (self.rect.right - 7, top, 3, thumb))
