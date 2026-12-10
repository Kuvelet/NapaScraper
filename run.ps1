# Running this launcher starts live scraping using the preserved v4.0 source.
$ErrorActionPreference = 'Stop'
$napaPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $napaPython)) {
    throw 'Project environment missing. See docs/RECREATE.md.'
}
Push-Location $PSScriptRoot
try {
    & $napaPython (Join-Path $PSScriptRoot 'napa_scraper.py')
    if ($LASTEXITCODE -ne 0) { throw "NAPA scraper exited with code $LASTEXITCODE." }
} finally {
    Pop-Location
}
