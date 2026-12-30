"""Integer-only simulation state. Layout of the canonical form: spec/STATE.md."""
from dataclasses import dataclass, replace

from .world import World

RESOURCES = ("food", "water", "wood", "stone")
INVENTORY_CAP = 30


@dataclass(frozen=True, slots=True)
class Action:
    type: str
    target_tile: int | None = None
    target_npc: str | None = None
    resource: str | None = None
    give: str | None = None
    take: str | None = None

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "target_tile": self.target_tile,
            "target_npc": self.target_npc,
            "resource": self.resource,
            "give": self.give,
            "take": self.take,
        }


WAIT = Action("WAIT")


@dataclass(frozen=True, slots=True)
class Traits:
    ambition: int
    kindness: int
    risk: int
    diligence: int


@dataclass(slots=True)
class Npc:
    id: str
    name: str
    tile: int
    traits: Traits
    health: int
    hunger: int
    thirst: int
    energy: int
    inventory: dict[str, int]
    last_action: Action | None = None

    def needs(self) -> dict[str, int]:
        return {"health": self.health, "hunger": self.hunger, "thirst": self.thirst, "energy": self.energy}

    def copy(self) -> "Npc":
        return replace(self, inventory=dict(self.inventory))


@dataclass(slots=True)
class Ledger:
    initial_world_stock: dict[str, int]
    initial_inventory: dict[str, int]
    regen: dict[str, int]
    consumed: dict[str, int]
    construction: dict[str, int]

    def copy(self) -> "Ledger":
        return Ledger(
            dict(self.initial_world_stock),
            dict(self.initial_inventory),
            dict(self.regen),
            dict(self.consumed),
            dict(self.construction),
        )


@dataclass(slots=True)
class State:
    config_hash: str
    tick: int
    world: World  # static terrain, shared between ticks
    stocks: list[int]  # by tile index
    npcs: list[Npc]  # sorted by ID
    ledger: Ledger
    last_seq: int

    def copy(self) -> "State":
        return State(
            self.config_hash,
            self.tick,
            self.world,
            list(self.stocks),
            [npc.copy() for npc in self.npcs],
            self.ledger.copy(),
            self.last_seq,
        )

    def world_stock(self) -> dict[str, int]:
        totals = dict.fromkeys(RESOURCES, 0)
        for tile, resource in self.world.resource_tiles:
            totals[resource] += self.stocks[tile]
        return totals

    def inventory_totals(self) -> dict[str, int]:
        return {r: sum(npc.inventory[r] for npc in self.npcs) for r in RESOURCES}

    def to_canonical(self) -> dict:
        world = self.world
        return {
            "schema_version": 1,
            "config_hash": self.config_hash,
            "tick": self.tick,
            "width": world.size,
            "height": world.size,
            "tiles": [
                {"index": i, "terrain": terrain, "resource": world.resource[i], "stock": self.stocks[i], "cap": world.cap[i]}
                for i, terrain in enumerate(world.terrain)
            ],
            "npcs": [
                {
                    "id": npc.id,
                    "name": npc.name,
                    "x": npc.tile % world.size,
                    "y": npc.tile // world.size,
                    **npc.needs(),
                    "traits": {
                        "ambition": npc.traits.ambition,
                        "kindness": npc.traits.kindness,
                        "risk": npc.traits.risk,
                        "diligence": npc.traits.diligence,
                    },
                    "inventory": dict(npc.inventory),
                    "last_action": npc.last_action.to_dict() if npc.last_action else None,
                    "memories": [],  # M2
                }
                for npc in self.npcs
            ],
            "relations": [],  # M2
            "shelters": [],  # M2
            "ledger": {
                "initial_world_stock": dict(self.ledger.initial_world_stock),
                "initial_inventory": dict(self.ledger.initial_inventory),
                "regen": dict(self.ledger.regen),
                "consumed": dict(self.ledger.consumed),
                "construction": dict(self.ledger.construction),
            },
            "last_seq": self.last_seq,
        }
