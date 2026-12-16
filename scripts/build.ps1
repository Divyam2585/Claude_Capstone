# Builds and tests the app, producing todo-app/target/todo-app-0.0.1-SNAPSHOT.jar
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location "$root\todo-app"
try {
    cmd /c ".\mvnw.cmd -B package"
    if ($LASTEXITCODE -ne 0) { throw "Maven build failed" }
    Get-Item target\todo-app-*.jar | Select-Object Name, Length
} finally {
    Pop-Location
}
