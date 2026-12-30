"""Advisory numbers of ADR 0014 for the known pairs, next to the four numbers that decide. Read-only.

    PYTHONPATH=backend python artifacts/evidence/VS4.1/originality_pairs.py <story folder of TEST001>
"""
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path

from editorial import meaning, originality

ROOT = Path(__file__).resolve().parents[3]
read = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
v1, v2 = (read(ROOT / "artifacts/evidence" / f / "story/storyboard.json") for f in ("VS2", "EP001-FINAL"))
small = read(Path(sys.argv[1]) / "storyboard.json")
for name, (a, x), (b, y) in (("EP001 V2 / V1 (same episode)", (v2, "npc-083"), (v1, "npc-083")), ("TEST001 / EP001 V2 (other resident, run, resource)", (small, "npc-027"), (v2, "npc-083"))):
    mine, theirs = originality.events(a), originality.events(b)
    m = meaning.compare((a, x, None), (b, y, None), {})
    print(name)
    print("  deciding, unchanged: wording", round(originality._shared(originality.script(a), originality.script(b)), 3), "| order", round(SequenceMatcher(None, originality.beats(a), originality.beats(b), autojunk=False).ratio(), 3), "| events", round(len(mine & theirs) / min(len(mine), len(theirs)), 3))
    print("  advisory: semantic", m["semantic_similarity"], f"({len(m['shared_claims'])} shared of {m['claims']})", "| causal graph", m["causal_graph_similarity"], f"({m['causes_from']})")
    for c in m["shared_causes"]:
        print("    shared cause:", c)
