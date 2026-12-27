$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $repoRoot '07_DESKTOP_APPLICATION\dist\standalone\TREMORSHIELD\TREMORSHIELD.exe'
$script = Join-Path $repoRoot '07_DESKTOP_APPLICATION\packaging\TREMORSHIELD.iss'
$output = Join-Path $repoRoot '07_DESKTOP_APPLICATION\packaging\output'

if (-not (Test-Path -LiteralPath $exe)) {
    throw 'The desktop executable is missing. Run .\scripts\build_desktop.ps1 first.'
}
$compiler = $env:INNO_SETUP_COMPILER
if (-not $compiler) {
    $command = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($command) { $compiler = $command.Source }
}
if (-not $compiler) {
    $candidates = @(
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    )
    $compiler = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $compiler -or -not (Test-Path -LiteralPath $compiler)) {
    throw 'Inno Setup ISCC.exe is not installed. Install Inno Setup 7 or set INNO_SETUP_COMPILER.'
}
New-Item -ItemType Directory -Force -Path $output | Out-Null
& $compiler /Qp $script
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE." }
$installer = Join-Path $output 'TREMORSHIELD-Setup.exe'
if (-not (Test-Path -LiteralPath $installer)) { throw "Installer was not created: $installer" }
Write-Output "Built $installer"
