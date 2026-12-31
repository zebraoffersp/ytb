"""Build narration, storyboard and evidence map from checked templates (ADR 0009, 0011). No AI, audio or video.

Usage: python -m story.narrative --manifest production/episodes/<ID>/manifest.json --out <new folder>
   or: python -m story.narrative --dir data/vs1 --script resident_083_v2 --out <new folder>   (episodes written before ADR 0012)
"""
import argparse
import importlib
import json
import re
from pathlib import Path

from .beats import INFERRED, OBSERVED
from .proof import RULES, Proof, ProofError, Run, need

DRAMATIZED = "DRAMATIZED"
QUESTION = "QUESTION"  # an open question or untested idea; it claims nothing
WORDS_PER_MINUTE = 145
PAUSE = 1.0  # seconds after each scene
MIN_SECONDS, MAX_SECONDS = 60, 120
MIN_SCENES, MAX_SCENES = 8, 12
UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINALS = "zeroth first second third fourth fifth sixth seventh eighth ninth tenth".split()
VI_DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()
VI_ORDINALS = {1: "nhất", 2: "hai", 3: "ba", 4: "tư", 5: "năm"}

# A template may not state a number itself. "one" is left out because "the one who" is not a number.
NUMBER_EN = re.compile(rf"\d+|\b({'|'.join(UNITS[2:] + TENS[2:] + ORDINALS[2:])}|hundred|thousand|twice|both times)\b", re.I)
NUMBER_VI = re.compile(r"\d+")
FORBIDDEN_EN = re.compile(
    r"\b(die[sd]?|dead|death|dying|kill\w*|sav(e|es|ed|ing)|rescu\w*|betray\w*|steal\w*|stole\w*|enem\w*|fight\w*|hat(e|es|ed)|lov(e|es|ed)|fear\w*|afraid|hop(e|es|ed|ing)"
    r"|want\w*|tr(y|ies|ied)|decid\w*|desperate\w*|sad\w*|lonely|kind\w*|cruel\w*|guilt\w*|regret\w*|says?|said|ask\w*|beg\w*|thank\w*|friend\w*|because)\b", re.I)  # fmt: skip
FORBIDDEN_VI = re.compile(
    r"\b(chết|tử vong|giết|cứu\w*|phản bội|trộm|cướp|kẻ thù|thù|ghét|yêu|sợ|hy vọng|muốn|cố gắng|tuyệt vọng|buồn|cô đơn|tử tế|tàn nhẫn|hối hận|cảm ơn|nói|hỏi|cầu xin|bạn bè|vì)\b", re.I)  # fmt: skip


