"""Writes the frozen EP001 modules as episode manifests (ADR 0012). Run once from the repository root with PYTHONPATH=backend:

    python artifacts/evidence/VS4.1/convert.py

It only reads the modules. Names such as gather_051_t463 are made from the stored events, so nobody has to invent them.
"""
import json
import re
from pathlib import Path

from app.persistence.store import RunStore, event_core
from cinema import shots_083, shots_083_polish, shots_083_v2
from cinema.bundle import sha256
from episode.components import PROOFS
from story import resident_083, resident_083_v2

ROOT = Path(__file__).resolve().parents[3]
SIZE = 64
DATABASE = "data/vs1/balanced-p100-s2026.db"
SERIES = json.loads((ROOT / "production/series.json").read_text(encoding="utf-8"))
FOLDER = "production/episodes/EP001-resident-083"


def stored(run_id: str) -> tuple[dict, dict[int, dict]]:
    with RunStore(ROOT / DATABASE) as store:
        row = store.run(run_id)
        run = {"run_id": run_id, "database": DATABASE, "database_sha256": sha256(ROOT / DATABASE), "state_hash": row["state_hash"], "event_head_hash": row["event_head_hash"], "rules": row["engine_version"]}
        return run, {c["seq"]: c for c in map(event_core, store.events(run_id))}


