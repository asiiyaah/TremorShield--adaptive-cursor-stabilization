$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    $venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $venvPython)) {
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if ($launcher) {
            & py -3.12 -B -m venv .venv
        } else {
            $python = Get-Command python -ErrorAction SilentlyContinue
            if (-not $python) {
                throw 'Python 3.12 is required. Install it or make py/python available on PATH.'
            }
            & python -B -m venv .venv
        }
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the repository-root .venv.' }
    }

    & $venvPython -B -m pip install -r requirements-lock.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $venvPython -B -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'The shared environment has dependency conflicts.' }
} finally {
    Pop-Location
}
