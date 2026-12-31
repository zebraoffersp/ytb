"""Sentences about several stored runs, and about an experiment over many seeds (ADR 0015, step 1).

Every sentence has one scope: `one_world`, `worlds` (two or more runs of this episode) or `seed_set` (all seeds of an experiment).
What the picture shows is always one world; a sentence that speaks of another one has to name it.
"""
import json
import re
from pathlib import Path
from statistics import median

from app.services.rules import decide_of

from .beats import INFERRED, OBSERVED
from .narrative import DRAMATIZED, MAX_SCENES, QUESTION, build_scene, check_wording, render, spoken_words
from .proof import ROOT, RULES, Proof, ProofError, Run, need

ONE, SEVERAL, SEEDS = "one_world", "worlds", "seed_set"
RESULTS = "genesis-experiment-result-v1"
WORLD_RULES = RULES | {"rule_choice": "Đã chạy lại hàm quyết định mà run ghi nhận, trên trạng thái lúc NPC quyết định; kết quả đúng là hành động đã lưu."}

# Runs next to each other show what differs, not by which path one thing led to another. One world is not a sample.
CAUSAL = re.compile(r"\b(caus\w*|leads? to|led to|due to|therefore|thus|hence|thanks to|results? in|resulted in|makes?|made|prov(?:e|es|ed|en)|"
                    r"gây ra|dẫn đến|dẫn tới|khiến|nhờ|do đó|vì vậy|vì thế|cho nên|chứng minh)\b", re.I)  # fmt: skip
GENERAL = re.compile(r"\b(typical\w*|usual\w*|in general|generally|always|normally|on average|everywhere|most islands|every island|any island|real (?:world|life|people|society)|"
                     r"thường|luôn|nói chung|trung bình|mọi hòn đảo|ngoài đời|xã hội thật)\b", re.I)  # fmt: skip
MANY = {"en": re.compile(r"\b(islands|seeds)\b", re.I), "vi": re.compile(r"\b(hòn đảo|seed)\b", re.I)}
UNITS = {"residents": {"en": "residents", "vi": "cư dân"}}


def check_claims(text: str, words: list[str]) -> None:
    for pattern, what in ((CAUSAL, "a cause"), (GENERAL, "more than was measured")):
        found = pattern.search(text)
        need(not found, f"{found and found.group()!r} claims {what}: {text}")
    for word in words:
        need(not re.search(rf"\b{re.escape(word)}\b", text, re.I), f"{word!r} is not used in this episode: {text}")


def fewer(rows: dict[tuple[str, int], dict], seeds: list[int], policy: str, base: str) -> dict:
    """The paired comparison, worked out from the rows: how many fewer residents are affected under `policy`, seed by seed."""
    reduction = {s: rows[base, s]["residents_affected"] - rows[policy, s]["residents_affected"] for s in seeds}
    values = list(reduction.values())
    return {"reduction_by_seed": {str(s): v for s, v in reduction.items()}, "seeds_better": sum(v > 0 for v in values), "seeds_worse": sum(v < 0 for v in values), "seeds_equal": sum(v == 0 for v in values),
            "median_reduction": float(median(values))}  # fmt: skip


