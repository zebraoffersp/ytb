"""Resource supply, demand and access of a scenario on its actual map."""
from genesis.engine import initial_state
from genesis.config import RunConfig
from genesis.world import World

MINIMUM_NEED = {"food": 24 * 4 / 35, "water": 24 * 5 / 45}  # units per NPC and day to keep a need level


def _distances(world: World, sources: list[int]) -> dict[int, int]:
    distance = dict.fromkeys(sources, 0)
    queue = list(sources)
    for tile in queue:
        for neighbor in world.neighbors[tile]:
            if neighbor not in distance:
                distance[neighbor] = distance[tile] + 1
                queue.append(neighbor)
    return distance


def supply(raw_config: dict) -> dict:
    config = RunConfig.from_dict(raw_config)
    state = initial_state(config)
    world, result = state.world, {}
    land = sum(terrain != "water" for terrain in world.terrain)
    for resource, need in MINIMUM_NEED.items():
        tiles = [i for i, r in world.resource_tiles if r == resource]
        distance = _distances(world, tiles)
        steps = sorted(distance.get(npc.tile, -1) for npc in state.npcs)
        daily, demand = sum(world.regen[i] for i in tiles), need * config.population
        result[resource] = {
            "tiles": len(tiles),
            "share_of_land": round(len(tiles) / land, 4),
            "start_per_tile": world.start[tiles[0]],
            "cap_per_tile": world.cap[tiles[0]],
            "regeneration_per_tile_per_day": world.regen[tiles[0]],
            "initial_stock": sum(world.start[i] for i in tiles),
            "max_regeneration_per_day": daily,
            "minimum_need_per_day": round(demand, 1),
            "supply_to_need_ratio": round(daily / demand, 3),
            "initial_stock_in_days_of_need": round(sum(world.start[i] for i in tiles) / demand, 1),
            "npcs_per_tile": round(config.population / len(tiles), 3),
            "steps_from_spawn_to_nearest": {"min": steps[0], "median": steps[len(steps) // 2], "max": steps[-1]},
        }
    return result
