$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repoRoot '.venv\Scripts\python.exe'
$spec = Join-Path $repoRoot '07_DESKTOP_APPLICATION\packaging\TREMORSHIELD.spec'
$dist = Join-Path $repoRoot '07_DESKTOP_APPLICATION\dist\standalone'
$work = Join-Path $repoRoot '07_DESKTOP_APPLICATION\build\standalone'

if (-not (Test-Path -LiteralPath $python)) {
    throw 'The shared root .venv is missing. Run .\scripts\setup.ps1 first.'
}
& $python -m PyInstaller --noconfirm --distpath $dist --workpath $work $spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
}
$executable = Join-Path $dist 'TREMORSHIELD\TREMORSHIELD.exe'
if (-not (Test-Path -LiteralPath $executable)) {
    throw "PyInstaller reported success but did not create $executable."
}
Write-Output "Built $executable"
