# Real renders behind P1-2 and P1-4. Run from the repository root. Writes only new folders below artifacts/vs4/remediation.
set -e
PY=".venv/Scripts/python.exe -X utf8"; OUT=artifacts/vs4/remediation; mkdir -p $OUT; OK=artifacts/vs3/ep001-v2-polish
npm.cmd --prefix frontend run build > $OUT/build.txt 2>&1
echo "== exact render of frames 1500-1560 of the approved EP001 data, one and two workers"
for n in 1 2; do (cd frontend; GENESIS_REPLAY_DIR="$(cd ../$OK/work && pwd -W)" node scripts/render.mjs --out ../$OUT/exact-$n --video --frames 1500-1560 --workers $n --port 5196); done
$PY - <<'P'
import json
rows = lambda p: [json.loads(x)["png_sha256"] for x in open(p, encoding="utf-8")]
a, b = (rows(f"artifacts/vs4/remediation/exact-{n}/frames.ndjson") for n in (1, 2))
c = rows("artifacts/vs3/ep001-v2-polish/work/a/frames.ndjson")[1500:1560]
print(len(a), "frames; one worker = two workers:", a == b, "; = approved video:", a == c)
assert a == b == c and len(a) == 60
P
echo "== produce with one worker and a second render (TEST001, silent, graphics card)"
$PY -m cinema.produce --manifest backend/tests/fixtures/episodes/test001_p30.json --storyboard artifacts/vs4/test001-draft/storyboard.json --out $OUT/test001-one-worker --workers 1 --check-again --draft || echo "exit $?"
echo "== EP001 with its recorded voice under the old file name (graphics card)"
$PY -m cinema.produce --manifest production/episodes/EP001-resident-083/manifest.json --storyboard artifacts/evidence/EP001-FINAL/story/storyboard.json --voice artifacts/vs3/voice/ep001_v2_darian --out $OUT/ep001-draft --name civilization_zero_pilot_final.mp4 --draft || echo "exit $?"
$PY - <<'P'
import json
from pathlib import Path
from cinema.bundle import sha256
old, new = Path("artifacts/vs3/ep001-v2-polish"), Path("artifacts/vs4/remediation/ep001-draft")
for n in ("work/cut.json", "work/replay.json", "storyboard.json", "subtitles_en.srt", "voice_config.json", "evidence_mapping.json", "narration.wav", "ambience.wav", "bed.wav", "effects.wav", "ambience_ducked.wav"):
    print("IDENTICAL" if sha256(old / n) == sha256(new / n) else "DIFFERENT", n)
a, b = ([json.loads(x) for x in (f / "work/a/frames.ndjson").read_text(encoding="utf-8").splitlines()] for f in (old, new))
strip = lambda r: {k: v for k, v in r.items() if not k.startswith("png")}
print("IDENTICAL" if list(map(strip, a)) == list(map(strip, b)) else "DIFFERENT", "everything reported as visible,", len(b), "frames")
print("final:", (new / "civilization_zero_pilot_final.mp4").is_file(), "; approved file still", sha256(old / "civilization_zero_pilot_final.mp4"))
m = json.loads((new / "replay_manifest.json").read_text(encoding="utf-8")); print("sources", len(m["sources"]), "version", m["sources_version"])
P