class Study:
    """Result file of an experiment, refused unless its pairs are complete and its aggregates follow from its rows."""

    def __init__(self, name: str, file: Path, stated, worlds: dict):
        """`stated` is the entry of the manifest."""
        data = json.loads(file.read_text(encoding="utf-8"))
        self.name, self.stated, self.sha256 = name, stated, stated.sha256
        self.file = file.relative_to(ROOT).as_posix() if file.is_relative_to(ROOT) else file.name
        need(data.get("format") == RESULTS, f"{name}: is not a result file of an experiment")
        need(data["technical"]["status"] == "TECHNICAL_PASS", f"{name}: the experiment is technically not valid")
        self.seeds, policies = stated.seeds, stated.policies
        need(self.seeds == sorted(set(self.seeds)), f"{name}: the seeds are not in order, or one is there twice")
        here, self.rows, unlisted = {w.stored.run_id: w for w in worlds.values()}, {}, []
        for row in data["runs"]:
            key = (row["policy"], row["seed"])
            need(row["residents_affected"] == len(set(row["affected"])), f"{name}: {key} counts {row['residents_affected']} residents and lists {len(set(row['affected']))}")
            if world := here.get(row["run_id"]):
                found = (row["state_hash"], row["event_head_hash"], row["start_state_hash"], row["seed"], row["rules"])
                need(found == (world.stored.state_hash, world.stored.event_head_hash, world.start_state_hash, world.seed, world.stored.rules), f"{name}: {key} is not the run that the world {world.key} shows")
            if row["seed"] not in self.seeds:
                unlisted += [] if world else [key]
                continue
            need(key not in self.rows, f"{name}: {key} is there twice")
            need(row["rules"] == policies.get(row["policy"]), f"{name}: {key} was made with {row['rules']}, the manifest says {policies.get(row['policy'])}")
            self.rows[key] = row
        need(not unlisted, f"{name}: rows that belong neither to the seeds nor to a world of the episode: {unlisted}")
        need(self.rows.keys() == {(p, s) for p in policies for s in self.seeds}, f"{name}: not every seed has a run of every policy")
        for seed in self.seeds:
            need(len({self.rows[p, seed]["start_state_hash"] for p in policies}) == 1, f"{name}: the runs of seed {seed} do not start from the same state")
        self.results = {}
        for title, stored in data["hypothesis"].items():
            policy, _, base = title.partition(" against ")
            need({policy, base} <= policies.keys(), f"{name}: {title} speaks of a policy that the manifest does not list")
            found = self.results[policy, base] = fewer(self.rows, self.seeds, policy, base)
            wrong = [k for k in found if stored.get(k) != found[k]]
            need(not wrong, f"{name}: {title}: {', '.join(wrong)} does not follow from the rows")

    def result(self, policy: str, base: str) -> dict:
        need((policy, base) in self.results, f"{self.name}: {policy} against {base} is not a comparison of this experiment")
        return self.results[policy, base]


class WorldProof(Proof):
    """The checks of one run that only a manifest of several runs may use."""

    def _chose_by_rule(self, seq: int) -> None:
        """The stored action is what the decision function recorded in this run gives, whichever it is."""
        view = self.run.view(seq)
        state = self.run.decisions[view["tick"]]
        chosen = decide_of(self.run.rules)(state, state.find(view["actor_id"])).to_dict()
        need(chosen == view["action"], f"event {seq}: the rule gives {chosen}")
        self.cite(seq)
        self.rules.append("rule_choice")

    def _whole_run(self, npc: str) -> None:
        own = self.run.actions[npc]
        self.cite(own[0]["seq"], own[-1]["seq"])

    def _never_at_zero(self, npc: str) -> None:
        low = [t for t, s in self.run.history[npc].items() if s["health"] == 0]
        need(not low and not self.collapses(npc), f"{npc}: health is zero after tick {low[:1]}")
        self._whole_run(npc)
        self.methods.append(f"Máu của {npc} trên 0 sau mọi tick từ 1 đến {self.run.last_tick}; hai sự kiện được dẫn là hành động đầu và cuối.")

    def collapses(self, npc: str) -> list[int]:
        return [seq for seq, who, _ in self.run.collapses if who == npc]

    def _collapses_of(self, slot: str, npc: str) -> None:
        fallen = self.collapses(npc)
        if fallen:
            self.cite(*fallen)
        else:
            self._whole_run(npc)
        self.methods.append(f"Đếm số lần máu của {npc} đi từ trên 0 về 0 trong cả run.")
        self.slots[slot] = ("number", len(fallen))


