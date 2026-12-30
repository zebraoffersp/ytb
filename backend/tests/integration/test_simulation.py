"""T01 hashes, T07 (M1 part), T10 subset, T20, canonical layout and golden hashes."""
import json
import os
import subprocess
import sys
from pathlib import Path
from random import Random

import jsonschema
import pytest

from genesis.canonical import GENESIS_HASH, chain
from genesis.config import ConfigError, RunConfig
from genesis.engine import initial_state, state_hash, step
from genesis.invariants import InvariantError, check_state
from genesis.models import RESOURCES, Action
from genesis.policy import decide

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = json.loads((ROOT / "backend/tests/fixtures/golden_hashes.json").read_text(encoding="utf-8"))


def simulate(raw, ticks, policy=decide):
    state, head = initial_state(RunConfig.from_dict(raw)), GENESIS_HASH
    for _ in range(ticks):
        result = step(state, head, policy)
        yield state, result
        state, head = result.state, result.event_head_hash


@pytest.mark.parametrize("population", [30, 100])
def test_t01_initial_state(raw_config, population):
    first = initial_state(RunConfig.from_dict(raw_config(population=population)))
    again = initial_state(RunConfig.from_dict(raw_config(population=population)))
    other = initial_state(RunConfig.from_dict(raw_config(population=population, seed=43)))
    assert state_hash(first) == state_hash(again) != state_hash(other)
    assert first.world.terrain != other.world.terrain
    assert [npc.id for npc in first.npcs] == [f"npc-{i:03d}" for i in range(population)]
    spawns = [npc.tile for npc in first.npcs]
    assert len(set(spawns)) == population
    assert all(first.world.is_land(t) and first.world.terrain[t] != "spring" for t in spawns)
    for npc in first.npcs:
        assert npc.needs() == {"health": 100, "hunger": 20, "thirst": 20, "energy": 90}
        assert npc.inventory == {"food": 3, "water": 3, "wood": 2, "stone": 0}
        assert all(0 <= getattr(npc.traits, t) <= 100 for t in ("ambition", "kindness", "risk", "diligence"))


def test_both_populations_share_the_first_30_residents(raw_config):
    small = initial_state(RunConfig.from_dict(raw_config(population=30)))
    large = initial_state(RunConfig.from_dict(raw_config()))
    assert small.world.terrain == large.world.terrain
    assert small.npcs == large.npcs[:30]


def test_hybrid_mode_is_refused_before_m3(raw_config):
    with pytest.raises(ConfigError, match="M3"):
        initial_state(RunConfig.from_dict(raw_config(mode="hybrid")))


@pytest.mark.parametrize("case", GOLDEN["cases"], ids=lambda c: f"seed{c['seed']}-pop{c['population']}")
def test_golden_hashes(raw_config, case):
    raw = raw_config(seed=case["seed"], population=case["population"])
    assert state_hash(initial_state(RunConfig.from_dict(raw))) == case["initial_state"]
    *_, (_, last) = simulate(raw, case["ticks"])
    assert (last.state_hash, last.event_head_hash) == (case["final_state"], case["event_head"])


@pytest.mark.parametrize("population", [30, 100])
@pytest.mark.parametrize("seed", range(20))
def test_t20_invariants_hold_for_many_seeds(raw_config, seed, population):
    # step() itself raises InvariantError when any invariant fails.
    results = [r for _, r in simulate(raw_config(seed=seed, population=population), 96)]
    assert results[-1].state.tick == 96


@pytest.mark.parametrize("seed", range(10))
def test_t20_random_and_illegal_intents_never_break_invariants(raw_config, seed):
    rng = Random(seed)

    def chaotic(state, npc):
        target = rng.choice([npc.tile, rng.randrange(-5, 4200), None])
        return Action(rng.choice(["WAIT", "REST", "EAT", "DRINK", "MOVE", "GATHER"]), target, resource=rng.choice([None, *RESOURCES]))

    kinds = {e.core["kind"] for _, r in simulate(raw_config(seed=seed, population=30), 96, chaotic) for e in r.events}
    assert {"action_completed", "action_rejected"} <= kinds


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda s: s.npcs[0].inventory.update(food=4),
        lambda s: s.npcs[0].inventory.update(food=-1),
        lambda s: s.stocks.__setitem__(s.world.resource_tiles[0][0], 1),
        lambda s: s.ledger.consumed.update(water=1),
        lambda s: setattr(s.npcs[0], "tile", 0),
        lambda s: setattr(s.npcs[0], "health", 101),
        lambda s: setattr(s.npcs[0], "energy", 1.5),
        lambda s: setattr(s.npcs[1], "id", "npc-000"),
    ],
)
def test_invariant_checks_detect_corruption(raw_config, corrupt):
    state = initial_state(RunConfig.from_dict(raw_config()))
    corrupt(state)
    with pytest.raises(InvariantError):
        check_state(state)


