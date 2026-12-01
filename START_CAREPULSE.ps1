$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $pythonPath)) {
  python -m venv .venv
}
try {
  $pythonVersion = & $pythonPath --version 2>&1
  if ($LASTEXITCODE -ne 0) { throw 'Python launcher returned an error.' }
} catch {
  throw 'The project .venv is stale or invalid. Install Python 3.12.10, then recreate .venv using the README setup steps.'
}
& $pythonPath -m pip install -r requirements.txt
if (-not (Test-Path 'data\raw\incident_management_process_enriched_event_log.zip')) {
  & $pythonPath scripts\download_uci_dataset.py
}
if (-not (Test-Path 'data\processed\incidents.csv')) {
  & $pythonPath -m src.data_preparation
}
Write-Host 'CarePulse is starting at http://127.0.0.1:8000. Stop with Ctrl+C.'
& $pythonPath -m uvicorn app.main:app --reload