class Telling:
    """All checks of one sentence, made in as many worlds as it speaks of. Offers what story.narrative reads from a Proof."""

    def __init__(self, book: "Book", home: str):
        self.book, self.home, self.proofs, self.studies = book, home, {}, []
        self.slots, self.rules, self.methods = {}, [], []

    def proof(self, world: str) -> WorldProof:
        return self.proofs.setdefault(world, WorldProof(self.book.runs[world]))

    def check(self, name: str, world: str, *args) -> None:
        if across := getattr(self, f"_{name}", None):
            before = dict(self.slots)
            try:
                across(*args)
            except (LookupError, TypeError, AttributeError, StopIteration) as exc:
                raise ProofError(f"check {name}{args} does not fit the runs: {exc!r}") from exc
            need(all(self.slots[k] == v for k, v in before.items()), f"{name}: a slot is filled twice")
            return
        proof = self.proof(world)
        have = len(proof.rules), len(proof.methods), dict(proof.slots)
        proof.check(name, *args)
        fresh = {k: v for k, v in proof.slots.items() if k not in have[2]}
        need(not fresh.keys() & self.slots.keys() and all(proof.slots[k] == v for k, v in have[2].items()), f"{name}: a slot is filled twice")
        self.slots |= fresh
        self.rules += proof.rules[have[0] :]
        self.methods += proof.methods[have[1] :]

    # --- comparisons
    def _same_start(self, slot: str, keys: tuple[str, ...]) -> None:
        need(len(keys) > 1 and len({self.book.worlds[k].start_state_hash for k in keys}) == 1, f"{keys} do not start from the same state")
        for key in keys:
            self.proof(key).cite(next(s for s, v in self.book.runs[key].views.items() if v["kind"] == "metabolism_changed"))
        self.methods.append("Hash trạng thái tick 0 của các run bằng nhau; sự kiện được dẫn là sự kiện đầu tiên có mọi cư dân trong từng run.")
        self.slots[slot] = ("number", len(keys))

    def _first_difference(self, slot: str, npc: str, a: str, b: str) -> None:
        """First tick in which a resident does something else, from the same tile and with the same needs."""
        need(a != b, "a world is not compared with itself")
        for one, other in zip(self.book.runs[a].actions[npc], self.book.runs[b].actions[npc], strict=False):
            need(one["tick"] == other["tick"], f"{npc}: the actions do not belong to the same ticks")
            if one["action"] != other["action"]:
                before = [v["before"][npc] for v in (one, other)]
                need(before[0]["needs"] == before[1]["needs"] and before[0]["position"] == before[1]["position"], f"{npc}: needs or tile already differ at tick {one['tick']}")
                self.proof(a).cite(one["seq"])
                self.proof(b).cite(other["seq"])
                self.methods.append(f"Tick đầu tiên mà {npc} có hành động khác nhau giữa hai run; ô đứng và các nhu cầu ngay trước đó giống nhau.")
                self.slots[slot] = ("number", one["tick"])
                return
        raise ProofError(f"{npc} does the same in {a} and {b}")

    def _changed_sides(self, only_a: str, only_b: str, a: str, b: str) -> None:
        """Residents who collapse at least once in one of the two worlds and never in the other."""
        need(a != b, "a world is not compared with itself")
        fallen = {k: {who for _, who, _ in self.book.runs[k].collapses} for k in (a, b)}
        for key in (a, b):
            events = self.book.runs[key].collapses
            self.proof(key).cite(events[0][0], events[-1][0])
        self.methods.append("Một cư dân được tính khi có ít nhất một lần gục trong run này và không lần nào trong run kia; sự kiện được dẫn là lần gục đầu và cuối của mỗi run.")
        self.slots[only_a], self.slots[only_b] = ("number", len(fallen[a] - fallen[b])), ("number", len(fallen[b] - fallen[a]))

    def _study(self, name: str, policy: str, base: str, field: str) -> dict:
        study = self.book.studies[name]
        result = study.result(policy, base)
        self.studies.append({"dataset": name, "file": study.file, "sha256": study.sha256, "path": f"hypothesis.{policy} against {base}.{field}", "value": result[field], "unit": "seeds" if field == "seeds_better" else study.stated.unit, "measure": f"{study.stated.unit} affected",
                             "policy": study.stated.policies[policy], "against": study.stated.policies[base], "seeds": study.seeds,
                             "run_ids": [study.rows[p, s]["run_id"] for s in study.seeds for p in (base, policy)], "recomputed_from_rows": True})  # fmt: skip
        self.methods.append(f"So từng cặp run cùng seed và cùng trạng thái đầu, trên {len(study.seeds)} seed; đã tính lại từ từng dòng của {Path(study.file).name}.")
        return result

    def _seeds_fewer(self, slot: str, every: str, name: str, policy: str, base: str) -> None:
        """In how many of all seeds fewer residents collapsed under the first policy; paired by seed, ties do not count."""
        result = self._study(name, policy, base, "seeds_better")
        self.slots[slot], self.slots[every] = ("number", result["seeds_better"]), ("number", len(self.book.studies[name].seeds))

    def _median_fewer(self, slot: str, name: str, policy: str, base: str) -> None:
        value = self._study(name, policy, base, "median_reduction")["median_reduction"]
        self.slots[slot] = ("number", int(value)) if value == int(value) else ("decimal", value)

    # --- result
    @property
    def scope(self) -> str | None:
        """None when nothing is claimed."""
        if self.studies:
            need(not self.proofs, "a sentence speaks either of worlds of this episode or of the seeds of an experiment, not of both")
            return SEEDS
        return (ONE if len(self.proofs) == 1 else SEVERAL) if self.proofs else None

    @property
    def evidence(self) -> list[int]:
        """Events of the world on screen."""
        return sorted(self.proofs[self.home].evidence) if self.home in self.proofs else []

    def rows(self) -> list[dict]:
        order = sorted(self.proofs, key=lambda k: (k != self.home, k))
        return [{"world": k} | self.proofs[k].evidence[s] for k in order for s in sorted(self.proofs[k].evidence)]