def english(value: int) -> str:
    if value < 20:
        return UNITS[value]
    if value < 100:
        return TENS[value // 10] + (f"-{UNITS[value % 10]}" if value % 10 else "")
    if value < 1000:
        return f"{UNITS[value // 100]} hundred" + (f" {english(value % 100)}" if value % 100 else "")
    return f"{english(value // 1000)} thousand" + (f" {english(value % 1000)}" if value % 1000 else "")


def render(template: str, slots: dict, language: str, digits: bool = False) -> str:
    def text(kind: str, value) -> str:
        if kind == "name":
            return f"Resident {value}" if language == "en" else f"Cư dân {value}"
        if kind == "decimal":  # one half, from a median of whole numbers
            whole, _, part = str(value).partition(".")
            return f"{value}" if digits and language == "en" else f"{whole},{part}" if language == "vi" else f"{english(int(whole))} point {english(int(part))}"
        if digits:
            return f"{value:,}" if language == "en" else f"{value:,}".replace(",", ".")
        if kind == "ordinal":
            return ORDINALS[value] if language == "en" else VI_ORDINALS.get(value, str(value))
        return english(value) if language == "en" else f"{value:,}".replace(",", ".")

    used = set(re.findall(r"\{(\w+)\}", template))
    need(used == set(slots), f"slots {sorted(slots)} do not match the template: {template}")
    result = template.format(**{name: text(*slot) for name, slot in slots.items()})
    return result[0].upper() + result[1:]


def check_wording(en: str, vi: str, hero: str | None = None) -> None:
    """`hero` is the number of the followed resident, the only digits a template may hold."""
    for text, patterns in ((en, (NUMBER_EN, FORBIDDEN_EN)), (vi, (NUMBER_VI, FORBIDDEN_VI))):
        bare = re.sub(r"\{\w+\}" + (rf"|\b{hero}\b" if hero else ""), " ", text)
        for pattern in patterns:
            found = pattern.search(bare)
            need(not found, f"unproven number or forbidden word {found and found.group()!r}: {text}")


def prove(run: Run, checks: list[tuple]) -> Proof:
    proof = Proof(run)
    for name, *args in checks:
        proof.check(name, *args)
    return proof


def build_sentence(run: Run, sentence_id: str, sentence: tuple, hero: str | None = None) -> dict:
    en, vi, classification, checks = sentence
    check_wording(en, vi, hero)
    proof = prove(run, checks)
    if classification in (DRAMATIZED, QUESTION):
        need(not checks, f"{sentence_id}: a {classification} line does not claim proof")
        need((classification == QUESTION) <= (en.endswith("?") and vi.endswith("?")), f"{sentence_id}: a QUESTION must be asked as one")
    else:
        need(bool(proof.evidence), f"{sentence_id}: no evidence")
        need((classification == INFERRED) == bool(proof.rules), f"{sentence_id}: a line is INFERRED exactly when it uses an engine rule")
    return {
        "sentence_id": sentence_id,
        "en": render(en, proof.slots, "en"),
        "vi": render(vi, proof.slots, "vi"),
        "classification": classification,
        "rules": [{"rule": r, "text": RULES[r]} for r in dict.fromkeys(proof.rules)],
        "methods": proof.methods,
        "evidence": [proof.evidence[s] for s in sorted(proof.evidence)],
        "checks": [{"check": name, "arguments": args} for name, *args in checks],
    }


def spoken_words(text: str) -> int:
    """Words as read aloud; an ID such as 083 is read as three digits."""
    return sum(3 if re.fullmatch(r"0\d\d", w) else 1 for w in re.findall(r"[\w'-]+", text))


def build_scene(run: Run, number: int, scene: dict, main: str, tell=None, prove=prove) -> dict:
    """`tell` and `prove` replace those of this module when an episode has several runs (story.worlds); the scene itself shows `run`."""
    sentences = [(tell or build_sentence)(run, f"S{number:02d}-{i}", s, main[4:]) for i, s in enumerate(scene["sentences"], start=1)]
    en, vi, checks, *kind = scene["screen"]  # a fourth item replaces the class OBSERVED
    screen = prove(run, checks)
    focus = run.view(scene["focus"])
    seqs = sorted({e["event_seq"] for s in sentences for e in s["evidence"] if e["run_id"] == run.run_id} | set(screen.evidence))
    hero = run.history[main][focus["tick"]]
    where = focus["location"] or [hero["x"], hero["y"]]
    places = {tuple(run.views[s]["location"] or ()) for s in seqs} | {(p[t]["x"], p[t]["y"]) for p in run.history.values() for t in {run.views[s]["tick"] for s in seqs}}
    for x, y in re.findall(r"\((\d+),(\d+)\)", scene["visual"] + scene["camera"]):
        need((int(x), int(y)) in places | {(where[0], where[1])}, f"scene {number}: nobody is at ({x},{y}) in its events")
    actors = sorted({p for s in seqs for p in (run.views[s]["actor_id"], run.views[s]["target_id"]) if p} | {main})
    words = sum(spoken_words(s["en"]) for s in sentences)
    ticks = [run.views[s]["tick"] for s in seqs] or [focus["tick"]]  # a sentence may speak only of an experiment
    return {
        "scene": number,
        "title": scene["title"],
        "seconds": round(words / WORDS_PER_MINUTE * 60 + PAUSE, 1),
        "simulation_ticks": {"focus": focus["tick"], "first_cited": min(ticks), "last_cited": max(ticks)},
        "actor_ids": actors,
        "location": {"focus_event": where, "terrain_resource": run.resources.get(where[1] * run.size + where[0])},
        "event_seq": {"focus": scene["focus"], "cited": seqs},
        "narration": sentences,
        "on_screen_text": {"en": render(en, screen.slots, "en", True), "vi": render(vi, screen.slots, "vi", True), "classification": kind[0] if kind else OBSERVED,
                           "evidence_seq": sorted(screen.evidence)},
        "visual_direction": scene["visual"],
        "camera_direction": scene["camera"],
        "staging_classification": DRAMATIZED,
        "classifications": sorted({s["classification"] for s in sentences}),
        **{k: scene[k] for k in ("view", "sound") if k in scene},
    }  # fmt: skip


def _effect(run: Run, view: dict, main: str) -> str:
    action = view["action"]
    if view["kind"] == "metabolism_changed":
        before, after = (view[side][main]["needs"] for side in ("before", "after"))
        return f"{main}: máu {before['health']} → {after['health']}, đói {after['hunger']}, khát {after['thirst']}"
    npc, text = view["actor_id"], action["type"]
    before, after = (view[side][npc] for side in ("before", "after"))
    if text == "GATHER":
        tile = action["target_tile"]
        return f"{npc} GATHER {action['resource']} tại ({tile % run.size},{tile // run.size}); ô còn {run.stock(tile, view['seq'])}"
    if text == "MOVE":
        tile = action["target_tile"]
        return f"{npc} MOVE {before['position']} → {after['position']}, mục tiêu {action['resource']} tại ({tile % run.size},{tile // run.size})"
    if text == "GIFT":
        return f"{npc} GIFT 1 {action['resource']} cho {view['target_id']}"
    return f"{npc} {text}; máu {after['needs']['health']}, đói {after['needs']['hunger']}, khát {after['needs']['thirst']}"


def build(story, folder: Path) -> dict:
    """`story` is a script: a module such as resident_083, or the script part of an episode manifest."""
    least, most = getattr(story, "SECONDS", (MIN_SECONDS, MAX_SECONDS))
    people = {story.HERO, *story.MINOR, *(c[0] for c in story.CAST)}
    checks = [c for scene in story.SCENES for s in scene["sentences"] for c in s[3]]
    # Actions whose decision is recomputed
    decided = {c[1] for c in checks if c[0] in ("nearest", "nearest_not_fullest")} | {c[3] for c in checks if c[0] == "redirected"}
    run = Run(folder / story.DATABASE, story.RUN_ID, people, decided, getattr(story, "FIGURES", None))
    need((run.scenario, run.seed) == (story.SCENARIO, story.SEED), f"the run is {run.scenario}, seed {run.seed}")
    scenes = [build_scene(run, n, s, story.HERO) for n, s in enumerate(story.SCENES, start=1)]
    seqs = sorted({q for s in scenes for q in s["event_seq"]["cited"]})
    used_in = {q: [s["scene"] for s in scenes if q in s["event_seq"]["cited"]] for q in seqs}
    timeline = [
        {"tick": run.views[q]["tick"], "day": (run.views[q]["tick"] - 1) // 24 + 1, "event_seq": q, "event_id": run.views[q]["event_id"], "kind": run.views[q]["kind"],
         "description": _effect(run, run.views[q], story.HERO), "classification": OBSERVED, "scenes": used_in[q]}
        for q in seqs
    ]  # fmt: skip
    cast = []
    for npc, role, note, evidence in story.CAST:
        end = run.history[npc][run.last_tick]
        cast.append({"npc_id": npc, "role": role, "note": note, "state_at_end": end,
                     "evidence": [{"run_id": run.run_id, "tick": run.view(s)["tick"], "event_seq": s, "description": _effect(run, run.view(s), story.HERO)} for s in evidence]})  # fmt: skip
    minor = [{"npc_id": n, "role": r, "evidence": [{"tick": run.view(s)["tick"], "event_seq": s, "description": _effect(run, run.view(s), story.HERO)} for s in e]} for n, r, e in story.MINOR_ROLES]
    for _, _, _, evidence in story.TITLES:
        for seq in evidence:
            run.view(seq)
    seconds = round(sum(s["seconds"] for s in scenes), 1)
    need(MIN_SCENES <= len(scenes) <= MAX_SCENES, f"{MIN_SCENES} to {MAX_SCENES} scenes are required")
    need(least <= seconds <= most, f"{seconds} s is outside the target length")
    head = {"run_id": run.run_id, "scenario": run.scenario, "population": run.population, "seed": run.seed}
    return {"head": head, "scenes": scenes, "timeline": timeline, "cast": cast, "minor": minor, "seconds": seconds}


def storyboard(result: dict) -> dict:
    return result["head"] | {"total_seconds": result["seconds"], "scenes": result["scenes"]}


def measures(result: dict) -> dict:
    sentences = [s for scene in result["scenes"] for s in scene["narration"]]
    text = " ".join(s["en"] for s in sentences)
    words = [w.lower() for w in re.findall(r"[\w'-]+", text)]
    triples = [tuple(words[i : i + 3]) for i in range(len(words) - 2)]
    spoken = sum(spoken_words(s["en"]) for s in sentences)
    return {
        "scenes": len(result["scenes"]),
        "sentences": len(sentences),
        "words": len(words),
        "spoken_words": spoken,
        "seconds_at_145_wpm_with_pauses": result["seconds"],
        "seconds_at_130_and_160_wpm_with_pauses": [round(spoken / w * 60 + PAUSE * len(result["scenes"]), 1) for w in (130, 160)],
        "by_classification": {c: sum(s["classification"] == c for s in sentences) for c in (OBSERVED, INFERRED, DRAMATIZED, *([QUESTION] if any(s["classification"] == QUESTION for s in sentences) else []))},
        "factual_sentences_without_evidence": sum(not s["evidence"] and s["classification"] not in (DRAMATIZED, QUESTION) for s in sentences),
        "evidence_items": sum(len(s["evidence"]) for s in sentences),
        "distinct_events": len(result["timeline"]),
        "longest_sentence_words": max(len(re.findall(r"[\w'-]+", s["en"])) for s in sentences),
        "repeated_three_word_phrases_percent": round(100 * (1 - len(set(triples)) / len(triples)), 1),
    }


def _table(head: list[str], rows: list[list]) -> str:
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def _narration(story, result: dict, language: str) -> str:
    en, vi = getattr(story, "HEADING", story.TITLES[0][:2])
    number, run_id = story.HERO[4:], result["head"]["run_id"]
    aloud = " ".join((UNITS if language == "en" else VI_DIGITS)[int(d)] for d in number)
    title = f"# {en if language == 'en' else vi}"
    note = (
        f"Narration draft. Computer simulation, run `{run_id}`. About {result['seconds']:.0f} seconds at {WORDS_PER_MINUTE} words per minute, pauses included. Read {number} as \"{aloud}\"."
        if language == "en"
        else f"Bản dịch của narration_en.md, cùng số câu và cùng bằng chứng. Mô phỏng máy tính, run `{run_id}`. Đọc {number} là \"{aloud}\"."
    )
    body = "\n\n".join(f"**{s['scene']}.** " + " ".join(x[language] for x in s["narration"]) for s in result["scenes"])
    return f"{title}\n\n{note}\n\n{body}\n"


def _storyboard(story, result: dict) -> str:
    head = result["head"]
    text = f"""# Storyboard: Resident {story.HERO[4:]}

Run `{head["run_id"]}` ({head["scenario"]}, {head["population"]} NPC, seed {head["seed"]}). {len(result["scenes"])} cảnh, khoảng {result["seconds"]:.0f} giây.
1 tick là 1 giờ mô phỏng. Vị trí là (x,y) trên bản đồ 64x64. Mã câu (S01-1) tra trong evidence_map.json.
Hình ảnh, góc máy, ánh sáng và ngoại hình là dàn dựng, nên luôn thuộc loại DRAMATIZED. Vị trí, chỉ số và thứ tự sự kiện lấy từ dữ liệu.
"""
    for s in result["scenes"]:
        t, place = s["simulation_ticks"], s["location"]
        rows = [[x["sentence_id"], x["en"], x["vi"], x["classification"], ", ".join(str(e["event_seq"]) for e in x["evidence"]) or ("không có (câu hỏi)" if x["classification"] == QUESTION else "không có (câu dẫn)")] for x in s["narration"]]
        ground = {"water": "ô suối", "food": "ô đất màu"}.get(place["terrain_resource"], "ô đất khác")
        text += f"""
## Cảnh {s["scene"]}: {s["title"]} ({s["seconds"]} giây)
- **Tick:** {t["focus"]} (bằng chứng từ {t["first_cited"]} đến {t["last_cited"]})
- **Nhân vật:** {", ".join(s["actor_ids"])}
- **Vị trí:** ({place["focus_event"][0]},{place["focus_event"][1]}), {ground}
- **Sự kiện chính:** event_seq {s["event_seq"]["focus"]}
- **Hình ảnh (DRAMATIZED):** {s["visual_direction"]}
- **Máy quay (DRAMATIZED):** {s["camera_direction"]}
{"".join(f"- **{n} (DRAMATIZED):** {s[k]}" + chr(10) for n, k in (("Góc nhìn", "view"), ("Âm thanh", "sound")) if k in s)}- **Chữ trên hình ({s["on_screen_text"]["classification"]}):** {s["on_screen_text"]["en"]} / {s["on_screen_text"]["vi"]}

{_table(["Câu", "Narration", "Bản dịch", "Phân loại", "event_seq"], rows)}
"""
    return text


def _casting(story, result: dict) -> str:
    rows = [[c["npc_id"], c["role"], c["note"], "<br>".join(f"tick {e['tick']}, seq {e['event_seq']}: {e['description']}" for e in c["evidence"]), f"máu {c['state_at_end']['health']}"] for c in result["cast"]]
    minor = [[c["npc_id"], c["role"], "<br>".join(f"tick {e['tick']}, seq {e['event_seq']}: {e['description']}" for e in c["evidence"])] for c in result["minor"]]
    return f"""# Phân vai

Vai trò chỉ mô tả việc đã xảy ra trong run, không phải tính cách hay động cơ. Ngoại hình và giọng nói không có trong dữ liệu.

{_table(["NPC", "Vai trò", "Ghi chú", "Bằng chứng", "Cuối run"], rows)}

## Xuất hiện không nêu tên
{_table(["NPC", "Vai trò", "Bằng chứng"], minor)}

## Có trong nhóm nhân vật VS1 nhưng không dùng
{_table(["NPC", "Lý do"], [list(x) for x in story.NOT_USED])}
"""


def write(story, result: dict, out: Path) -> None:
    out.mkdir(parents=True)

    def save(name: str, value) -> None:
        text = value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False) + "\n"
        (out / name).write_text(text, encoding="utf-8", newline="\n")

    head = result["head"]
    save("narration_en.md", _narration(story, result, "en"))
    save("narration_vi.md", _narration(story, result, "vi"))
    save("storyboard.json", storyboard(result))
    save("storyboard.md", _storyboard(story, result))
    save("evidence_map.json", head | {"sentences": [{"scene": s["scene"]} | x for s in result["scenes"] for x in s["narration"]]})
    save("event_timeline.json", head | {"events": result["timeline"]})
    rows = [[e["tick"], e["day"], e["event_seq"], e["description"], ", ".join(map(str, e["scenes"]))] for e in result["timeline"]]
    save("event_timeline.md", f"# Dòng thời gian sự kiện\n\nMọi dòng là OBSERVED, từ run `{head["run_id"]}`.\n\n{_table(['Tick', 'Ngày', 'event_seq', 'Sự kiện', 'Cảnh'], rows)}\n")
    save("character_casting.json", head | {"cast": result["cast"], "minor": result["minor"], "not_used": [dict(zip(("npc_id", "reason"), x)) for x in story.NOT_USED]})
    save("character_casting.md", _casting(story, result))
    rows = [[i, en, vi, ", ".join(map(str, seqs)), note] for i, (en, vi, note, seqs) in enumerate(story.TITLES, start=1)]
    thumbs = [[i, *row] for i, row in enumerate(story.THUMBNAILS, start=1)]
    save("title_thumbnail.md", f"""# Đề xuất tiêu đề và thumbnail

Tiêu đề và thumbnail chưa được thử với người xem.

## Tiêu đề
{_table(["#", "Tiếng Anh", "Tiếng Việt", "event_seq", "Ghi chú"], rows)}

## Thumbnail
{_table(["#", "Hình", "Chữ", "Phân loại", "Ghi chú"], thumbs)}

Quy tắc chung: ghi rõ đây là mô phỏng máy tính trong mô tả video; không dùng chữ hay hình gợi ý cái chết, sự cứu mạng, thù địch hoặc phản bội.
""")
    save("narrative_measures.json", head | measures(result))


def main() -> int:
    parser = argparse.ArgumentParser(prog="story.narrative")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path, help="episode manifest (ADR 0012)")
    source.add_argument("--script", help="module in backend/story that holds the templates; only for episodes older than the manifest")
    parser.add_argument("--dir", type=Path, help="folder of the run databases, with --script")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.script) != bool(args.dir):
        parser.error("--script and --dir belong together")
    try:
        if args.manifest:
            from episode.loader import load  # here, because the loader uses the word lists of this module

            episode = load(args.manifest)
            if episode.several:
                from . import worlds

                result = worlds.build(episode.script)
                worlds.write(result, args.out)
                print(f"{result['seconds']} s, {len(result['scenes'])} scenes in {len(result['head']['worlds'])} worlds")
                return 0
            story, folder = episode.script, episode.root
        else:
            story, folder = importlib.import_module(f"story.{args.script}"), args.dir
        result = build(story, folder)
    except ProofError as exc:
        print(f"NARRATIVE FAIL: {exc}")
        return 1
    write(story, result, args.out)
    print(json.dumps(measures(result), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
