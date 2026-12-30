"""STORY_POTENTIAL, 30 points, by the rubric locked in experiment_protocol.json. Points for judgement are never given here."""
from statistics import median

HUMAN = "HUMAN_REVIEW_REQUIRED"


def _steps(value: float, limits: list[float]) -> int:
    """One point for every limit that is reached."""
    return sum(value >= x for x in limits)


def fate(rubric: dict, a: dict, b: dict, base: dict, other: dict) -> dict:
    """a, b: traces of the resident; base, other: measures of the two runs."""
    changed = sorted(set(base["affected"]) ^ set(other["affected"]))
    ever, end = (a["summary"][k] != b["summary"][k] for k in ("ever_at_zero", "at_zero_at_the_end"))
    return {"points": _steps(len(changed), rubric["residents_with_another_fate"]) + ever + end, "residents_with_another_fate": len(changed), "saved": sorted(set(base["affected"]) - set(other["affected"])), "newly_affected": sorted(set(other["affected"]) - set(base["affected"])), "resident_ever_at_zero_differs": ever, "resident_at_zero_at_the_end_differs": end}


def causes(part: dict, first: dict | None, a: dict, b: dict) -> dict:
    checks = {
        "states_alike_until_an_exact_hour": bool(part["first_tick"]),
        "every_action_of_that_hour_recomputed": bool(part.get("every_stored_action_recomputed_from_the_shared_state")),
        "first_other_decision_of_the_resident_has_a_tested_cause": bool(first and first["each_alone_is_enough"]),
        "collapses_of_the_resident_have_stored_causes": bool(a["collapses"] or b["collapses"]),
        "resident_has_another_fate_by_design_caused_by_the_rule": any(a["summary"][k] != b["summary"][k] for k in ("ever_at_zero", "at_zero_at_the_end")),
    }
    return {"points": sum(checks.values()), "checks": checks}


def community(rubric: dict, less: list[int]) -> dict:
    """`less`: reduction of residents affected, by seed. Harm counts as much as help."""
    middle, one_way = abs(median(less)), max(sum(x > 0 for x in less), sum(x < 0 for x in less))
    points = _steps(middle, rubric["median_change"])
    if points == len(rubric["median_change"]) and one_way >= rubric["seeds_one_way"]:
        points += 1 + (middle >= rubric["great_change"])
    return {"points": points, "median_change": median(less), "seeds_one_way": one_way}


def visible(rubric: dict, a: dict, b: dict, down: tuple[list[int], list[int]], size: int) -> dict:
    pairs = list(zip(a["hours"], b["hours"], strict=True))
    apart = [abs(x["at"][0] - y["at"][0]) + abs(x["at"][1] - y["at"][1]) for x, y in pairs]
    goals = next(([x["goal"], y["goal"]] for x, y in pairs if None not in (x["goal"], y["goal"]) and x["goal"] != y["goal"] and x["resource"] == y["resource"] == "water"), None)
    near = goals and abs(goals[0] % size - goals[1] % size) + abs(goals[0] // size - goals[1] // size)
    checks = {
        "elsewhere_in_many_hours": sum(d > 0 for d in apart) / len(apart) >= rubric["share_of_hours_elsewhere"],
        "far_apart_once": max(apart) >= rubric["steps_apart"],
        "two_springs_in_one_picture": bool(goals) and near <= rubric["springs_within_steps"],
        "collapse_in_other_hours": [c["tick"] for c in a["collapses"]] != [c["tick"] for c in b["collapses"]],
        "island_curve_differs": max(abs(x - y) for x, y in zip(*down, strict=True)) >= rubric["residents_at_zero_apart"],
    }
    return {"points": sum(checks.values()), "checks": checks, "share_of_hours_elsewhere": round(sum(d > 0 for d in apart) / len(apart), 3), "greatest_distance": max(apart), "first_two_springs": goals, "springs_apart": near}


def total(rubric: dict, points: dict[str, int | None]) -> dict:
    """None: a person has not judged yet. Then only what is already certain is said."""
    open_, known = [k for k, v in points.items() if v is None], sum(v for v in points.values() if v is not None)
    low, high = known, known + 5 * len(open_)

    def grade(n: int) -> str:
        return next(name for name, least in rubric["grades"] if n >= least)

    short = [k for k in rubric["at_least_3"] if points[k] is not None and points[k] < 3]
    if short:
        status = "FAIL"
    elif open_:
        status = "FAIL" if grade(high) == "FAIL" else HUMAN
    else:
        status = grade(low)
    return {"status": status, "points_without_judgement": known, "possible_total": [low, high], "waiting_for_a_person": open_, "below_the_required_3": short}