class Book:
    """All runs and experiments an episode may speak of."""

    def __init__(self, story):
        self.worlds, self.words = story.WORLDS, story.WORDS
        people = {story.HERO, *story.MINOR, *(c[0] for c in story.CAST)}
        checks = [c for scene in story.SCENES for s in (*(x[3] for x in scene["sentences"]), scene["screen"][2]) for c in s]
        recomputed = {"nearest": 2, "nearest_not_fullest": 2, "chose_by_rule": 2, "redirected": 4}  # place of the event whose decision is made again
        decided = {(c[1], c[recomputed[c[0]]]) for c in checks if c[0] in recomputed}
        self.runs = {k: Run(w.database, w.stored.run_id, people, {seq for key, seq in decided if key == k}, story.FIGURES) for k, w in self.worlds.items()}
        for (key, seq), tick in story.EVENTS.items():
            need(self.runs[key].view(seq)["tick"] == tick, f"event {seq} of {key} belongs to tick {self.runs[key].view(seq)['tick']}, not {tick}")
        self.studies = {k: Study(k, file, stated, self.worlds) for k, (file, stated) in story.DATASETS.items()}

    def label(self, key: str) -> str:
        return self.worlds[key].stored.label

    def prove(self, home: str, checks: list[tuple]) -> Telling:
        telling = Telling(self, home)
        for name, world, *args in checks:
            telling.check(name, world, *args)
        return telling

    def check_scope(self, telling: Telling, texts: dict[str, str]) -> None:
        """The text has to say of what it speaks: other worlds by name, an experiment as many islands, and never the one for the other."""
        scope, used = telling.scope, set(telling.proofs)
        for language, text in texts.items():
            check_claims(text, self.words)
            named = {k for k in self.worlds if re.search(rf"\b{re.escape(self.label(k))}\b", text)}
            if scope == SEEDS:
                need(bool(MANY[language].search(text)), f"the figure covers many islands, and the sentence does not say so: {text}")
                rules = {r for s in telling.studies for r in (s["policy"], s["against"])}
                need(all(self.worlds[k].stored.rules in rules for k in named), f"a world with other rules than those compared is named: {text}")
                for s in telling.studies:
                    need(UNITS[self.studies[s["dataset"]].stated.unit][language] in text.lower(), f"the sentence does not say what is counted: {text}")
                if any(s["path"].endswith("median_reduction") for s in telling.studies):
                    need("median" in text.lower() or "trung vị" in text.lower(), f"a median has to be called one: {text}")
                if re.search(r"\bother\b|\bkhác\b", text, re.I):
                    seeds = {s for study in telling.studies for s in study["seeds"]}
                    need(not seeds & {w.seed for w in self.worlds.values()}, f"the island on screen is one of those counted: {text}")
                continue
            need(not (scope and MANY["en"].search(text)), f"worlds of one episode are no sample of islands: {text}")
            everyone = used == set(self.worlds) and re.search(r"\bworlds\b|\bthế giới\b", text, re.I)
            missing = used - named - ({telling.home} if scope == ONE else set())
            need(not missing or bool(everyone), f"the sentence speaks of {sorted(self.label(k) for k in missing)} without naming it: {text}")
            need(scope is None or named <= used, f"{sorted(self.label(k) for k in named - used)} is named, and nothing about it is proven: {text}")

    def sentence(self, home: str, sentence_id: str, sentence: tuple, hero: str) -> dict:
        en, vi, classification, checks = sentence
        check_wording(en, vi, hero)
        told = self.prove(home, checks)
        if classification in (DRAMATIZED, QUESTION):
            need(not checks, f"{sentence_id}: a {classification} line does not claim proof")
            need((classification == QUESTION) <= (en.endswith("?") and vi.endswith("?")), f"{sentence_id}: a QUESTION must be asked as one")
        else:
            need(told.scope is not None, f"{sentence_id}: no evidence")
            need((classification == INFERRED) == bool(told.rules), f"{sentence_id}: a line is INFERRED exactly when it uses an engine rule")
        texts = {"en": render(en, told.slots, "en"), "vi": render(vi, told.slots, "vi")}
        self.check_scope(told, texts)
        return {"sentence_id": sentence_id, **texts, "classification": classification, "scope": told.scope, "worlds": sorted(told.proofs), "rules": [{"rule": r, "text": WORLD_RULES[r]} for r in dict.fromkeys(told.rules)],
                "methods": told.methods, "evidence": told.rows(), "datasets": told.studies, "checks": [{"check": name, "world": world, "arguments": args} for name, world, *args in checks]}  # fmt: skip

    def scene(self, number: int, scene: dict) -> dict:
        home, hero = scene["world"], scene["hero"]
        built = build_scene(self.runs[home], number, scene, hero, lambda _, name, s, main: self.sentence(home, name, s, main), lambda _, checks: self.prove(home, checks))
        screen = self.prove(home, scene["screen"][2])
        self.check_scope(screen, {k: built["on_screen_text"][k] for k in ("en", "vi")})
        built["on_screen_text"] |= {"scope": screen.scope, "worlds": sorted(screen.proofs), "evidence": screen.rows(), "datasets": screen.studies}
        return {"scene": number, "world": home, "run_id": self.runs[home].run_id, "follow": hero} | built


