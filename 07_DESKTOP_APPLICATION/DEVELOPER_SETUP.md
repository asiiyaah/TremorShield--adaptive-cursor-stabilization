# Developer setup and operations

## Prerequisites

Use 64-bit Windows and 64-bit Python 3.12.10. VS Code or another editor is optional. The Windows prototype was
tested on the development laptop. Windows 10/11, mixed DPI, other devices,
remote sessions and clean-machine deployment need independent testing.
Install Git for Windows and Python 3.12.10 from their official sources.
PowerShell is used for the scripts. No administrator access is expected.
PyInstaller is included in the lock. Inno Setup is optional for future
installer work and is not needed to run or build the application.

## Clone and create the environment

From a directory where you keep projects, run the following. Main is the default handoff branch. Confirm your assigned branch with the
team before changing an existing checkout.

~~~powershell
git clone https://github.com/ryukkz/TremorShield.git
Set-Location TremorShield
git switch main
git status --short --branch
git rev-parse --show-toplevel
py -3.12 -c "import platform,struct; print(platform.python_version()); assert platform.python_version() == '3.12.10' and struct.calcsize('P') == 8"
py -3.12 -B -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-lock.txt
python -m pip check
python -c "import numpy,pandas,scipy,sklearn,joblib,PySide6; print(numpy.__version__,pandas.__version__,scipy.__version__,sklearn.__version__,joblib.__version__,PySide6.__version__)"
~~~

Create the environment only in a new checkout. Preserve an existing .venv
before changing it. Activation is optional. If PowerShell blocks activation,
use .\.venv\Scripts\python.exe for each Python command. The existing setup
script also creates or checks the environment and installs the lock.

~~~powershell
.\scripts\setup.ps1
.\.venv\Scripts\python.exe -m pip check
~~~

The lock is the reproducible repository-wide install. requirements.txt
includes requirements/all.txt, which groups base, ML, collector and desktop
dependencies. base.txt pins numerical packages, ml.txt adds training and
evaluation tools, collector.txt points to the backend requirements, and
desktop.txt adds Qt and PyInstaller. These groups are input specifications;
install the lock for consistent transitive versions. The lock includes
research and collector packages used by their workflows. Update pins only
after testing the model compatibility contract.

The verified core versions are Python 3.12.10, NumPy 2.5.3, SciPy 1.18.1,
pandas 3.0.5, scikit-learn 1.9.1, joblib 1.6.0, PySide6 Essentials 6.12.1
and PyInstaller 6.22.3.

## Optional local model

Basic stabilization works without a model. The approved prototype artifact
must be supplied separately by the model owner through a trusted channel.
There is no approved public download URL or automatic installation flow.
The filename is random_forest.joblib, size 221854034 bytes, SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8.
The local source path is 05_ML_MODELS/models/random_forest/random_forest.joblib.
The runtime requires the pinned Python and numerical library versions above,
the 46 ordered columns in 05_ML_MODELS/models/feature_columns.json and
ml_schema.json in the same directory. Only load the trusted approved file.
Joblib deserialization can execute code.

From the repository root, enter the path to the separately supplied file.
The following checks it before copying and refuses to overwrite an existing
destination. If the file is already installed, verify it with Get-FileHash.

~~~powershell
$source = Read-Host 'Full path to the approved random_forest.joblib'
$expected = '072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8'
if ((Get-Item -LiteralPath $source).Length -ne 221854034) { throw 'Size mismatch' }
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $expected) { throw 'Hash mismatch' }
$destination = '.\05_ML_MODELS\models\random_forest\random_forest.joblib'
if (Test-Path -LiteralPath $destination) { throw 'Destination already exists; inspect it first' }
New-Item -ItemType Directory -Force (Split-Path $destination) | Out-Null
Copy-Item -LiteralPath $source -Destination $destination
Get-FileHash -LiteralPath $destination -Algorithm SHA256
~~~

To verify loading and one synthetic feature prediction without cursor output,
use the existing packaging check after building. The backend verifies the
hash and contract before loading. A missing or corrupt model prevents ML
loading; independent stabilization remains available. The full evaluation
script scripts/validate_final_random_forest.py additionally requires the
exact authorized training/test files and run manifest plus the matching saved prediction CSV. Do not run it on
substitute data or load historical models.

