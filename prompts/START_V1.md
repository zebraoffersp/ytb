> Record: this prompt started M0 on the bare specification. M0 is long done. For new work use prompts/NEXT_MILESTONE.md and the state table in AGENTS.md.

# Copy this prompt into Codex or Claude Code
You are the lead engineer for Project Genesis V1. Work in the current extracted repository. This is a spec-only handoff. Read README.md, AGENTS.md, CLAUDE.md, docs/01-ARCHITECTURE.md, docs/08-ROADMAP.md, docs/09-WINDOWS.md, spec/* and relevant repo-local skills. 
Implement M0 only now:
1. Inspect repo, git status, Windows tools and available runtimes; no admin, global installs, system settings changes or model downloads. Report anything missing and stop if blocked.
2. State the plan, proposed pinned dependency versions and file layout. Create Python package scaffold and tests, FastAPI/React/PixiJS dependency scaffolds, migration from spec/schema.sql, .gitignore and scripts as documented. Do not code simulation yet. Use fresh virtualenv and lock versions; no secret/API credentials.
3. Run tools/check_package.py, actual smoke tests, validate migration in temporary database, run frontend smoke/build if dependencies present. Record commands, statuses, logs and actual versions under artifacts/evidence/M0/.
4. Update README with real commands and differences, report PASS/FAIL/BLOCKED/SKIPPED explicitly. Do not claim unrun tests. If requirements conflict, write ADR and ask me before changing.
5. Stop after M0 summary and wait for my approval to implement M1. Never implement V2, video creation, uploads or paid API. Never generate fake simulation data to make a demo appear real.
Use AGENTS.md skill routing on every task. For later milestones apply prompts/NEXT_MILESTONE.md. All world simulation must be reproducible and auditable; real model inference is optional, default CPU/headless.
