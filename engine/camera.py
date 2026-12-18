from config import BASE_TILE_SIZE, MAX_ZOOM, MIN_ZOOM, PAN_MARGIN


class Camera:
    def __init__(self, map_width, map_height, viewport):
        self.world_width = map_width * BASE_TILE_SIZE
        self.world_height = map_height * BASE_TILE_SIZE
        self.viewport = viewport
        self.x = self.y = 0.0
        self.zoom = 1.0
        self.fit()

    @property
    def tile(self):
        return BASE_TILE_SIZE * self.zoom

    def fit_zoom(self):
        return min(self.viewport.width / self.world_width, self.viewport.height / self.world_height)

    def limit_zoom(self, zoom):
        return max(min(MIN_ZOOM, self.fit_zoom()), min(MAX_ZOOM, zoom))

    def fit(self):
        self.zoom = self.limit_zoom(self.fit_zoom())
        self.center()

    def center(self):
        self.x = (self.world_width - self.viewport.width / self.zoom) / 2
        self.y = (self.world_height - self.viewport.height / self.zoom) / 2
        self.clamp()

    def resize(self, viewport):
        mid = self.screen_to_world(self.viewport.center)
        self.viewport = viewport
        self.zoom = self.limit_zoom(self.zoom)
        self.x = mid[0] - viewport.width / 2 / self.zoom
        self.y = mid[1] - viewport.height / 2 / self.zoom
        self.clamp()

    def clamp(self):
        self.x = self._clamp_axis(self.x, self.world_width, self.viewport.width / self.zoom)
        self.y = self._clamp_axis(self.y, self.world_height, self.viewport.height / self.zoom)

    def _clamp_axis(self, value, world, view):
        if world <= view + 1e-6:
            return (world - view) / 2
        margin = PAN_MARGIN / self.zoom
        return max(-margin, min(world - view + margin, value))

    def pan(self, dx, dy):
        self.x -= dx / self.zoom
        self.y -= dy / self.zoom
        self.clamp()

    def zoom_at(self, position, factor):
        wx, wy = self.screen_to_world(position)
        self.zoom = self.limit_zoom(self.zoom * factor)
        self.x = wx - (position[0] - self.viewport.x) / self.zoom
        self.y = wy - (position[1] - self.viewport.y) / self.zoom
        self.clamp()

    def screen_to_world(self, position):
        return ((position[0] - self.viewport.x) / self.zoom + self.x,
                (position[1] - self.viewport.y) / self.zoom + self.y)

    def world_to_screen(self, wx, wy):
        return ((wx - self.x) * self.zoom + self.viewport.x,
                (wy - self.y) * self.zoom + self.viewport.y)

    def grid_to_screen(self, gx, gy):
        return self.world_to_screen(gx * BASE_TILE_SIZE, gy * BASE_TILE_SIZE)

    def screen_to_grid(self, position):
        wx, wy = self.screen_to_world(position)
        return (int(wx // BASE_TILE_SIZE), int(wy // BASE_TILE_SIZE))


