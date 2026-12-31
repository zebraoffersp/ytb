"""Brief of an episode with several stored runs, compared with its storyboard (ADR 0015, addition of VS4.5).

A canonical timeline and experimental branches are kept apart, everything said of a resident belongs to a named world,
and an aggregate belongs to the group of runs it was worked out from. Nothing here knows an episode, a world or a rule by name.
"""
import json
import re

from episode.components import COMPARISONS

from .models import BriefV2, RunGroup, StatementV2

FACT = ("OBSERVED", "INFERRED")
RESIDENT = re.compile(r"\b(?:npc-)?(0\d\d)\b")
MANY = re.compile(r"\b(seeds?|islands|hòn đảo khác|median|trung vị)\b", re.I)
GROUP = re.compile(r"\b(seeds?|islands?|hòn đảo)\b", re.I)
EVERY = re.compile(r"\b(worlds|thế giới)\b", re.I)


def sentences_of(storyboard: dict) -> dict[str, dict]:
    return {s["sentence_id"]: s for scene in storyboard["scenes"] for s in scene["narration"]}


def spoken_of(sentence: dict) -> set[tuple[str, str]]:
    """(resident, world) for everybody a check of this sentence proves something about."""
    found = set()
    for check in sentence["checks"]:
        worlds = {check["world"]}
        if kinds := COMPARISONS.get(check["check"]):
            worlds = set()
            for kind, value in zip(kinds, check["arguments"]):
                worlds |= {value} if kind == "world" else set(value) if kind == "worlds" else {value[0]} if kind == "anyevent" else set()
        found |= {(npc, w) for npc in re.findall(r"npc-\d{3}", json.dumps(check["arguments"])) for w in worlds}
    return found


def _named(brief: BriefV2, text: str) -> set[str]:
    return {k for k, w in brief.worlds.items() if re.search(rf"\b{re.escape(w.label)}\b", text)}


def _group(name: str, group: RunGroup | None, known: list[dict]) -> list[str]:
    if group is None:
        return [f"{name}: names a group of runs that the brief does not have"]
    found = []
    for k in known:
        if not k["datasets"]:
            found.append(f"{name}: sentence {k['sentence_id']} speaks of worlds, not of a group of runs")
        for d in k["datasets"]:
            if group.datasets.get(d["dataset"]) != d["sha256"] or d["seeds"] != group.seeds or not {d["policy"], d["against"]} <= set(group.policies):
                found.append(f"{name}: sentence {k['sentence_id']} was worked out from other runs than those of the group")
    return found


def check_scope(name: str, s: StatementV2, brief: BriefV2, sentences: dict[str, dict]) -> list[str]:
    """What a statement speaks of. That it is proven at all is checked for every kind of brief in editorial.review."""
    named, residents = _named(brief, s.text), {f"npc-{n}" for n in RESIDENT.findall(s.text)}
    several = len(brief.worlds) > 1
    if s.classification not in FACT:
        return [f"{name}: names {', '.join(sorted(residents))} without a world"] if residents and several and not named else []
    if not s.worlds and not s.run_group:
        return [f"{name}: does not say of which worlds or of which group of runs it speaks"]
    if unknown := set(s.worlds) - brief.worlds.keys():
        return [f"{name}: {', '.join(sorted(unknown))} is not a world of the brief"]
    known = [sentences[i] for i in s.sentences if i in sentences]
    if s.run_group:
        found = _group(name, brief.run_groups.get(s.run_group), known)
        found += [f"{name}: an aggregate says nothing about {', '.join(sorted(residents))}"] if residents else []
        found += [] if GROUP.search(s.text) else [f"{name}: does not say that it speaks of many islands"]
        return found + [f"{name}: {f.path} is one run, not the group" for f in s.figures if "run_id=" in f.path]
    found = [f"{name}: sentence {k['sentence_id']} is an aggregate of many runs" for k in known if k["datasets"]]
    shown = {w for k in known for w in k["worlds"]}
    if known and shown != set(s.worlds):
        found.append(f"{name}: speaks of {sorted(s.worlds)}, its sentences prove something about {sorted(shown)}")
    if MANY.search(s.text):
        found.append(f"{name}: a few worlds are told like a sample of many")
    missing = set(s.worlds) - named
    if several and missing and not (set(s.worlds) == brief.worlds.keys() and EVERY.search(s.text)):
        found.append(f"{name}: does not name {', '.join(sorted(brief.worlds[k].label for k in missing))}")
    found += [f"{name}: names {brief.worlds[k].label} and proves nothing about it" for k in sorted(named - set(s.worlds))]
    proven = {p for k in known for p in spoken_of(k)}
    found += [f"{name}: nothing about {n} in {brief.worlds[w].label} is proven" for n in sorted(residents) for w in s.worlds if (n, w) not in proven]
    runs = {brief.worlds[w].run_id for w in s.worlds}
    return found + [f"{name}: {f.path} is not a figure of the worlds it names" for f in s.figures if not any(f"run_id={r}" in f.path for r in runs)]


def check_board(brief: BriefV2, storyboard: dict) -> list[str]:
    """The storyboard shows exactly the worlds of the brief, and every event, chart and aggregate belongs to them or to a named group."""
    stored = storyboard.get("worlds")
    if not isinstance(stored, dict):
        return ["the storyboard is made from one run without a name"]
    found = [] if {k: (w["run_id"], w["label"]) for k, w in stored.items()} == {k: (w.run_id, w.label) for k, w in brief.worlds.items()} else ["the storyboard shows other worlds than the brief names"]
    ids = {k: w.run_id for k, w in brief.worlds.items()}
    for scene in storyboard["scenes"]:
        if ids.get(scene["world"]) != scene["run_id"]:
            found.append(f"scene {scene['scene']}: is drawn from another run than its world")
        for s in scene["narration"]:
            if any(ids.get(e["world"]) != e["run_id"] for e in s["evidence"]):
                found.append(f"{s['sentence_id']}: cites an event of another run than its world")
            if s["datasets"] and not any(not _group("", g, [s]) for g in brief.run_groups.values()):
                found.append(f"{s['sentence_id']}: no group of the brief holds the runs of this aggregate")
    used = {(d["dataset"], d["sha256"]) for s in sentences_of(storyboard).values() for d in s["datasets"]}
    listed = {item for g in brief.run_groups.values() for item in g.datasets.items()}
    if idle := listed - used:
        found.append(f"groups list results that no sentence uses: {sorted(n for n, _ in idle)}")
    proven = {p for s in sentences_of(storyboard).values() for p in spoken_of(s)}
    for c in brief.focal_characters:
        found += [f"{c.npc} is not spoken of in {brief.worlds[w].label}" for w in c.worlds if (c.npc, w) not in proven]
        found += [f"{c.npc} is spoken of in {brief.worlds[w].label}, and the brief does not say so" for n, w in sorted(proven) if n == c.npc and w in brief.worlds and w not in c.worlds]
    return found
