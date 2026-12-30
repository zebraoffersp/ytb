"""EP001 from manifests against the approved files: every script file and every cut must be byte-identical.

    PYTHONPATH=backend python artifacts/evidence/VS4.1/compare_manifest.py <new folder>
"""
import json
import sys
from pathlib import Path

from cinema import bundle as bundling, cut as cutting, gate, shots_083, shots_083_polish, shots_083_v2
from episode.loader import load
from story import narrative

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE, FIXTURES = ROOT / "artifacts/evidence", ROOT / "backend/tests/fixtures/episodes"
VOICE = ROOT / "artifacts/vs3/voice/ep001_v2_darian/voice.json"
CASES = {  # manifest: (approved script files, frozen staging module, approved cuts made from that script with the recorded voice)
    ROOT / "production/episodes/EP001-resident-083/manifest.json": ("EP001-FINAL/story", shots_083_polish, ["EP001-POLISH/production/cut.json"]),
    FIXTURES / "ep001_v2_large.json": ("EP001-FINAL/story", shots_083_v2, ["EP001-FINAL/production/cut.json"]),
    FIXTURES / "ep001_v1.json": ("VS2/story", shots_083, []),
}


def main() -> int:
    out, failed, bundle = Path(sys.argv[1]), 0, None
    recorded = json.loads(VOICE.read_text(encoding="utf-8"))["sentences"]
    measured = [{k: v[f] for k, v in recorded.items()} for f in ("seconds", "starts")]

    def report(name: str, same: bool) -> None:
        nonlocal failed
        failed += not same
        print(f"{'IDENTICAL' if same else 'DIFFERENT'}  {name}")

    for path, (story, module, cuts) in CASES.items():
        episode = load(path)
        folder = out / path.stem
        narrative.write(episode.script, narrative.build(episode.script, episode.root), folder)
        for file in sorted(folder.iterdir()):
            report(f"{path.name}: {file.name} = {story}/{file.name}", file.read_bytes() == (EVIDENCE / story / file.name).read_bytes())
        bundle = bundle or bundling.export(episode.database, episode.run.run_id)
        approved = json.loads((EVIDENCE / story / "storyboard.json").read_text(encoding="utf-8"))
        # The archived silent cuts are older than the approved wording (V2) or than a rounding of 1e-14 s (V1), so the frozen module is the reference
        if module is not shots_083_polish:  # with its closing card and without a recording it is longer than two minutes
            silent = [gate.dump(cutting.build(approved, bundle, s)) for s in (episode.staging, module)]
            report(f"{path.name}: silent cut = {module.__name__}", silent[0] == silent[1])
        for name in cuts:
            text = gate.dump(cutting.build(approved, bundle, episode.staging, *measured))
            (folder / name.replace("/", "_")).write_text(text, encoding="utf-8", newline="\n")
            report(f"{path.name}: cut = {name}", text.encode() == (EVIDENCE / name).read_bytes())
    print(f"{failed} different")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
