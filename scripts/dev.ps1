# Starts the API in the background and the Vite UI in this window, both on loopback only.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$apiArgs = '-m uvicorn app.main:app --host 127.0.0.1 --port 8765 --workers 1 --app-dir backend'
$api = Start-Process -FilePath $python -ArgumentList $apiArgs -WorkingDirectory $root -NoNewWindow -PassThru
try {
    Start-Sleep -Seconds 2
    if ($api.HasExited) { Write-Host 'FAILED: API did not start (is port 8765 in use?)'; exit 1 }
    & npm.cmd --prefix (Join-Path $root 'frontend') run dev
    exit $LASTEXITCODE
}
finally {
    # The venv python.exe is a launcher with a child interpreter, so end the whole tree.
    if (-not $api.HasExited) { & taskkill.exe /PID $api.Id /T /F | Out-Null }
}