## Launch and shutdown

~~~powershell
.\scripts\run_desktop.ps1
~~~

The dashboard and tray open with stabilization and experimental ML OFF.
For a supervised check, enable Balanced stabilization with ML off first.
Use ordinary movement and clicks. If control becomes unexpected, use
Emergency bypass immediately. Ctrl+Alt+S enables and Ctrl+Alt+D disables
stabilization. Enable experimental ML and restart stabilization to apply
it. Check the ML Assistance page for fresh, confirmed and fallback states.
Close the dashboard to the tray; use the tray Exit action to stop all workers.
Settings and logs are under %APPDATA%\TREMORSHIELD. No elevation is required.

## Portable tests

~~~powershell
.\scripts\run_portable_tests.ps1
~~~

This runs the root, Phase 06 and desktop unittest suites with the shared
interpreter. Native tests are opt-in and excluded from normal discovery.
Tests use mocks unless explicitly authorized for the local model. Do not
enable native cursor injection in automated tests. To run a focused suite

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -p test_live_context_integration.py
.\.venv\Scripts\python.exe -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER/tests
~~~

## Standalone Windows build

The build requires the approved local model and the locked environment.
It verifies the model before packaging and bundles the schema and runtime.

~~~powershell
.\scripts\build_desktop.ps1
$exe = '.\07_DESKTOP_APPLICATION\dist\standalone\TREMORSHIELD\TREMORSHIELD.exe'
Get-FileHash -LiteralPath $exe -Algorithm SHA256
$report = Join-Path (Get-Location) '07_DESKTOP_APPLICATION\build\model-check.json'
$p = Start-Process -FilePath $exe -ArgumentList @('--packaging-model-check', ('"' + $report + '"')) -Wait -PassThru
$p.ExitCode
Get-Content -LiteralPath $report
~~~

Keep the entire TREMORSHIELD directory together. The model check loads the
approved model and predicts a synthetic vector without mouse output.
The offscreen startup test is available with --packaging-smoke-test.
A clean Windows machine test remains necessary. The PyInstaller warning
for scipy.special._cdflib is recorded in the project audit. The existing
Inno Setup script is retained for future packaging work; an installer is
outside the current prototype handoff.

## Troubleshooting and safe development

- Wrong Python version — check py -3.12 --version and the interpreter in
  .venv. Create a fresh environment only after preserving the old one.
- Package conflicts — run pip check in the root environment and reinstall
  from the lock using official PyPI. Report the exact error and version.
- Qt startup failure — check PySide6 Essentials and the platform plugin
  installation. Use the complete standalone directory.
- Import errors — run from the repository root using the supplied scripts.
- Model rejected — verify its size, hash and exact dependencies. Keep ML
  off until the approved artifact is available.
- Native hook or output failure — bypass immediately, inspect
  %APPDATA%\TREMORSHIELD\logs\tremorshield.log, and avoid elevation or
  repeated hook installation as a workaround.
- Set TREMORSHIELD_DEV_DIAGNOSTICS to 1 in the current PowerShell session
  to expose developer diagnostics. Remove the variable after testing.

~~~powershell
$env:TREMORSHIELD_DEV_DIAGNOSTICS = '1'
.\scripts\run_desktop.ps1
Remove-Item Env:TREMORSHIELD_DEV_DIAGNOSTICS
~~~

Preserve existing Git changes. Review git status and git diff before
staging. Use separate output directories for research runs and never
commit participant data, logs, environments, builds or the approved
large model. Native testing should use a supervised session on unsaved
work-free screens with emergency bypass available.

## Fresh installation verification

The restricted retry encountered WinError 10013. With network access, the NumPy 2.5.3 Windows wheel download stalled and was interrupted. A fresh install remains unverified. Retry the pinned official PyPI installation above on a reliable network and run pip check. Do not change pins to work around the stall.

## Distribution roadmap

The planned TREMORSHIELD_Setup.exe wizard installs the core application with basic Adaptive Kalman stabilization. A separate optional ML component will support offline import of the approved model after integrity and compatibility checks. Online hosting, download progress and cancellation, updates, onboarding, uninstall and an official download website remain future work.


## Approved model distribution

