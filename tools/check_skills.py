"""Contract of the repo-local skills. Standard library only; reads files, runs nothing.

    python tools/check_skills.py [--root <folder>]

STRUCTURE: skills/manifest.json, front matter, names, references, routing, ADR numbers and states. These are facts.
CONTENT: episode data, dates and repeated sentences inside the rules. These are patterns that a machine can find;
whether a rule is right, clear or complete still needs a person. Both must be empty for exit code 0.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ("AGENTS.md", "CLAUDE.md", "README.md")
STATES = {"implemented", "partly_implemented", "approved_not_implemented", "process"}  # process: work of a person, no code of its own
ADR_STATES = {"proposed", "approved", "partly_implemented", "implemented_and_verified"}
TOP = "docs|spec|skills|production|backend|frontend|tools|scripts|prompts|examples|artifacts/evidence"
SOURCE = (".py", ".ts", ".mjs", ".ps1")
OUTSIDE = {"venv", "pip", "pytest", "uvicorn"}  # python -m <package> that is not ours
SKIP = {"node_modules", "dist", "__pycache__", ".venv"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def front_matter(text: str) -> dict[str, str] | None:
    found = re.match(r"---\n(.*?)\n---\n", text, re.S)
    lines = [line.partition(": ") for line in found[1].splitlines()] if found else []
    return {k: v.strip().strip('"') for k, _, v in lines} if found and len({k for k, _, _ in lines}) == len(lines) else None


def missing_references(root: Path, text: str, sources: set[str], tests: set[str]) -> list[str]:
    """Paths, modules, ADR numbers, skills and test IDs that a text names and the repository does not have."""
    plain, found = text.replace("\\", "/"), []
    for path in set(re.findall(rf"(?<![\w/.-])(?:{TOP})/[\w./*-]*", plain)):
        path = path.rstrip(".")
        checkable = "." in path.rsplit("/", 1)[-1] or path.endswith("/") or re.fullmatch(r"skills/[\w-]+", path)
        after = plain[plain.index(path) + len(path):][:1]
        if checkable and after != "<" and "nnn" not in path and path != "frontend/dist/" and not (list(root.glob(path)) if "*" in path else (root / path).exists()):
            found.append(path)
    for name in set(re.findall(r"`(?:[\w-]+/)*([\w-]+(?:\.[a-z]+))[^`\s]*`", plain)):
        if name.endswith(SOURCE) and name not in sources:
            found.append(name)
    for module in set(re.findall(r"(?:python(?:\.exe)?|\bpython) -m ([\w.]+)", plain)):
        if module.split(".")[0] not in OUTSIDE and not (root / "backend" / (module.replace(".", "/") + ".py")).is_file():
            found.append(f"module {module}")
    found += [f"ADR {n}" for n in set(re.findall(r"\bADR (\d{4})", plain)) if not list((root / "docs/adr").glob(f"{n}-*.md"))]
    found += [f"test {t}" for t in set(re.findall(r"\bT\d\d\b", plain)) if t not in tests]
    return sorted(found)


def structure(root: Path) -> list[str]:
    problems = []
    skills = {p.parent.name: read(p) for p in sorted((root / "skills").glob("*/SKILL.md"))}
    problems += [f"skills/{p.name}: no SKILL.md" for p in (root / "skills").iterdir() if p.is_dir() and p.name not in skills]
    names, about = [], []
    for folder, text in skills.items():
        head = front_matter(text)
        if head is None or set(head) != {"name", "description"} or not all(head.values()):
            problems.append(f"{folder}: front matter needs exactly one name and one description")
            continue
        names.append(head["name"])
        about.append(head["description"])
        if head["name"] != folder:
            problems.append(f"{folder}: is named {head['name']}")
        if not 40 <= len(head["description"]) <= 300 or " when " not in f" {head['description'].lower()} " and " use " not in f" {head['description'].lower()} ":
            problems.append(f"{folder}: the description must say in 40 to 300 characters what it is and when to use it")
    problems += [f"name used twice: {n}" for n, k in Counter(names).items() if k > 1]
    problems += [f"description used twice: {n[:50]}" for n, k in Counter(about).items() if k > 1]

    # routing in AGENTS.md
    section = re.search(r"## Skill routing\n(.*?)(?=\n## |\Z)", read(root / "AGENTS.md"), re.S)
    routed = re.findall(r"^- ([\w-]+): ", section[1], re.M) if section else []
    problems += [f"AGENTS.md routes to {n} {k} times" for n, k in Counter(routed).items() if k > 1]
    problems += [f"AGENTS.md does not route to {n}" for n in sorted(set(skills) - set(routed))]
    problems += [f"AGENTS.md routes to {n}, which does not exist" for n in sorted(set(routed) - set(skills))]
    if "AGENTS.md" not in read(root / "CLAUDE.md"):
        problems.append("CLAUDE.md does not send the reader to AGENTS.md")

    # references
    sources = {p.name for part in ("backend", "frontend", "tools", "scripts") for p in (root / part).rglob("*") if p.suffix in SOURCE and not SKIP & set(p.parts)}
    tests = set(re.findall(r"\bT\d\d\b", read(root / "docs/07-QUALITY-BENCHMARK.md")))
    texts = {f"skills/{n}": t for n, t in skills.items()} | {n: read(root / n) for n in CONTRACTS}
    for name, text in texts.items():
        problems += [f"{name}: {m} does not exist" for m in missing_references(root, text, sources, tests)]

    # manifest
    if not (root / "skills/manifest.json").is_file():
        return [*problems, "skills/manifest.json does not exist"]
    manifest = json.loads(read(root / "skills/manifest.json"))
    if manifest.get("format") != "genesis-skill-manifest-v1" or manifest.get("count") != len(manifest["skills"]):
        problems.append("manifest: wrong format or count")
    problems += [f"manifest: {n} is missing" for n in sorted(set(skills) - set(manifest["skills"]))]
    problems += [f"manifest: {n} has no folder" for n in sorted(set(manifest["skills"]) - set(skills))]
    for name, entry in manifest["skills"].items():
        text = skills.get(name, "")
        if set(entry) != {"version", "state", "adrs", "code", "not_built"} or not re.fullmatch(r"\d+\.\d+", entry["version"]) or entry["state"] not in STATES:
            problems.append(f"manifest: {name} has wrong fields, version or state")
            continue
        problems += [f"manifest: {name}: {p} does not exist" for p in entry["code"] if not (root / p).exists()]
        if (entry["state"] in ("implemented", "partly_implemented")) != bool(entry["code"]):
            problems.append(f"manifest: {name} is {entry['state']}, which does not fit its list of code")
        if (entry["state"] in ("partly_implemented", "approved_not_implemented")) != bool(entry["not_built"]):
            problems.append(f"manifest: {name} is {entry['state']}, which does not fit its list of things not built")
        if entry["not_built"] and "not built" not in text.lower():
            problems.append(f"{name}: the text does not say what is not built")
        cited = set(re.findall(r"\b(\d{4})\b", " ".join(re.findall(r"\bADRs? \d{4}(?:(?:,| and| to) (?:ADR )?\d{4})*", text))))
        if cited != set(entry["adrs"]):
            problems.append(f"{name}: cites ADR {sorted(cited)}, the manifest lists {sorted(entry['adrs'])}")
    files = {p.name[:4]: p for p in (root / "docs/adr").glob("[0-9]*.md")}
    problems += [f"manifest: ADR {n} is missing or has no file" for n in sorted(set(files) ^ set(manifest["adrs"]))]
    for number, entry in manifest["adrs"].items():
        status = next((line for line in read(files[number]).splitlines() if line.startswith("Status:")), "") if number in files else ""
        if entry.get("state") not in ADR_STATES or not status:
            problems.append(f"ADR {number}: unknown state or no Status line")
        elif not re.search(r"accepted|approved by|approved in|criteria fixed", status.split(". ")[0]) and entry["state"] != "proposed":
            problems.append(f"ADR {number}: is {entry['state']} here, but its own status is not approved")
        elif entry["state"] == "implemented_and_verified" and not (root / entry.get("evidence", "")).is_file():
            problems.append(f"ADR {number}: is called verified without a report")
        elif entry["state"] != "implemented_and_verified" and not entry.get("note"):
            problems.append(f"ADR {number}: is {entry['state']}, and nothing says what is open")
    return problems


def content(root: Path) -> list[str]:
    """Only patterns. A line that starts with `Example` may name an episode; a date is fine beside `checked on` or `read on`."""
    problems, sentences = [], {}
    for path in sorted((root / "skills").glob("*/SKILL.md")):
        name = path.parent.name
        for line in read(path).splitlines():
            bare = line.lstrip("-*0123456789. ")
            if not bare.startswith(("Example", "**Example")):
                if found := re.search(r"npc-\d{3}\b|(?<![\w#.,-])0\d\d(?![\w.,-]*\d)|\bEP\d{3}\b|\bResident \d", line):
                    problems.append(f"{name}: data of one episode in a rule: {found[0]!r} in {line.strip()[:70]!r}")
            if re.search(r"\b20\d\d-\d\d-\d\d\b", line) and not re.search(r"(checked|read) on", line, re.I):
                problems.append(f"{name}: fixed date in a rule: {line.strip()[:70]!r}")
            for sentence in re.split(r"(?<=[.;]) ", bare):
                if len(sentence) >= 50:
                    sentences.setdefault(sentence, []).append(name)
    problems += [f"same sentence in {', '.join(n)}: {s[:60]!r}" for s, n in sentences.items() if len(n) > 1]
    for name in CONTRACTS:
        problems += [f"{name}: out of date: {m!r}" for m in re.findall(r"specification at handoff|spec-only handoff|not working code|ADR 0015 mới là đề xuất", read(root / name))]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    root, failed = parser.parse_args().root, 0
    for name, check in (("STRUCTURE", structure), ("CONTENT", content)):
        problems = check(root)
        failed += len(problems)
        print(f"{name} {'FAIL' if problems else 'PASS'}: {len(problems)} problems in {len(list((root / 'skills').glob('*/SKILL.md')))} skills")
        for problem in problems:
            print(f"  {problem}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
