"""Integer-only simulation state. Layout of the canonical form: spec/STATE.md."""
from dataclasses import dataclass, field, replace

from .scenarios import Scenario
from .world import World

RESOURCES = ("food", "water", "wood", "stone")
INVENTORY_CAP = 30
RESERVE = {"food": 3, "water": 3, "wood": 6, "stone": 2}  # below: wants more; above: surplus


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

    @classmethod
    def from_dict(cls, raw: dict) -> "Action":
        return cls(**raw)


WAIT = Action("WAIT")


@dataclass(frozen=True, slots=True)
class Traits:
    ambition: int
    kindness: int
    risk: int
    diligence: int


@dataclass(frozen=True, slots=True)
class Memory:
    seq: int
    tick: int
    kind: str
    other_id: str | None
    salience: int

    def to_dict(self) -> dict:
        return {
            "seq": self.seq,
            "tick": self.tick,
            "kind": self.kind,
            "other_id": self.other_id,
            "salience": self.salience,
        }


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
    memories: list[Memory] = field(default_factory=list)  # ascending seq

    def needs(self) -> dict[str, int]:
        return {"health": self.health, "hunger": self.hunger, "thirst": self.thirst, "energy": self.energy}

    def copy(self) -> "Npc":
        return replace(self, inventory=dict(self.inventory), memories=list(self.memories))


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
    relations: dict[tuple[str, str], int] = field(default_factory=dict)  # (from, to) -> trust, never 0
    shelters: dict[str, int] = field(default_factory=dict)  # owner -> tile

    def copy(self) -> "State":
        return State(
            self.config_hash,
            self.tick,
            self.world,
            list(self.stocks),
            [npc.copy() for npc in self.npcs],
            self.ledger.copy(),
            self.last_seq,
            dict(self.relations),
            dict(self.shelters),
        )

    def find(self, npc_id: str | None) -> Npc | None:
        return next((npc for npc in self.npcs if npc.id == npc_id), None)

    def distance(self, a: int, b: int) -> int:
        size = self.world.size
        return abs(a % size - b % size) + abs(a // size - b // size)

    def trust(self, from_id: str, to_id: str) -> int:
        return self.relations.get((from_id, to_id), 0)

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
                    "memories": [memory.to_dict() for memory in npc.memories],
                }
                for npc in self.npcs
            ],
            "relations": [{"from_id": a, "to_id": b, "trust": t} for (a, b), t in sorted(self.relations.items())],
            "shelters": [{"owner_id": owner, "tile": tile} for owner, tile in sorted(self.shelters.items())],
            "ledger": {
                "initial_world_stock": dict(self.ledger.initial_world_stock),
                "initial_inventory": dict(self.ledger.initial_inventory),
                "regen": dict(self.ledger.regen),
                "consumed": dict(self.ledger.consumed),
                "construction": dict(self.ledger.construction),
            },
            "last_seq": self.last_seq,
        }

    @classmethod
    def from_canonical(cls, raw: dict, scenario: Scenario) -> "State":
        """Restore a state written by to_canonical(). Callers must verify its hash and pass the run's scenario."""
        size = raw["width"]
        return cls(
            config_hash=raw["config_hash"],
            tick=raw["tick"],
            world=World([tile["terrain"] for tile in raw["tiles"]], scenario, size),
            stocks=[tile["stock"] for tile in raw["tiles"]],
            npcs=[
                Npc(
                    id=npc["id"],
                    name=npc["name"],
                    tile=npc["y"] * size + npc["x"],
                    traits=Traits(**npc["traits"]),
                    health=npc["health"],
                    hunger=npc["hunger"],
                    thirst=npc["thirst"],
                    energy=npc["energy"],
                    inventory={r: npc["inventory"][r] for r in RESOURCES},
                    last_action=Action.from_dict(npc["last_action"]) if npc["last_action"] else None,
                    memories=[Memory(**memory) for memory in npc["memories"]],
                )
                for npc in raw["npcs"]
            ],
            ledger=Ledger(**{name: {r: totals[r] for r in RESOURCES} for name, totals in raw["ledger"].items()}),
            last_seq=raw["last_seq"],
            relations={(edge["from_id"], edge["to_id"]): edge["trust"] for edge in raw["relations"]},
            shelters={shelter["owner_id"]: shelter["tile"] for shelter in raw["shelters"]},
        )
