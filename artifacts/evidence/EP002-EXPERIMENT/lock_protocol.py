"""Writes experiment_protocol.json once, before the runs. Refuses to overwrite."""
import json
from pathlib import Path

from experiments.ep002 import FOLDER, PROTOCOL, REGISTRATION, ROOT, plan, registration
from cinema.bundle import sha256

r = registration()
files = [*sorted((ROOT / "backend/genesis").glob("*.py")), *(ROOT / "backend/experiments" / n for n in ("ep002.py", "measure.py", "detail.py", "water.py", "fate.py", "score.py", "analyse.py")),
         ROOT / "backend/app/services/rules.py", ROOT / "backend/app/services/simulation.py", ROOT / "backend/app/persistence/store.py", ROOT / "spec/config.default.json", REGISTRATION]
protocol = {
    "format": "genesis-experiment-protocol-v1", "experiment": r["experiment"], "locked_before_any_official_run": True,
    "approved": "VS4.2 approved by the user on 2026-12-30: 36 registered runs and 2 runs in the world of EP001, at most 38, 90 minutes, 10 GB, 0 USD",
    "registration": {"file": "registration.json", "sha256": sha256(REGISTRATION), "note": "Seeds, policies, weights, hypothesis and its limits are unchanged. They are repeated here only to be read in one place."},
    "question": "Do fewer residents collapse if they do not simply walk to the nearest spring with water?",
    "scenario": r["scenario"], "population": r["population"], "ticks": r["ticks"], "seeds": r["seeds"], "policies": r["policies"], "verdict": r["verdict"], "limits": r["limits"],
    "official_runs": [{k: j[k] for k in ("policy", "seed", "verdict")} for j in plan(r)],
    "story_world": r["story_world"] | {"resident": "npc-083", "archive": "data/vs1/balanced-p100-s2026.db", "policy_A": "the stored run of EP001 is read, not made again, and is not one of the 38"},
    "exact_difference_between_policies": {
        "changed": "Only the target of an existing option 'MOVE to water'. The option appears under the same conditions, with the same score, as in policy A.",
        "A": "genesis.policy.decide: spring with stock that is the fewest steps away; tie: lowest tile index",
        "B": "experiments.water.reserve: greatest (stock - 1 x steps); ties: fewer steps, then lowest index",
        "C": "experiments.water.crowd: greatest (stock - 1 x steps - 2 x others); same ties. others: residents above zero health whose last action was MOVE or GATHER for water at that spring",
        "unchanged": ["world and start state", "needs and damage", "scores and emergencies", "food, wood and stone goals", "gathering where one stands", "gifts, trade, talk, trust", "order of residents", "regrowth"],
        "seen_by_all": "Every policy may read the stock of every spring, as policy A already does for 'has water'. B and C use the amount, A only whether it is above zero. This is more information used, not more information given.",
    },
    "causes_of_collapse": "By the rule of the engine: hunger at 90 or more takes 3 health an hour, thirst at 90 or more takes 3, together 6. thirst_only, hunger_only and both name which was at 90 or more in the hour in which health reached 0. Earlier hours may have had another cause.",
    "statuses": {
        "technical": r["statuses"]["technical"] | {"story_world": "the two extra runs get their own technical status by the same rule"},
        "hypothesis": {k: v for k, v in r["statuses"]["hypothesis"].items() if k != "not given"} | {"HYPOTHESIS_INCONCLUSIVE": "only when the technical status is not TECHNICAL_PASS. An unclear or unwelcome result of valid runs is NOT_SUPPORTED, as registered"},
    },
    "rules_for_trouble": ["crash, timeout and stop by a limit are recorded with their message", "no run is repeated: a repeat would go beyond 38. The registration allowed repeats; this is stricter. The user decides", "no seed is replaced and no result is left out", "nothing is tuned after a result", "if analysis code must be repaired after the runs, the report says what and why; the stored runs stay"],
    "smoke_runs_before_this_protocol": {
        "what": "Fixture of backend/tests/integration/test_experiment.py: island-scarcity-v1, 30 residents, seed 100, 60 hours, policies A, B, C and C again",
        "times": "found in the session log: four test sessions of four runs each, 2026-12-30 21:52, 21:56, 22:15 and one while this protocol was prepared, which also made one run of A for 72 hours. Further sessions of the same tests give the same runs",
        "kept": "No. The tests write to temporary folders. The runs are deterministic and can be made again",
        "seen": "Only whether tests pass: same result twice, three different end states, verification, measures equal to events. No comparison of policies was printed or used",
        "also": "The policies were asked for single decisions on small hand-made maps. Policy A with 100 residents was known for seeds 42, 7 and 2026, which are not in the verdict",
        "counted_as_official": False,
    },
    "reported": ["every run and every seed", "median, least and most of the twelve seeds", "paired difference to A for each seed", "a mean only beside these"],
    "story_potential": {
        "source": "scale, grades and least points by the user; the exact steps below were set before the runs",
        "scored": "B and C each against A. The story world gives the resident and the pictures, the twelve seeds give the effect on the island. The higher total counts for the episode, both are reported",
        "grades": [["STRONG_PASS", 25], ["PASS", 20], ["WEAK_PASS", 15], ["FAIL", 0]], "at_least_3": ["causal_evidence", "new_analysis"],
        "while_judgement_is_open": "HUMAN_REVIEW_REQUIRED, with the possible range. FAIL at once if the range stays below 15 or causal evidence is below 3",
        "fate_difference": {"by": "computed", "residents_with_another_fate": [1, 5, 15], "steps": "one point each when at least 1, 5, 15 residents reach zero health in one world and never in the other; one more if this is so for Resident 083; one more if 083 is at zero at the end in only one of them"},
        "causal_evidence": {"by": "computed", "steps": "one point each: the runs are alike until an exact hour; every action of that hour follows from the rules on the shared state; a tested cause for the first other decision of 083; stored causes for its collapses; 083 has another fate, which by design is an effect of the rule"},
        "community_effect": {"by": "computed", "median_change": [1, 3, 5], "seeds_one_way": 10, "great_change": 10, "steps": "one point each when the median change of residents affected is at least 1, 3, 5; a fourth if also 10 of 12 seeds go the same way; a fifth if the median is also at least 10. Help and harm count alike"},
        "surprise": {"by": "HUMAN_REVIEW_REQUIRED", "steps": ["nothing unexpected", "expected by most viewers", "a detail is unexpected", "the main result is unexpected to viewers of EP001", "the main result goes against the obvious advice", "it changes how EP001 is understood"]},
        "new_analysis": {"by": "HUMAN_REVIEW_REQUIRED", "steps": ["nothing new", "repeats EP001 with other numbers", "a new number, no new insight", "answers the open question of EP001 with twelve paired seeds", "also shows which part the rule can and can not change", "also gives an insight that holds beyond this island"]},
        "can_be_shown": {"by": "computed; whether it looks good is for a person", "share_of_hours_elsewhere": 0.25, "steps_apart": 10, "springs_within_steps": 20, "residents_at_zero_apart": 5, "steps": "one point each: 083 is elsewhere in a quarter of the hours; once at least 10 steps apart; the first two different springs at most 20 steps from each other; collapses in other hours; at some hour at least 5 residents more or fewer at zero"},
        "material_exists": "the rule of the registration is also reported, and does not decide",
    },
    "locked_files": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p) for p in files},
}
with open(PROTOCOL, "x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(protocol, indent=1) + "\n")
approval = {"registration_sha256": sha256(REGISTRATION), "protocol_sha256": sha256(PROTOCOL), "approved_by": "the user, message 'APPROVAL - VS4.2 Comparative Simulation Experiment', 2026-12-30", "scope": "36 registered runs + 2 runs in the world of EP001; 90 minutes; 10 GB; 0 USD"}
with open(FOLDER / "approval.json", "x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(approval, indent=1) + "\n")