def replay_events(canonical, events):
    """Independent reducer: rebuild a canonical state from event payloads only, without engine rules."""
    state = json.loads(json.dumps(canonical))
    people = {npc["id"]: npc for npc in state["npcs"]}
    for event in events:
        core, payload = event.core, event.core["payload"]
        state["tick"], state["last_seq"] = core["tick"], core["seq"]
        if core["kind"] == "resource_regenerated":
            assert state["tiles"][payload["tile"]]["stock"] == payload["before"]
            state["tiles"][payload["tile"]]["stock"] = payload["after"]
            state["ledger"]["regen"][payload["resource"]] += payload["delta"]
        elif core["kind"] == "metabolism_changed":
            for change in payload["changes"]:
                assert {k: people[change["npc_id"]][k] for k in change["before"]} == change["before"]
                people[change["npc_id"]].update(change["after"])
        elif core["kind"] == "action_rejected":
            people[core["actor_id"]]["last_action"] = Action("WAIT").to_dict()
        elif core["kind"] == "action_completed":
            npc = people[core["actor_id"]]
            assert [npc["x"], npc["y"]] == payload["position_before"]
            assert abs(npc["x"] - payload["position_after"][0]) + abs(npc["y"] - payload["position_after"][1]) <= 1
            npc.update(payload["needs_after"], last_action=payload["action"])
            npc["x"], npc["y"] = payload["position_after"]
            assert sum(d["delta"] for d in payload["resource_deltas"]) == 0
            for d in payload["resource_deltas"]:
                if d["location"] == "tile":
                    state["tiles"][int(d["id"])]["stock"] += d["delta"]
                elif d["location"] == "npc":
                    people[d["id"]]["inventory"][d["resource"]] += d["delta"]
                else:
                    state["ledger"][d["location"]][d["resource"]] += d["delta"]
    return state


@pytest.mark.parametrize("population", [30, 100])
def test_t07_events_alone_explain_every_state_and_resource(raw_config, population):
    head = GENESIS_HASH
    rebuilt = None
    for previous, result in simulate(raw_config(population=population), 60):
        rebuilt = replay_events(rebuilt or previous.to_canonical(), result.events)
        assert rebuilt == result.state.to_canonical()
        ledger = rebuilt["ledger"]
        for r in RESOURCES:
            stock = sum(t["stock"] for t in rebuilt["tiles"] if t["resource"] == r)
            held = sum(npc["inventory"][r] for npc in rebuilt["npcs"])
            assert (
                ledger["initial_world_stock"][r] + ledger["initial_inventory"][r] + ledger["regen"][r]
                == stock + held + ledger["consumed"][r] + ledger["construction"][r]
            )
        for event in result.events:
            assert event.prev_hash == head
            head = chain(head, event.core)
            assert event.event_hash == head
        assert result.events[-1].core["payload"] == {"state_hash": result.state_hash}


def test_state_and_events_match_their_json_schemas(raw_config):
    load = lambda name: jsonschema.Draft202012Validator(json.loads((ROOT / "spec" / name).read_text(encoding="utf-8")))  # noqa: E731
    state_schema, event_schema = load("state.schema.json"), load("event.schema.json")
    run_id = "00000000-0000-4000-8000-000000000000"  # M2 assigns real run IDs
    for previous, result in simulate(raw_config(population=30), 26):
        if previous.tick == 0:
            state_schema.validate(previous.to_canonical())
        for event in result.events:
            event_schema.validate(event.core | {"run_id": run_id, "prev_hash": event.prev_hash, "event_hash": event.event_hash})
    state_schema.validate(result.state.to_canonical())


def cli(*args, hash_seed="0"):
    return subprocess.run(
        [sys.executable, "-m", "genesis.cli", "run", "--config", str(ROOT / "spec/config.default.json"), *map(str, args)],
        capture_output=True,
        text=True,
        timeout=60,
        env=os.environ | {"PYTHONHASHSEED": hash_seed},
    )


def test_t10_subset_separate_processes_agree(tmp_path):
    outputs = [tmp_path / "a", tmp_path / "b"]
    for out, hash_seed in zip(outputs, ("1", "2")):
        result = cli("--ticks", 48, "--out", out, hash_seed=hash_seed)
        assert result.returncode == 0, result.stderr
    for name in ("config.json", "initial_state.json", "ticks.ndjson", "final_state.json"):
        assert (outputs[0] / name).read_bytes() == (outputs[1] / name).read_bytes()


def test_cli_refuses_bad_input_and_existing_output(tmp_path):
    for args in (["--ticks", 721], ["--ticks", 0], ["--ticks", 1, "--population", 50], ["--ticks", 1, "--out", tmp_path]):
        result = cli(*args)
        assert result.returncode == 1
        assert "RUN FAIL" in result.stderr
    assert list(tmp_path.iterdir()) == []
