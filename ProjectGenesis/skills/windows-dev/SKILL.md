---
name: windows-dev
description: "Scaffold Windows development, pinned dependencies and local launch/test scripts. Use when setting up a machine, running commands or chasing a failure that only Windows shows."
---

# windows-dev
Read docs/09-WINDOWS.md and the tested commands in README.md before editing; AGENTS.md is binding. Where they differ, README.md is what works.

## Procedure
1. Inspect actual tools before setup; do not use administrator or change system settings.
2. Create isolated venv and locked dependencies; ask before missing tools or model download.
3. Keep paths Windows-friendly and commands exit-aware; bind only to loopback.
4. Run `tools/check_package.py`, `python -m genesis.cli schema-check` and the smoke tests; record versions and commands.
5. Never change the Python environment or the PowerShell execution policy on your own.

## Seen on this kind of machine
| What happens | What to do |
|---|---|
| `.ps1` files are blocked by policy | run the commands of README.md directly; `npm.cmd`, not `npm` |
| `py -3.12` does not find a Python that python.org did not install | `py -0p`, then the tag it lists |
| `.venv` stops working on another machine or in a sandbox | `.venv\pyvenv.cfg` names the Python it was made from, by full path. If that is gone, make a new `.venv` with the commands of README.md from any Python 3.12 x64; do not edit the file |
| Vietnamese text breaks in console or files | `python -X utf8`, and `encoding="utf-8"` with every read and write |
| SQLite removes `-shm` and `-wal` while another process lists or sizes files | treat a vanished file as normal; count only `.db` |
| A copied database that is still open lacks its last writes | `python -m genesis.cli backup`, or check that the `-wal` is empty |
| `/tmp` in Git Bash is not a path for Python or Node | full drive paths, passed as arguments |
| Ports 8765 and 5173 are taken | find the owner; stop only what you started |
| Building the frontend during an exact render changes what is rendered | one at a time |

## Exit gate
M0 smoke; build when M4 is worked on.
