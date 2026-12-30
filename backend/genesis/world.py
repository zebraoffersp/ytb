"""Static terrain, seeded map generation and breadth-first pathfinding."""
from random import Random

from .config import MAP_SIZE

RNG_ALGORITHM_ID = "python312-mt19937-v1"
CENTER = 32 * MAP_SIZE + 32

# terrain -> (resource, initial stock, cap, daily regeneration)
TERRAIN = {
    "forest": ("wood", 20, 40, 2),
    "quarry": ("stone", 20, 40, 1),
    "fertile": ("food", 12, 24, 4),
    "spring": ("water", 40, 80, 20),
}


class World:
    """Immutable terrain. Stocks live in State because they change."""

    def __init__(self, terrain: list[str], size: int = MAP_SIZE):
        self.size = size
        self.terrain = tuple(terrain)
        self.resource = tuple(TERRAIN[t][0] if t in TERRAIN else None for t in terrain)
        self.cap = tuple(TERRAIN[t][2] if t in TERRAIN else 0 for t in terrain)
        self.regen = tuple(TERRAIN[t][3] if t in TERRAIN else 0 for t in terrain)
        self.resource_tiles = tuple((i, r) for i, r in enumerate(self.resource) if r is not None)
        self.neighbors = tuple(self._land_neighbors(i) for i in range(len(terrain)))

    def _land_neighbors(self, tile: int) -> tuple[int, ...]:
        x, y = tile % self.size, tile // self.size
        around = ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y))  # N, E, S, W
        return tuple(
            ny * self.size + nx
            for nx, ny in around
            if 0 <= nx < self.size and 0 <= ny < self.size and self.terrain[ny * self.size + nx] != "water"
        )

    def is_land(self, tile: int) -> bool:
        return 0 <= tile < len(self.terrain) and self.terrain[tile] != "water"

    def initial_stocks(self) -> list[int]:
        return [TERRAIN[t][1] if t in TERRAIN else 0 for t in self.terrain]

    def nearest_stocked(self, start: int, wanted: set[str], stocks: list[int]) -> dict[str, int]:
        """Nearest reachable tile with stock per wanted resource; ties go to the lowest tile index."""
        found: dict[str, int] = {}
        remaining = set(wanted)
        seen = bytearray(len(self.terrain))
        seen[start] = 1
        layer = [start]
        while layer and remaining:
            here: dict[str, int] = {}
            following = []
            for tile in layer:
                resource = self.resource[tile]
                if resource in remaining and stocks[tile] > 0 and tile < here.get(resource, len(seen)):
                    here[resource] = tile
                for neighbor in self.neighbors[tile]:
                    if not seen[neighbor]:
                        seen[neighbor] = 1
                        following.append(neighbor)
            found.update(here)
            remaining -= here.keys()
            layer = following
        return found

    def first_step(self, start: int, goal: int) -> int | None:
        """First tile of a shortest path, expanding N, E, S, W; None if unreachable or already there."""
        if start == goal:
            return None
        via = {start: start}
        queue = [start]
        for tile in queue:  # grows while iterating: a FIFO queue
            for neighbor in self.neighbors[tile]:
                if neighbor not in via:
                    via[neighbor] = neighbor if tile == start else via[tile]
                    if neighbor == goal:
                        return via[neighbor]
                    queue.append(neighbor)
        return None


def _draw_terrain(roll: int) -> str:
    if roll < 20:
        return "forest"
    if roll < 35:
        return "quarry"
    if roll < 50:
        return "fertile"
    if roll < 60:
        return "spring"
    return "plain"


def ensure_required(terrain: list[str], size: int = MAP_SIZE) -> None:
    """Reserve the central spring and guarantee one forest, quarry and fertile tile."""
    terrain[CENTER] = "spring"
    cx, cy = CENTER % size, CENTER // size
    central = sorted(
        (i for i, t in enumerate(terrain) if t != "water" and i != CENTER),
        key=lambda i: (abs(i % size - cx) + abs(i // size - cy), i),
    )
    for required in ("forest", "quarry", "fertile"):
        if required not in terrain:
            # Never replace the only tile of another required type.
            tile = next(i for i in central if terrain[i] in ("plain", "spring") or terrain.count(terrain[i]) > 1)
            terrain[tile] = required


def generate_world(rng: Random) -> World:
    terrain = []
    for y in range(MAP_SIZE):
        for x in range(MAP_SIZE):
            land = (2 * x - 63) ** 2 + (2 * y - 63) ** 2 <= 56**2
            terrain.append(_draw_terrain(rng.randrange(100)) if land else "water")
    ensure_required(terrain)
    return World(terrain)
