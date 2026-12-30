"""T01 hashes, T07 conservation, T10 subset, T20, canonical layout and golden hashes."""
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
from genesis.models import RESOURCES, Action, Memory, State
from genesis.policy import candidates, decide
from genesis.reducer import Projection
from genesis.scenarios import ABUNDANT, SCENARIOS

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


def chaotic_policy(seed):
    rng = Random(seed)
    kinds = ["WAIT", "REST", "EAT", "DRINK", "MOVE", "GATHER", "BUILD_SHELTER", "TRADE", "GIFT", "TALK"]

    def choose(state, npc):
        if rng.random() < 0.5:  # legal when chosen, possibly outdated when resolved
            return rng.choice(candidates(state, npc))[1]
        target = rng.choice([npc.tile, rng.randrange(-5, 4200), None])
        near = [other.id for other in state.npcs if state.distance(other.tile, npc.tile) <= 1]
        partner = rng.choice([*near, None, "npc-999"])
        resource, give, take = (rng.choice([None, *RESOURCES]) for _ in range(3))
        return Action(rng.choice(kinds), target, partner, resource, give, take)

    return choose


@pytest.mark.parametrize("seed", range(10))
def test_t20_random_and_illegal_intents_never_break_invariants(raw_config, seed):
    results = [r for _, r in simulate(raw_config(seed=seed, population=30), 96, chaotic_policy(seed))]
    kinds = {e.core["kind"] for r in results for e in r.events}
    assert {"action_completed", "action_rejected", "memory_changed"} <= kinds


def test_t20_random_intents_in_a_crowd_reach_every_social_action(scripted_state):
    seen = set()
    for seed in range(20):
        rng = Random(seed)
        people = [
            {
                "at": (rng.randrange(3), rng.randrange(2)),
                "hunger": rng.randrange(60, 90),
                "inventory": {r: rng.randrange(8) for r in RESOURCES},
            }
            for _ in range(12)
        ]
        state, head = scripted_state(["fqa", "s.."], people), GENESIS_HASH
        projection = Projection(state.to_canonical())
        for _ in range(30):
            result = step(state, head, chaotic_policy(seed))
            state, head = result.state, result.event_head_hash
            for event in result.events:
                projection.apply(event.core)
                seen.add(event.core["kind"])
            assert projection.state == state.to_canonical()
    assert {"trade_completed", "gift_completed", "shelter_built", "relation_changed", "memory_changed"} <= seen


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
        lambda s: s.relations.update({("npc-000", "npc-001"): 101}),
        lambda s: s.relations.update({("npc-000", "npc-001"): 0}),
        lambda s: s.relations.update({("npc-000", "npc-000"): 1}),
        lambda s: s.shelters.update({"npc-000": s.npcs[0].tile}),
        lambda s: s.npcs[0].memories.append(Memory(5, 1, "talk", None, 1)),
    ],
)
def test_invariant_checks_detect_corruption(raw_config, corrupt):
    state = initial_state(RunConfig.from_dict(raw_config()))
    corrupt(state)
    with pytest.raises(InvariantError):
        check_state(state)


@pytest.mark.parametrize("population", [30, 100])
def test_t07_events_alone_explain_every_state_and_resource(raw_config, population):
    head = GENESIS_HASH
    projection = None
    for previous, result in simulate(raw_config(population=population), 60):
        projection = projection or Projection(previous.to_canonical())
        for event in result.events:
            projection.apply(event.core)
        rebuilt = projection.state
        assert rebuilt == result.state.to_canonical()
        assert State.from_canonical(rebuilt, ABUNDANT).to_canonical() == rebuilt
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


NEW_SCENARIOS = [name for name in SCENARIOS if name != "island-v1"]


def test_scenarios_differ_only_in_food_and_water():
    for by_population in SCENARIOS.values():
        for scenario in by_population.values():
            assert sum(scenario.percent.values()) < 100
            assert {t: scenario.percent[t] for t in ("forest", "quarry")} == {"forest": 20, "quarry": 15}
            assert scenario.yields["forest"] == ABUNDANT.yields["forest"]
            assert scenario.yields["quarry"] == ABUNDANT.yields["quarry"]


@pytest.mark.parametrize("population", [30, 100])
@pytest.mark.parametrize("scenario", NEW_SCENARIOS)
def test_new_scenarios_keep_t01_t02_and_t10(raw_config, scenario, population):
    raw = raw_config(scenario_version=scenario, population=population, seed=100)
    config = RunConfig.from_dict(raw)
    state = initial_state(config)
    fertile = [i for i, t in enumerate(state.world.terrain) if t == "fertile"]
    food = config.scenario.yields["fertile"]
    assert {state.stocks[i] for i in fertile} == {food.start}
    first = [(r.state_hash, r.event_head_hash) for _, r in simulate(raw, 26)]
    assert first == [(r.state_hash, r.event_head_hash) for _, r in simulate(raw, 26)]
    regenerated = {
        e.core["payload"]["delta"]
        for _, r in simulate(raw, 25)
        for e in r.events
        if e.core["kind"] == "resource_regenerated" and e.core["payload"]["resource"] == "food"
    }
    assert regenerated == {food.daily}


@pytest.mark.parametrize("population", [30, 100])
@pytest.mark.parametrize("scenario", NEW_SCENARIOS)
@pytest.mark.parametrize("seed", [100, 101, 102])
def test_new_scenarios_keep_t20(raw_config, seed, scenario, population):
    raw = raw_config(scenario_version=scenario, seed=seed, population=population)
    *_, (_, last) = simulate(raw, 96)
    assert last.state.tick == 96
