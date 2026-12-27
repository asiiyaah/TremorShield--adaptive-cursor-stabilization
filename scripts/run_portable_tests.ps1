$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    throw 'Run .\scripts\setup.ps1 first to create the shared root .venv.'
}

Push-Location $repoRoot
try {
    $failedPaths = @()
    foreach ($testPath in @('tests', '06_ADAPTIVE_KALMAN_FILTER/tests', '07_DESKTOP_APPLICATION/tests')) {
        & $python -B -m unittest discover -s $testPath -v
        if ($LASTEXITCODE -ne 0) { $failedPaths += $testPath }
    }
    if ($failedPaths.Count -gt 0) {
        throw "Portable test suites failed: $($failedPaths -join ', ')."
    }
} finally {
    Pop-Location
}
