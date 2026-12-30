import json
from pathlib import Path

import pytest

from genesis.models import RESOURCES, Ledger, Npc, State, Traits
from genesis.world import World

ROOT = Path(__file__).resolve().parents[2]
SIZE = 64


def tile(x: int, y: int) -> int:
    return y * SIZE + x


@pytest.fixture
def raw_config():
    def build(**overrides) -> dict:
        return json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8")) | overrides

    return build


@pytest.fixture
def scripted_state():
    """Hand-made test island: `rows` drawn at the top left, water elsewhere. Not simulation output.

    . plain, f forest, q quarry, a fertile, s spring, anything else water
    """
    names = {".": "plain", "f": "forest", "q": "quarry", "a": "fertile", "s": "spring"}

    def build(rows: list[str], npcs: list[dict], tick: int = 0, stocks: dict[int, int] | None = None) -> State:
        terrain = ["water"] * (SIZE * SIZE)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                terrain[tile(x, y)] = names.get(char, "water")
        world = World(terrain)
        levels = world.initial_stocks()
        for index, stock in (stocks or {}).items():
            levels[index] = stock
        people = []
        for i, spec in enumerate(npcs):
            spec = dict(spec)
            x, y = spec.pop("at")
            defaults = {"health": 100, "hunger": 0, "thirst": 0, "energy": 100, "traits": Traits(50, 50, 50, 50)}
            inventory = dict.fromkeys(RESOURCES, 0) | spec.pop("inventory", {})
            people.append(
                Npc(id=f"npc-{i:03d}", name=f"Resident {i:03d}", tile=tile(x, y), inventory=inventory, **(defaults | spec))
            )
        zero = dict.fromkeys(RESOURCES, 0)
        ledger = Ledger(dict(zero), dict(zero), dict(zero), dict(zero), dict(zero))
        state = State("0" * 64, tick, world, levels, people, ledger, 0)
        ledger.initial_world_stock = state.world_stock()
        ledger.initial_inventory = state.inventory_totals()
        return state

    return build
