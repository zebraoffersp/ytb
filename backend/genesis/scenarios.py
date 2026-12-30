"""Resource parameters per scenario and population (ADR 0007). Rules and needs are the same everywhere."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Yield:
    resource: str
    start: int
    cap: int
    daily: int


@dataclass(frozen=True, slots=True)
class Scenario:
    percent: dict[str, int]  # share of land by terrain, in draw order; the rest is plain
    yields: dict[str, Yield]


WOOD, STONE = Yield("wood", 20, 40, 2), Yield("stone", 20, 40, 1)


def _scenario(fertile: int, spring: int, food: Yield, water: Yield) -> Scenario:
    return Scenario(
        {"forest": 20, "quarry": 15, "fertile": fertile, "spring": spring},
        {"forest": WOOD, "quarry": STONE, "fertile": food, "spring": water},
    )


ABUNDANT = _scenario(15, 10, Yield("food", 12, 24, 4), Yield("water", 40, 80, 20))
BALANCED_YIELDS = Yield("food", 6, 12, 1), Yield("water", 10, 20, 1)
SCARCITY_YIELDS = Yield("food", 3, 6, 1), Yield("water", 5, 10, 1)

SCENARIOS = {
    "island-v1": {30: ABUNDANT, 100: ABUNDANT},
    "island-balanced-v1": {30: _scenario(5, 5, *BALANCED_YIELDS), 100: _scenario(17, 17, *BALANCED_YIELDS)},
    "island-scarcity-v1": {30: _scenario(3, 4, *SCARCITY_YIELDS), 100: _scenario(10, 13, *SCARCITY_YIELDS)},
}
