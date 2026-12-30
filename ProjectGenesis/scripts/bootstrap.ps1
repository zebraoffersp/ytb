# Creates .venv and installs locked dependencies. No admin, no global installs, no model download.
param([string]$Python)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $root '.venv\Scripts\python.exe'

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $Step (exit $LASTEXITCODE)"; exit 1 }
}

function Find-Python312 {
    # "py -0p" also lists non python.org builds, which "py -3.12" does not match.
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($line in (& py -0p)) {
            if ($line -match '3\.12(\.\d+)?\s.*?([A-Za-z]:\\.*python\.exe)\s*$') { return $Matches[2] }
        }
    }
    return $null
}

if (-not (Test-Path $venvPython)) {
    if (-not $Python) { $Python = Find-Python312 }
    if (-not $Python) { Write-Host 'BLOCKED: Python 3.12 not found. Pass -Python <path to python.exe>.'; exit 1 }
    Write-Host "Creating .venv from $Python"
    & $Python -m venv (Join-Path $root '.venv'); Assert-Exit 'create venv'
}
& $venvPython -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))"; Assert-Exit '.venv must be Python 3.12'
& $venvPython -m pip install --disable-pip-version-check --require-hashes -r (Join-Path $root 'backend\requirements.lock'); Assert-Exit 'backend dependencies'
& $venvPython -m pip install --disable-pip-version-check --no-deps -e (Join-Path $root 'backend'); Assert-Exit 'backend package'
$env:PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = '1'
& npm.cmd --prefix (Join-Path $root 'frontend') ci --no-fund; Assert-Exit 'frontend dependencies'
Write-Host 'BOOTSTRAP OK'
