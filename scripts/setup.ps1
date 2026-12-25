$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    $venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $venvPython)) {
        $localPython = Join-Path $repoRoot '.python-runtimes\cpython-3.12.10-windows-x86_64-none\python.exe'
        if (Test-Path $localPython) {
            $basePython = $localPython
            $baseArgs = @()
        } elseif (Get-Command py -ErrorAction SilentlyContinue) {
            $basePython = 'py'
            $baseArgs = @('-3.12')
        } else {
            $basePython = 'python'
            $baseArgs = @()
        }
        $version = & $basePython @baseArgs -c "import platform; print(platform.python_version())"
        if ($LASTEXITCODE -ne 0 -or $version -ne '3.12.10') {
            throw 'Python 3.12.10 is required. Install it from python.org or use a local uv-managed runtime.'
        }
        & $basePython @baseArgs -B -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the repository-root .venv.' }
    }

    $version = & $venvPython -c "import platform; print(platform.python_version())"
    if ($LASTEXITCODE -ne 0 -or $version -ne '3.12.10') {
        throw 'The existing .venv must use Python 3.12.10. Preserve it as a backup and recreate it with the required interpreter.'
    }
    & $venvPython -B -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-lock.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $venvPython -B -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'The shared environment has dependency conflicts.' }
} finally {
    Pop-Location
}
