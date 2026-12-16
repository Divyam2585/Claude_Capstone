# Runs the Playwright suite (starts the jar on port 8081 with an in-memory DB). Requires scripts\build.ps1 first.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location "$root\tests"
try {
    if (-not (Test-Path node_modules)) {
        npm install
        npx playwright install chromium
    }
    npx playwright test
    if ($LASTEXITCODE -ne 0) { throw "Playwright tests failed" }
    Write-Host "HTML report: tests\playwright-report\index.html"
} finally {
    Pop-Location
}
