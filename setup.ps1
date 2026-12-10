# Explicitly running this helper installs packages and downloads Chromium.
param([switch]$Notebook, [string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
        & $Python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
    }
    $napaPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    $napaRequirements = if ($Notebook) { 'requirements-notebook.txt' } else { 'requirements.txt' }
    & $napaPython -m pip install -r $napaRequirements
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $napaPython -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Chromium installation failed.' }
    Write-Host 'Setup complete. Opening Jupyter does not execute the notebook.'
    Write-Host 'Run .\run.ps1 only when ready to start live scraping.'
} finally {
    Pop-Location
}
