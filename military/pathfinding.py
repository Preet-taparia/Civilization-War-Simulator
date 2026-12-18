import heapq
from collections import OrderedDict, deque

MOVE_COST = {"grass": 1.0, "desert": 1.1, "forest": 1.6, "swamp": 2.2, "snow": 1.8}
BLOCKED = ("water", "mountain")
NEIGHBOURS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
              (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))


class Grid:
    def __init__(self, tiles, cache_size=512):
        self.height = len(tiles)
        self.width = len(tiles[0])
        self.cost = [[MOVE_COST.get(b, 0.0) for b in row] for row in tiles]
        self.sight_block = [[b == "mountain" for b in row] for row in tiles]
        self.cache = OrderedDict()
        self.cache_size = cache_size
        self.component = self._components()

    def walkable(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height and self.cost[int(y)][int(x)] > 0

    def _components(self):
        labels = [[0] * self.width for _ in range(self.height)]
        self.sizes = {}
        label = 0
        for sy in range(self.height):
            for sx in range(self.width):
                if labels[sy][sx] or not self.cost[sy][sx]:
                    continue
                label += 1
                labels[sy][sx] = label
                queue = deque([(sx, sy)])
                count = 0
                while queue:
                    x, y = queue.popleft()
                    count += 1
                    for dx, dy, _ in NEIGHBOURS[:4]:
                        nx, ny = x + dx, y + dy
                        if self.walkable(nx, ny) and not labels[ny][nx]:
                            labels[ny][nx] = label
                            queue.append((nx, ny))
                self.sizes[label] = count
        return labels

    def nearest_walkable(self, x, y, component=None, limit=30):
        x = max(0, min(self.width - 1, int(x)))
        y = max(0, min(self.height - 1, int(y)))
        for r in range(limit + 1):
            for yy in range(y - r, y + r + 1):
                for xx in range(x - r, x + r + 1):
                    if max(abs(xx - x), abs(yy - y)) != r or not self.walkable(xx, yy):
                        continue
                    if component is None or self.component[yy][xx] == component:
                        return (xx, yy)
        return None

    def line_clear(self, ax, ay, bx, by):
        steps = int(max(abs(bx - ax), abs(by - ay)) * 4) + 1
        for i in range(steps + 1):
            t = i / steps
            if not self.walkable(ax + (bx - ax) * t, ay + (by - ay) * t):
                return False
        return True

    def line_of_sight(self, ax, ay, bx, by):
        steps = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for i in range(1, steps):
            t = i / steps
            if self.sight_block[int(ay + (by - ay) * t)][int(ax + (bx - ax) * t)]:
                return False
        return True

    def find_path(self, start, goal):
        if not self.walkable(*start) or not self.walkable(*goal):
            return None
        if self.component[start[1]][start[0]] != self.component[goal[1]][goal[0]]:
            return None
        key = (start, goal)
        if key in self.cache:
            self.cache.move_to_end(key)
            return list(self.cache[key])
        path = self._astar(start, goal)
        if path is not None:
            self.cache[key] = tuple(path)
            if len(self.cache) > self.cache_size:
                self.cache.popitem(last=False)
        return path

    def _astar(self, start, goal):
        cost = self.cost
        width, height = self.width, self.height
        gx, gy = goal
        best = {start: 0.0}
        parent = {}
        heap = [(0.0, 0.0, start)]
        while heap:
            _, g, node = heapq.heappop(heap)
            if node == goal:
                path = []
                while node != start:
                    path.append(node)
                    node = parent[node]
                path.reverse()
                return path
            if g > best[node]:
                continue
            x, y = node
            for dx, dy, length in NEIGHBOURS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < width and 0 <= ny < height) or not cost[ny][nx]:
                    continue
                if dx and dy and (not cost[y][nx] or not cost[ny][x]):
                    continue
                ng = g + length * cost[ny][nx]
                if ng < best.get((nx, ny), 1e18):
                    best[(nx, ny)] = ng
                    parent[(nx, ny)] = node
                    ax, ay = abs(nx - gx), abs(ny - gy)
                    h = (max(ax, ay) + 0.414 * min(ax, ay)) * 1.15
                    heapq.heappush(heap, (ng + h, ng, (nx, ny)))
        return None


