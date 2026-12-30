"""Character casting, story chains and scoring. Criteria are fixed in ADR 0008."""
from dataclasses import dataclass

from genesis.engine import TICKS_PER_DAY
from genesis.social import COMMUNITY_TRUST, communities

from .beats import WEIGHT, Beat, BeatFinder

MAX_CAST, MAX_BEATS, MAX_PER_TYPE = 5, 7, 2
SEED_WEIGHT = 3  # only NPCs with at least one beat this significant are considered
INTERACTIVE = ("GIFT", "TRADE", "FIRST_CONTACT", "BOND", "LAST_UNIT_LOST", "COMMUNITY_FORMED")
MIN_TOTAL, MIN_CAUSAL, MIN_CONSEQUENCE, MIN_CAST = 15, 3, 2, 2


@dataclass(slots=True)
class Candidate:
    focal: str
    cast: list[dict]
    beats: list[Beat]
    chain: list[Beat]  # the main causal chain, each beat proven to lead to the next
    scores: dict[str, int]
    reasons: dict[str, str]

    @property
    def total(self) -> int:
        return sum(self.scores.values())

    @property
    def failures(self) -> list[str]:
        checks = {
            f"tổng điểm dưới {MIN_TOTAL}/30": self.total < MIN_TOTAL,
            f"chuỗi nhân quả dưới {MIN_CAUSAL} liên kết": self.scores["causal_evidence"] < MIN_CAUSAL,
            f"hậu quả dưới {MIN_CONSEQUENCE}/5": self.scores["consequence"] < MIN_CONSEQUENCE,
            f"dưới {MIN_CAST} nhân vật có tương tác được ghi nhận": len(self.cast) < MIN_CAST,
        }
        return [name for name, failed in checks.items() if failed]


def band(value: float, limits: tuple[float, ...]) -> int:
    """5 when value is within the first limit, 4 within the second, and so on down to 0."""
    return next((5 - i for i, limit in enumerate(limits) if value <= limit), 0)


