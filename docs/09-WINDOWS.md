# Windows native workflow
Prerequisites: Windows 10/11 x64, Python 3.12, Node LTS (version verified during M0), Git optional for initial inventory then recommended. PowerShell 5.1+; no admin required; choose local NTFS path, not synchronized drive. User likely has C:\AI and D:\AI\models but verify access rather than assume. Never change system execution policy.
## M0 inventory commands
```powershell
Set-Location C:\AI\Project-Genesis-V1
Get-Command py,python,node,npm.cmd,git -ErrorAction SilentlyContinue
py -3.12 --version
node --version
npm.cmd --version
git --version
Get-PSDrive -PSProvider FileSystem
py -3.12 tools\check_package.py
```
If Python launcher absent use verified python.exe. If missing dependency report and ask before installing. When initialized, agent creates backend/pyproject.toml, package-lock.json, and pinned Python requirements lock with hashes (where feasible); no auto-download model. Commands below are target interface to implement in M0, not currently available in ZIP.
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe -m genesis.cli run --config spec/config.default.json --ticks 720 --db data/pilot.db
.\.venv\Scripts\python.exe -m genesis.cli verify --db data/pilot.db --run-id <RUN_ID>
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --workers 1 --app-dir backend
# separate console:
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```
CLI prints actual run UUID and hashes. Implement genesis.cli run, verify, replay, export, benchmark and schema-check with documented --help. Use separate DB or explicit new run per experiment; never overwrite existing data. PowerShell launch scripts must stop on nonzero exit and avoid bypass global policy. README updated with tested actual commands.
## Local model
Only after M2, user enables optional local Qwen service. Confirm model path, quantization, runner, VRAM and context; no automatic model conversion. Config mode hybrid with loopback endpoint/model alias; secrets env if needed. Verify health with local test. Default rule-only must start even with no GPU/LLM. If VRAM pressure, reduce context/threads or disable model, not system power/driver tweaks.
