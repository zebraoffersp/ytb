"""Preparation of EP002 (ADR 0013): the policies on hand-made maps, the registration and the three kinds of status. No registered seed is run here."""
import json
from pathlib import Path

import pytest
from conftest import tile

from app.persistence.store import RunStore
from app.services.rules import BASE, RULES, decide_of
from app.services.simulation import IntegrityError, Session, verify
from experiments import ep002, water
from experiments.measure import measure
from genesis import policy
from genesis.models import Action

ROOT = Path(__file__).resolve().parents[3]
THIRSTY = {"thirst": 70, "energy": 90, "inventory": {"food": 3, "wood": 6, "stone": 2}}
RESERVE, CROWD = f"{BASE}+water-reserve-v1", f"{BASE}+water-crowd-v1"


def goals(state, i=0):
    return [f(state, state.npcs[i]).target_tile for f in (policy.decide, water.reserve, water.crowd)]


def island(scripted_state, rows, stocks, people):
    state = scripted_state(rows, people)
    for place, stock in stocks.items():
        state.stocks[tile(*place)] = stock
    return state


def heading(state, i, place):
    state.npcs[i].last_action = Action("MOVE", target_tile=tile(*place), resource="water")


def test_each_policy_picks_its_own_spring(scripted_state):
    rows = ["s...a....s"]
    state = island(scripted_state, rows, {(0, 0): 2, (9, 0): 14}, [{"at": (4, 0)} | THIRSTY, {"at": (6, 0)}, {"at": (7, 0)}, {"at": (8, 0)}])
    assert goals(state) == [tile(0, 0), tile(9, 0), tile(9, 0)]  # 2-4 against 14-5
    state.stocks[tile(9, 0)] = 6  # 1 against -2, until two others head there: 1-4 = -3
    assert goals(state)[2] == tile(9, 0)
    heading(state, 1, (9, 0)), heading(state, 2, (9, 0))
    assert goals(state) == [tile(0, 0), tile(9, 0), tile(0, 0)]
    state.npcs[2].health = 0  # a resident that is down does not get there
    assert goals(state)[2] == tile(9, 0)
    heading(state, 0, (9, 0))  # its own goal is not a competitor
    assert goals(state)[2] == tile(9, 0)


def test_ties_empty_and_unreachable_springs(scripted_state):
    state = island(scripted_state, ["s..a..s"], {(0, 0): 5, (6, 0): 5}, [{"at": (3, 0)} | THIRSTY])
    assert goals(state) == [tile(0, 0)] * 3  # same worth, same steps: lowest index
    state = island(scripted_state, ["s.a..s"], {(0, 0): 5, (5, 0): 6}, [{"at": (2, 0)} | THIRSTY])
    assert goals(state)[1:] == [tile(0, 0)] * 2  # same worth: fewer steps
    state = island(scripted_state, ["sa.s~s"], {(0, 0): 0, (3, 0): 1, (5, 0): 20}, [{"at": (1, 0)} | THIRSTY])
    assert goals(state) == [tile(3, 0)] * 3


def test_standing_on_water_and_everything_else_stays_as_it_was(scripted_state):
    state = island(scripted_state, ["s....s"], {(0, 0): 1, (5, 0): 20}, [{"at": (0, 0)} | THIRSTY])
    assert {f(state, state.npcs[0]) for f in RULES.values()} == {Action("GATHER", target_tile=tile(0, 0), resource="water")}
    for needs in ({"hunger": 80, "inventory": {"food": 1}}, {"energy": 5}, {"health": 0}, {"inventory": {"water": 3, "food": 3, "wood": 6, "stone": 2}}, {"hunger": 90, "inventory": {"water": 3}}):
        state = scripted_state(["s.f.s"], [{"at": (1, 0)} | needs])
        assert len({f(state, state.npcs[0]) for f in RULES.values()}) == 1, needs


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """A technical test: 30 residents, 60 hours, seed 100 as in the other tests. Not a seed of the experiment."""
    raw = json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8")) | {"population": 30, "seed": 100, "scenario_version": "island-scarcity-v1"}
    path = tmp_path_factory.mktemp("rules") / "runs.db"
    made = {}
    with RunStore(path, writable=True) as store:
        for rules in (*RULES, CROWD):
            session = Session.create(store, raw, rules)
            session.advance(30)
            session = Session.resume(store, session.run_id)  # goes on with the rules it began with
            session.advance(30)
            made.setdefault(rules, []).append((session.run_id, session.state_hash))
    return path, made


def test_a_run_records_its_rules_and_is_verified_with_them(runs):
    path, made = runs
    assert made[CROWD][0][1] == made[CROWD][1][1]  # the same twice
    assert len({v[0][1] for v in made.values()}) == 3
    with RunStore(path) as store:
        for rules, stored in made.items():
            for run_id, state in stored:
                assert store.run(run_id)["engine_version"] == rules and verify(store, run_id)["final_state"] == state
        starts = {next(store.ticks(v[0][0]))["state_hash"] for v in made.values()}
        assert len(starts) == 1


