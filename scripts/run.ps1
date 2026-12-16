# Runs the packaged app locally on http://localhost:8080 (data persisted in todo-app/data)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$jar = Get-ChildItem "$root\todo-app\target\todo-app-*.jar" | Select-Object -First 1
if (-not $jar) { throw "Jar not found. Run scripts\build.ps1 first." }
Push-Location "$root\todo-app"
try {
    java -jar $jar.FullName
} finally {
    Pop-Location
}
