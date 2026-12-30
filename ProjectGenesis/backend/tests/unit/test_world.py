"""T01 (map part) and T04 (pathfinding)."""
from collections import Counter
from random import Random

import pytest
from conftest import tile

from genesis.policy import candidates
from genesis.world import CENTER, ensure_required, generate_world


@pytest.mark.parametrize("seed", [0, 7, 42, 2026, 2**32 - 1])
def test_t01_map_shape_and_required_terrain(seed):
    world = generate_world(Random(seed))
    assert len(world.terrain) == 4096
    for index, terrain in enumerate(world.terrain):
        x, y = index % 64, index // 64
        assert (terrain != "water") == ((2 * x - 63) ** 2 + (2 * y - 63) ** 2 <= 56**2)
    assert world.terrain[CENTER] == "spring"
    assert {"forest", "quarry", "fertile", "spring", "plain"} <= set(world.terrain)


def test_t01_terrain_shares_are_close_to_the_specified_odds():
    totals = Counter()
    for seed in range(20):
        totals.update(t for t in generate_world(Random(seed)).terrain if t != "water")
    land = sum(totals.values())
    for terrain, percent in {"forest": 20, "quarry": 15, "fertile": 15, "spring": 10, "plain": 40}.items():
        assert abs(100 * totals[terrain] / land - percent) < 1


def test_missing_terrain_types_are_added_near_the_center():
    terrain = ["plain"] * 4096
    ensure_required(terrain)
    assert Counter(terrain) == {"plain": 4092, "spring": 1, "forest": 1, "quarry": 1, "fertile": 1}
    assert terrain[CENTER] == "spring"
    # Manhattan distance 1 from the center, lowest index first.
    assert [terrain[i] for i in (CENTER - 64, CENTER - 1, CENTER + 1)] == ["forest", "quarry", "fertile"]


def test_t04_path_goes_around_water(scripted_state):
    state = scripted_state(["...", ".~.", ".~f"], [{"at": (0, 2)}])
    position, goal, visited = tile(0, 2), tile(2, 2), []
    while position != goal:
        position = state.world.first_step(position, goal)
        visited.append((position % 64, position // 64))
    assert visited == [(0, 1), (0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]


def test_t04_equal_paths_prefer_north_then_east(scripted_state):
    world = scripted_state(["...", "...", "..."], [{"at": (0, 0)}]).world
    assert world.first_step(tile(0, 2), tile(2, 0)) == tile(0, 1)
    assert world.first_step(tile(0, 0), tile(2, 2)) == tile(1, 0)


def test_t04_nearest_goal_uses_distance_then_tile_index(scripted_state):
    state = scripted_state(["..f..", ".....", "f...f", ".....", "..f.."], [{"at": (2, 2)}])
    assert state.world.nearest_stocked(tile(2, 2), {"wood"}, state.stocks) == {"wood": tile(2, 0)}
    state.stocks[tile(2, 0)] = 0
    assert state.world.nearest_stocked(tile(2, 2), {"wood"}, state.stocks) == {"wood": tile(0, 2)}


def test_t04_unreachable_goal_means_no_move(scripted_state):
    state = scripted_state([".~fqas"], [{"at": (0, 0)}])
    assert state.world.first_step(tile(0, 0), tile(2, 0)) is None
    assert state.world.nearest_stocked(tile(0, 0), {"wood", "stone", "food", "water"}, state.stocks) == {}
    # No movement is offered. At full energy REST and WAIT both score 0 and REST sorts first.
    assert [action.type for _, action in candidates(state, state.npcs[0])] == ["REST", "WAIT"]


def test_t04_edges_do_not_wrap_around(scripted_state):
    state = scripted_state([".", "." * 64], [{"at": (0, 0)}])
    assert tile(63, 1) not in state.world.neighbors[tile(0, 1)]
    assert state.world.neighbors[tile(63, 1)] == (tile(62, 1),)
