$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    throw 'Run .\scripts\setup.ps1 first to create the shared root .venv.'
}

$desktopSource = Join-Path $repoRoot '07_DESKTOP_APPLICATION\src'
$filterSource = Join-Path $repoRoot '06_ADAPTIVE_KALMAN_FILTER\src'
$previousPythonPath = $env:PYTHONPATH
$separator = [System.IO.Path]::PathSeparator
try {
    $env:PYTHONPATH = @($desktopSource, $filterSource, $previousPythonPath) -join $separator
    & $python -B -m tremorshield_desktop
    if ($LASTEXITCODE -ne 0) { throw "TREMORSHIELD desktop exited with code $LASTEXITCODE." }
} finally {
    $env:PYTHONPATH = $previousPythonPath
}