def test_wrong_or_unknown_rules_are_refused(runs, tmp_path):
    path, made = runs
    with pytest.raises(ValueError):
        decide_of("0.3.0-vs1+anything")
    with RunStore(path) as store:
        store.backup(tmp_path / "copy.db")
    with RunStore(tmp_path / "copy.db", writable=True) as store:
        before = len(store.runs())
        with pytest.raises(ValueError):
            Session.create(store, json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8")), "other")
        assert len(store.runs()) == before
        store.db.execute("UPDATE runs SET engine_version=? WHERE id=?", (BASE, made[RESERVE][0][0]))
        with pytest.raises(IntegrityError):
            verify(store, made[RESERVE][0][0])


def test_measures_agree_with_the_stored_events(runs):
    path, made = runs
    run_id = made[BASE][0][0]
    m = measure(path, run_id)
    with RunStore(path) as store:
        rows = [(r["tick"], r["kind"], json.loads(r["payload_json"])) for r in store.events(run_id)]
    done = [p for _, k, p in rows if k == "action_completed"]
    hours = [c for _, k, p in rows if k == "metabolism_changed" for c in p["changes"]]
    assert m["walking"]["steps"] == sum(p["action"]["type"] == "MOVE" for p in done) == m["walking"]["steps_for_water"] + m["walking"]["steps_for_food"] + sum(p["action"]["type"] == "MOVE" and p["action"]["resource"] in ("wood", "stone") for p in done)
    assert m["water_gathered"]["gathers"] == sum(p["action"]["type"] == "GATHER" and p["action"]["resource"] == "water" for p in done) > 0
    assert m["collapses"] == sum(c["before"]["health"] > 0 == c["after"]["health"] for c in hours) == sum(m["collapses_by_cause"].values())
    assert m["competition"]["gathers_refused_for_conflict"] == sum(k == "action_rejected" and p["reason"] == "CONFLICT" and p["action"]["type"] == "GATHER" for _, k, p in rows)
    assert m["access"]["water"]["steps_to_nearest_mean"] >= 0


def test_the_registration_is_the_one_of_the_adr():
    r = ep002.registration()
    assert (r["scenario"], r["population"], r["ticks"], r["seeds"]) == ("island-balanced-v1", 100, 720, list(range(201, 213)))
    assert [p["rules"] for p in r["policies"].values()] == [BASE, RESERVE, CROWD] == list(RULES)
    v = r["verdict"]
    assert (v["seeds_better_at_least"], v["median_reduction_at_least"], v["seeds_worse_at_least"]) == (10, 5, 10) and (water.STEP_COST, water.CROWD_COST) == (1, 2)
    jobs = ep002.plan(r)
    assert len(jobs) == 38 and sum(j["verdict"] for j in jobs) == 36 and {j["seed"] for j in jobs if not j["verdict"]} == {2026}


def test_the_experiment_does_not_start_without_approval(tmp_path):
    with pytest.raises(ep002.NotApproved):
        ep002.check_approval(approval=tmp_path / "approval.json")
    (tmp_path / "approval.json").write_text('{"registration_sha256": "0"}', encoding="utf-8")
    with pytest.raises(ep002.NotApproved):
        ep002.check_approval(approval=tmp_path / "approval.json")


def invented(change, share=0.17):
    """INVENTED numbers, only to test the verdict."""
    seeds = ep002.registration()["seeds"]
    return {s: {"residents_affected": 50 - change[i], "time_at_zero": {"share": share}} for i, s in enumerate(seeds)}


@pytest.mark.parametrize(("change", "share", "status", "finding"), [
    ([6] * 10 + [0, -1], 0.17, "HYPOTHESIS_SUPPORTED", "fewer residents affected"),
    ([6] * 9 + [0] * 3, 0.17, "HYPOTHESIS_NOT_SUPPORTED", "no improvement shown"),  # nine seeds are not enough, ties do not count
    ([4] * 12, 0.17, "HYPOTHESIS_NOT_SUPPORTED", "no improvement shown"),
    ([6] * 12, 0.18, "HYPOTHESIS_NOT_SUPPORTED", "no improvement shown"),
    ([-3] * 10 + [9, 9], 0.17, "HYPOTHESIS_NOT_SUPPORTED", "more residents affected"),
])  # fmt: skip
def test_the_verdict_follows_the_registered_rule(change, share, status, finding):
    result = ep002.hypothesis(ep002.registration(), invented([0] * 12), invented(change, share))
    assert (result["status"], result["finding"]) == (status, finding)


def test_a_missing_seed_gives_no_verdict_and_the_statuses_stay_apart():
    r = ep002.registration()
    short = invented([9] * 12)
    short.pop(212)
    with pytest.raises(ValueError):
        ep002.hypothesis(r, invented([0] * 12), short)
    jobs = ep002.plan(r)
    rows = [{"seed": j["seed"], "rules": j["rules"], "verified": True} for j in jobs]
    starts = {j["seed"]: {"same"} for j in jobs}
    assert ep002.technical(jobs, rows, starts)["status"] == "TECHNICAL_PASS"
    assert ep002.technical(jobs, rows[1:], starts)["status"] == ep002.technical(jobs, rows, starts, "limit")["status"] == "TECHNICAL_BLOCKED"
    assert ep002.technical(jobs, [rows[0] | {"verified": False}, *rows[1:]], starts)["status"] == "TECHNICAL_FAIL"
    assert ep002.technical(jobs, rows, starts | {201: {"a", "b"}})["status"] == "TECHNICAL_FAIL"
    base, other = {"affected": ["npc-001"]}, {"rules": RESERVE, "affected": ["npc-002"]}
    assert ep002.story_potential("TECHNICAL_PASS", base, [other])["status"] == "STORY_POTENTIAL_PASS"
    assert ep002.story_potential("TECHNICAL_PASS", base, [other | base])["status"] == ep002.story_potential("TECHNICAL_BLOCKED", base, [other])["status"] == "STORY_POTENTIAL_FAIL"