The approved model identifier is `actual_final_windows_4model_actualFinalML`.
Install `random_forest.joblib` at
`05_ML_MODELS/models/random_forest/random_forest.joblib`. The file is
221854034 bytes (approximately 211.58 MiB). Its SHA-256 is
`072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8`.
Use the manual installation and checksum commands above. Obtain the artifact
from the model owner through a trusted channel. Joblib uses pickle and can
execute code when loaded. A matching hash alone does not establish trust.

The verified environment uses Python 3.12.10, scikit-learn 1.9.1,
NumPy 2.5.3, joblib 1.6.0, SciPy 1.18.1 and pandas 3.0.5. The model
requires the exact ordered 46 features in
`05_ML_MODELS/models/feature_columns.json` and the matching
`ml_schema.json`. The runtime validates the artifact and feature contract.
Without an available compatible model, basic stabilization remains available
and ML assistance falls back safely.

From the repository root, verify source model loading and one synthetic
46-feature prediction without starting mouse I/O

~~~powershell
$report = Join-Path $env:TEMP 'tremorshield-model-check.json'
.\.venv\Scripts\python.exe -B -c "import sys,runpy; sys.path[:0]=['07_DESKTOP_APPLICATION/src','06_ADAPTIVE_KALMAN_FILTER/src']; f=runpy.run_path('07_DESKTOP_APPLICATION/packaging/entrypoint.py'); raise SystemExit(f['packaging_model_check'](sys.argv[1]))" $report
if ($LASTEXITCODE -ne 0) { throw 'Model check failed' }
Get-Content -LiteralPath $report
~~~

For long-term distribution, consider a GitHub Releases asset with an
explicit version, published checksum and appropriate access controls after
approval of redistribution rights. Do not commit the binary to Git.
Privately shared cloud storage is a temporary alternative, with restricted
access and the checksum communicated through a trusted channel. No public
download URL is currently approved.

The intended installer distributes the core application separately from the
optional ML component. Future work includes offline import, optional online
download with progress and cancellation, integrity and compatibility checks,
and safe fallback when the model is absent. These features remain planned.


## Focused verification

Run these from the repository root after setup. The research suite has one
known KNN pipeline-order assertion failure. The full portable runner reports
that failure with a nonzero exit code. The feature test uses a synthetic
golden fixture included in the repository.

~~~powershell
$python = '.\.venv\Scripts\python.exe'
& $python -B -m unittest discover -s tests
& $python -B -m unittest discover -s 05_ML_MODELS/tests -p test_feature_extraction.py
& $python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER/tests
& $python -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests
~~~

For opt-in real-model checks, restore the trusted approved model first and
verify its checksum. These tests exercise inference with controlled inputs.
Keep native cursor injection disabled during automated testing.

~~~powershell
$env:TREMORSHIELD_TEST_LOCAL_RF = '1'
try {
    foreach ($pattern in @('test_inference_reliability.py', 'test_live_context_integration.py', 'test_local_rf_observation.py', 'test_runtime_reliability.py')) {
        & .\.venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -p $pattern
        if ($LASTEXITCODE -ne 0) { throw "Test failed: $pattern" }
    }
} finally {
    Remove-Item Env:TREMORSHIELD_TEST_LOCAL_RF -ErrorAction SilentlyContinue
}
~~~

Expected prior results were 157 filter tests, 153 desktop passes and four
opt-in skips, and 26 opt-in test passes. Results may change with code or
environment changes. Native behavior requires supervised manual testing.

## Git workflow

Check the working tree before switching branches. Preserve any uncommitted
work and coordinate with the team when the checkout has local changes.
From a clean checkout on main, update with a fast-forward only, then create
a feature branch with an agreed name.

~~~powershell
git status --short --branch
git switch main
git pull --ff-only origin main
git switch -c feature/your-task
~~~

After making changes and running relevant tests, review the diff and stage
only the intended files. Replace the example file with the actual path.

~~~powershell
git diff
git add -- path/to/changed-file
git diff --cached
git commit -m "Describe the change"
git push -u origin feature/your-task
~~~

Open a pull request targeting main on GitHub. Describe the change, test
results and remaining limitations. Keep datasets, models, logs, builds and
environments out of commits. Report issues with the commit, platform,
reproduction steps and sanitized logs. Historical privacy remediation is
separate from the current file tree. Coordinate changes to shared history
with the repository owner.
