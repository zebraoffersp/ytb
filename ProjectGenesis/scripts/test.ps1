# Runs every implemented check and stops at the first failure.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$frontend = Join-Path $root 'frontend'

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $Step (exit $LASTEXITCODE)"; exit 1 }
}

& $python (Join-Path $root 'tools\check_package.py'); Assert-Exit 'package check'
& $python -m genesis.cli schema-check; Assert-Exit 'schema check'
& $python -m pytest (Join-Path $root 'backend\tests') -q; Assert-Exit 'pytest'
& npm.cmd --prefix $frontend run build; Assert-Exit 'frontend build'
& npm.cmd --prefix $frontend run smoke; Assert-Exit 'frontend smoke'
Write-Host 'ALL CHECKS PASSED'