def build(story, _folder: Path | None = None) -> dict:
    """The storyboard of a manifest of several runs. `story` is the script part of the episode."""
    book, (least, most) = Book(story), story.SECONDS
    for _, _, _, cited in [*story.CAST, *story.TITLES, *((None, None, None, e) for _, _, e in story.MINOR_ROLES)]:
        for world, seq in cited:
            book.runs[world].view(seq)
    scenes = [book.scene(n, s) for n, s in enumerate(story.SCENES, start=1)]
    seconds = round(sum(s["seconds"] for s in scenes), 1)
    need(len(scenes) <= MAX_SCENES and least <= seconds <= most, f"{len(scenes)} scenes, {seconds} s: outside the target length")
    ends = [{"npc_id": npc, "role": role, "note": note, "state_at_end": {k: r.history[npc][r.last_tick] for k, r in book.runs.items()}} for npc, role, note, _ in story.CAST]
    head = {"format": "genesis-storyboard-v2", "worlds": {k: w.head() for k, w in book.worlds.items()}}
    return {"head": head, "scenes": scenes, "cast": ends, "seconds": seconds}


def storyboard(result: dict) -> dict:
    return result["head"] | {"total_seconds": result["seconds"], "cast": result["cast"], "scenes": result["scenes"]}


def write(result: dict, out: Path) -> None:
    out.mkdir(parents=True)

    def save(name: str, value) -> None:
        (out / name).write_text(value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    worlds, scenes = result["head"]["worlds"], result["scenes"]
    save("storyboard.json", storyboard(result))
    save("evidence_map.json", result["head"] | {"sentences": [{"scene": s["scene"], "shown_world": s["world"]} | x for s in scenes for x in s["narration"]]})
    for language in ("en", "vi"):
        body = "\n\n".join(f"**{s['scene']}. {worlds[s['world']]['label']}** " + " ".join(x[language] for x in s["narration"]) for s in scenes)
        runs = "\n".join(f"- {w['label']}: {w['policy_label']}, run `{w['run_id']}`" for w in worlds.values())
        save(f"narration_{language}.md", f"# {'Narration' if language == 'en' else 'Lời kể (bản dịch)'}\n\nComputer simulation.\n{runs}\n\n{body}\n")
    spoken = sum(spoken_words(x["en"]) for s in scenes for x in s["narration"])
    kinds = [x["classification"] for s in scenes for x in s["narration"]]
    save("narrative_measures.json", {"scenes": len(scenes), "sentences": len(kinds), "spoken_words": spoken, "seconds_at_145_wpm_with_pauses": result["seconds"],
                                     "by_classification": {k: kinds.count(k) for k in (OBSERVED, INFERRED, DRAMATIZED, QUESTION)}})  # fmt: skip