def convert(script, staging, events: dict, run: dict, head: dict, tail: dict) -> dict:
    named, tiles = {}, {}

    def event(seq: int) -> str:
        core = events[seq]
        action = core["payload"].get("action")
        name = f"{action['type'].lower()}_{core['actor_id'][4:]}_t{core['tick']}" if action else f"needs_t{core['tick']}"
        assert named.setdefault(name, seq) == seq, name
        return "@" + name

    def tile(place) -> str:
        x, y = (place % SIZE, place // SIZE) if isinstance(place, int) else place
        name = f"tile_{x}_{y}"
        tiles[name] = [x, y]
        return "@" + name

    def check(item: tuple) -> dict:
        name, *args = item
        kinds = PROOFS[name]
        if kinds and kinds[-1].endswith("*"):
            kinds = (kinds[-1][:-1],) * len(args)
        turn = {"event": event, "tile": tile, "npcs": list}
        return {"check": name, "args": [a if a is None else turn.get(k.rstrip("?"), lambda v: v)(a) for k, a in zip(kinds, args)]}

    def text(en, vi, kind, checks) -> dict:
        return {"en": en, "vi": vi, "class": kind, "checks": [check(c) for c in checks]}

    def moment(value) -> dict:
        if len(value) == 1:
            return {"at": {"start": "start", "end": "end", "outro": "closing"}[value[0]]}
        if value[0] == "seq":
            return {"event": event(value[1])}
        return {"sentence": value[0], ("word" if isinstance(value[1], str) else "part"): value[1]}

    def span(item: dict, default_end=("end",)) -> dict:
        return {"from": moment(item["from"]), "to": moment(item.get("to", default_end))}

    def target(item: dict) -> dict:
        if item == shots_083.ISLAND:
            return {"island": True}
        return ({"npc": item["npc"]} if "npc" in item else {}) | ({"point": list(item["tile"])} if "tile" in item else {})

    def scene(words: dict, shot: dict) -> dict:
        en, vi, checks, *kind = words["screen"]
        overlays = [{"kind": "spring_label", "tile": tile(s["tile"]), "label": s["label"], **span(s), **{k: s[k] for k in ("gauge", "beside", "big") if k in s}} for s in shot.get("springs", [])]
        if "vitals" in shot:
            overlays.append({"kind": "vitals", **span(shot["vitals"])})
        if "status" in shot:
            overlays.append({"kind": "status_card", "fields": shot["status"]})
        if "chart" in shot:
            overlays.append({"kind": "chart", **{k: shot["chart"][k] for k in ("fields", "from_tick", "to_tick", "title")}, **span(shot["chart"])})
        for key, kind_ in (("heatmap", "heatmap"), ("focus", "spotlight"), ("abilities", "abilities")):
            if key in shot:
                overlays.append({"kind": kind_, **span(shot[key])})
        if "collapses" in shot:
            overlays.append({"kind": "collapse_map", **span(shot["collapses"]), "stocked_from": moment(shot["collapses"]["stocked_from"])})
        if "water_left" in shot:
            overlays.append({"kind": "water_left", **span(shot["water_left"]), "near_from": moment(shot["water_left"]["near_from"]), "steps": shot["water_left"]["steps"]})
        if "panel" in shot:
            p = shot["panel"]
            overlays.append({"kind": "panel", "panel": p["kind"], **({"tiles": [tile(t) for t in p["tiles"]], "tick": p["tick"]} if "tiles" in p else {}), **span(p),
                             **({"rows": [moment(m) for m in p["rows"]]} if "rows" in p else {}), **({"second_from": moment(p["second_from"])} if "second_from" in p else {})})  # fmt: skip
        if "trail" in shot:
            overlays.append({"kind": "trail", "from_tick": shot["trail"]})
        if shot.get("goal"):
            overlays.append({"kind": "goal_line"})
        if "gift" in shot:
            overlays.append({"kind": "gift", "event": event(shot["gift"])})
        if "chip" in shot:
            overlays.append({"kind": "chip", "from": moment(shot["chip"]), "to": moment(shot.get("chip_to", ("end",)))})
        names = []
        for n in shot["names"]:
            limits = {k: moment(shot[key][n]) for k, key in (("from", "names_from"), ("to", "names_to"), ("below", "name_below")) if n in shot.get(key, {})}
            names.append({"npc": f"npc-{n}", **limits})
        return {
            "run": "island", "title": words["title"], "focus": event(words["focus"]), "sentences": [text(*s) for s in words["sentences"]],
            "screen": text(en, vi, kind[0] if kind else "OBSERVED", checks),
            "direction": {"visual": words["visual"], "camera": words["camera"], **{k: words[k] for k in ("view", "sound") if k in words}},
            "time": [[moment(m), event(h[1]) if isinstance(h, tuple) else h] for m, h in shot["time"]],
            "camera": [{"preset": "key", "at": moment(m), "target": target(t), "zoom": z} for m, t, z in shot["camera"]],
            "names": names, **({"show": [p for p in shot["show"] if p != "status"]} if "show" in shot else {}), "overlays": overlays,
            **({"sounds": [{"kind": k, "event": event(s)} for k, s in shot["sounds"]]} if "sounds" in shot else {}),
            **({"quiet": span(shot["quiet"])} if "quiet" in shot else {}), **{k: shot[k] for k in ("light_hour", "fade_out") if k in shot},
        }  # fmt: skip

    scenes = [scene(w, s) for w, s in zip(script.SCENES, staging.SCENES, strict=True)]
    cast = [{"npc": n, "role": r, "note": note, "evidence": [event(e) for e in seqs], "colour": SERIES["cast_colours"][n]} for n, r, note, seqs in script.CAST]
    minor = [{"npc": n, "role": r, "evidence": [event(e) for e in seqs]} for n, r, seqs in script.MINOR_ROLES]
    titles = [{"en": en, "vi": vi, "note": note, "evidence": [event(e) for e in seqs]} for en, vi, note, seqs in script.TITLES]
    look = staging.THUMBNAIL
    thumbnail = {"run": "island", "time": look["time"], "target": target(look["camera"][0]), "zoom": look["camera"][1], "text": look["text"], "tile": tile(look["spring"]),
                 "claims": [{"claim": "health", "value": 0}, {"claim": "units", "value": 1}, {"claim": "on_tile"}]}  # fmt: skip
    return {
        "format": "genesis-episode-manifest-v1", **head, "runs": {"island": run}, "hero": script.HERO, "cast": cast, "minor": minor,
        "not_used": [{"npc": n, "reason": r} for n, r in script.NOT_USED], "events": {k: {"run": "island", "seq": v} for k, v in sorted(named.items(), key=lambda x: x[1])},
        "tiles": tiles, **({"hud": staging.HUD} if hasattr(staging, "HUD") else {}), "scenes": scenes, "titles": titles, "thumbnail": thumbnail,
        "thumbnail_ideas": [dict(zip(("picture", "text", "classification", "note"), t)) for t in script.THUMBNAILS],
        **({"closing": {"seconds": staging.OUTRO, "texts": list(staging.OUTRO_TEXTS)}} if hasattr(staging, "OUTRO") else {}), **tail,
    }  # fmt: skip


def dump(value) -> str:
    """Indented, but a short record stays on one line, so a person can read and compare the file."""
    text = json.dumps(value, indent=1, ensure_ascii=False)
    for _ in range(6):
        text = re.sub(r"([\[{])\n\s*([^\[\]{}\n]*(?:\n\s*[^\[\]{}\n]*)*)\n\s*([\]}])", lambda m: m[1] + re.sub(r"\n\s*", " ", m[2]) + m[3] if len(re.sub(r"\n\s*", " ", m[2])) < 150 else m[0], text)
    assert json.loads(text) == value
    return text + "\n"


def main() -> None:
    run, events = stored(resident_083.RUN_ID)
    brief = {"path": f"{FOLDER}/episode_brief.json", "sha256": sha256(ROOT / FOLDER / "episode_brief.json")}
    voice = {"settings": "spec/voice.pilot.json", "recording_sha256": sha256(ROOT / "artifacts/vs3/voice/ep001_v2_darian/voice.json")}
    fixtures = ROOT / "backend/tests/fixtures/episodes"
    fixtures.mkdir(parents=True, exist_ok=True)
    for path, script, staging, head, tail in (
        (ROOT / FOLDER / "manifest.json", resident_083_v2, shots_083_polish, {"episode_id": "EP001", "revision": "V2", "brief": brief}, {"voice": voice}),
        (fixtures / "ep001_v1.json", resident_083, shots_083, {"episode_id": "TEST901", "revision": "V1", "brief": None}, {}),
        (fixtures / "ep001_v2_large.json", resident_083_v2, shots_083_v2, {"episode_id": "TEST902", "revision": "V1", "brief": None}, {}),
    ):
        path.write_text(dump(convert(script, staging, events, run, head, tail)), encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT).as_posix(), path.stat().st_size)


if __name__ == "__main__":
    main()