class StoryFinder:
    def __init__(self, finder: BeatFinder, population: int):
        self.finder, self.population = finder, population
        self.beats = sorted(finder.beats.values(), key=lambda b: (b.key[0], b.key[1:]))
        self.by_person: dict[str, list[Beat]] = {}
        self.effects: dict[tuple, list[Beat]] = {}
        subjects: dict[str, set[str]] = {}
        for beat in self.beats:
            subjects.setdefault(beat.type, set()).add(beat.subject)
            for person in beat.people:
                self.by_person.setdefault(person, []).append(beat)
            for cause, _ in beat.causes:
                self.effects.setdefault(cause, []).append(beat)
        self.share = {type_: len(people) / population for type_, people in subjects.items()}
        self.groups = communities(finder.trust)

    def candidates(self) -> list[Candidate]:
        found = [
            self._build(npc) for npc, beats in sorted(self.by_person.items()) if any(WEIGHT[b.type] >= SEED_WEIGHT for b in beats)
        ]
        return sorted(found, key=rank)

    def _cast(self, focal: str) -> list[dict]:
        """The focal NPC plus up to four others, ranked by the weight of moments they share with it."""
        shared: dict[str, int] = {}
        for beat in self.by_person[focal]:
            if beat.type in INTERACTIVE:
                for other in beat.people:
                    if other != focal:
                        shared[other] = shared.get(other, 0) + WEIGHT[beat.type]
        contacts = {other: self.finder.interactions[frozenset((focal, other))] for other in shared}
        chosen = sorted(shared, key=lambda o: (-shared[o], -contacts[o], o))[: MAX_CAST - 1]
        others = [{"npc_id": o, "role": "linked", "shared_weight": shared[o], "interactions_with_focal": contacts[o]} for o in chosen]
        return [{"npc_id": focal, "role": "focal", "shared_weight": None, "interactions_with_focal": None}, *others]

    def _pool(self, focal: str, cast: set[str]) -> list[Beat]:
        """The focal NPC's beats and everything causally connected to them that involves the cast."""
        chosen = {beat.key: beat for beat in self.by_person[focal]}
        queue = list(chosen.values())
        while queue:
            beat = queue.pop()
            linked = [self.finder.beats[key] for key, _ in beat.causes] + self.effects.get(beat.key, [])
            for other in linked:
                if other.key not in chosen and cast & set(other.people):
                    chosen[other.key] = other
                    queue.append(other)
        return sorted(chosen.values(), key=lambda b: (b.key[0], b.key[1:]))

    @staticmethod
    def _main_chain(pool: list[Beat], focal: str) -> list[Beat]:
        """The causal path with the greatest total weight that includes the focal NPC."""
        best: dict[tuple, tuple[int, bool, list[Beat]]] = {}
        # A cause can share its event with its effect, so order by dependency, not by sequence alone.
        pending, keys = list(pool), {b.key for b in pool}
        while pending:
            waiting = []
            for beat in pending:
                causes = [key for key, _ in beat.causes if key in keys]
                if any(key not in best for key in causes):
                    waiting.append(beat)
                    continue
                own = focal in beat.people
                options = [(WEIGHT[beat.type], own, [beat])]
                options += [(best[k][0] + WEIGHT[beat.type], best[k][1] or own, [*best[k][2], beat]) for k in causes]
                best[beat.key] = max(options, key=lambda o: (o[1], o[0], len(o[2]), [-b.seq for b in o[2]]))
            pending = waiting
        paths = [option for option in best.values() if option[1]]
        return max(paths, key=lambda o: (o[0], len(o[2]), [-b.seq for b in o[2]]))[2]

    def _build(self, focal: str) -> Candidate:
        cast = self._cast(focal)
        members = {person["npc_id"] for person in cast}
        chain = self._main_chain(self._pool(focal, members), focal)
        selected = {beat.key: beat for beat in chain}
        per_type: dict[str, int] = {}
        for beat in chain:
            per_type[beat.type] = per_type.get(beat.type, 0) + 1
        for beat in sorted(self.by_person[focal], key=lambda b: (-WEIGHT[b.type], b.seq)):
            if len(selected) >= MAX_BEATS:
                break
            if beat.key not in selected and per_type.get(beat.type, 0) < MAX_PER_TYPE:
                selected[beat.key] = beat
                per_type[beat.type] = per_type.get(beat.type, 0) + 1
        beats = sorted(selected.values(), key=lambda b: (b.key[0], b.key[1:]))
        scores, reasons = self._score(focal, members, beats, chain)
        return Candidate(focal, cast, beats, chain, scores, reasons)

    def _score(self, focal: str, cast: set[str], beats: list[Beat], chain: list[Beat]) -> tuple[dict, dict]:
        rarest = min(beats, key=lambda b: (self.share[b.type], b.key[0]))
        contests = [b for b in self.by_person[focal] if b.type == "LAST_UNIT_LOST" and set(b.people) <= cast]
        lowest, final = self.finder.lowest_health[focal], self.finder.health[focal]
        joined = any(b.type == "COMMUNITY_FORMED" for b in self.by_person[focal])
        if final == 0:
            consequence, why = 5, "vẫn kiệt sức khi run kết thúc"
        elif lowest == 0:
            consequence, why = 4, "từng kiệt sức rồi hồi phục"
        else:
            consequence = 3 if lowest < 50 else 2 if lowest < 80 else 1 if lowest < 100 or joined else 0
            why = f"máu thấp nhất {lowest}" + (", gia nhập một cộng đồng" if joined else "")
        ticks = [b.tick for b in beats]
        gap = max((b - a for a, b in zip(ticks, ticks[1:])), default=0) / TICKS_PER_DAY
        down = [n for n in sorted(cast) if self.finder.health[n] == 0]
        hurt = [n for n in sorted(cast) if 0 < self.finder.health[n] < 100]
        bonds = [
            n for n in sorted(cast - {focal})
            if min(self.finder.trust.get((focal, n), 0), self.finder.trust.get((n, focal), 0)) >= COMMUNITY_TRUST
        ]  # fmt: skip
        grouped = any(focal in group for group in self.groups)
        threads = (2 if down and len(down) < len(cast) else 0) + bool(hurt) + bool(bonds) + grouped
        scores = {
            "surprise": band(self.share[rarest.type], (0.05, 0.10, 0.20, 0.40, 0.70)),
            "conflict_of_interest": (0, 2, 3, 4, 4, 5)[min(len(contests), 5)],
            "consequence": consequence,
            "continuity": band(gap, (1, 2, 4, 7, 14)) if len(beats) >= 3 else 0,
            "causal_evidence": min(5, len(chain) - 1),
            "sequel_potential": min(5, threads),
        }
        reasons = {
            "surprise": f"{rarest.type} chỉ xảy ra với {self.share[rarest.type]:.0%} NPC trong run",
            "conflict_of_interest": f"{len(contests)} lần tranh phần tài nguyên cuối giữa các nhân vật trong nhóm",
            "consequence": why,
            "continuity": f"{len(beats)} mốc, khoảng trống dài nhất {gap:.1f} ngày",
            "causal_evidence": f"chuỗi chính có {len(chain) - 1} liên kết nhân quả được chứng minh",
            "sequel_potential": f"cuối run: kiệt sức {down or 'không'}, chưa hồi đủ máu {hurt or 'không'}, "
            f"còn liên kết với {bonds or 'không ai'}, thuộc cộng đồng: {'có' if grouped else 'không'}",
        }
        return scores, reasons


def rank(candidate: Candidate) -> tuple:
    return (-candidate.total, -candidate.scores["causal_evidence"], -candidate.scores["consequence"], candidate.focal)


def distinct(candidates: list[Candidate], limit: int) -> list[Candidate]:
    """Best first, skipping a candidate that shares half or more of its beats with one already chosen."""
    chosen: list[Candidate] = []
    for candidate in candidates:
        keys = {b.key for b in candidate.beats}
        if all(2 * len(keys & {b.key for b in other.beats}) < len(keys) for other in chosen):
            chosen.append(candidate)
        if len(chosen) == limit:
            break
    return chosen


def to_export(candidates: list[Candidate], limit: int) -> list[Candidate]:
    """The best distinct candidates for context, plus every qualified one, so that none is lost before the best are chosen."""
    context = {c.focal for c in distinct(candidates, limit)}
    return [c for c in candidates if c.focal in context or not c.failures]
