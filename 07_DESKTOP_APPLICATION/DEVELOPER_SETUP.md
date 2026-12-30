# Developer setup and operations

## Prerequisites

Mandatory for the Windows desktop workflow

- 64-bit Windows with PowerShell and Git for Windows. The prototype has been
  exercised on a development Windows laptop. Windows 10/11 and other device,
  DPI and multi-monitor configurations still need clean-machine validation.
- CPython 3.12.10 x64, with the Python launcher. Install from
  [python.org](https://www.python.org/downloads/release/python-31210/).
  Select the 64-bit installer and include the launcher and pip. Use
  [Git for Windows](https://git-scm.com/download/win) for Git.
- Internet access to GitHub and official PyPI for a fresh installation.
  No administrator privileges or participant data are needed for normal use.

Recommended, optional tools are [VS Code](https://code.visualstudio.com/),
the Microsoft Python and Pylance extensions, and the PowerShell extension.
In VS Code use Extensions to install them. Inno Setup is optional and needed
only for the installer script. Native hook testing requires an interactive
Windows desktop. Other platforms are not supported for native cursor I/O.

## Clone and select a development branch

Open PowerShell in a directory where you keep projects. These commands assume
a new checkout. Use your assigned branch name if the team provides one.

~~~powershell
git --version
py -3.12 --version
git clone https://github.com/ryukkz/TremorShield.git
Set-Location TremorShield
git switch main
git pull --ff-only origin main
git status --short --branch
git switch -c feature/your-task
~~~

For an existing checkout, inspect and preserve local changes before switching
branches. Do not use a reset to discard work. All commands below run from the
repository root unless stated otherwise.

## Create and select the Python environment

Check the exact interpreter and architecture first.

~~~powershell
py -3.12 -c "import platform,struct; print(platform.python_version()); assert platform.python_version() == '3.12.10' and struct.calcsize('P') == 8"
~~~

For a new checkout, use the setup script to create .venv and install the lock.
It checks the Python version, installs binary wheels from official PyPI and
runs pip check. Do not run it over an environment you need to preserve.

~~~powershell
.\scripts\setup.ps1
.\.venv\Scripts\Activate.ps1
python -m pip check
python -c "import numpy,pandas,scipy,sklearn,joblib,PySide6; print(numpy.__version__,pandas.__version__,scipy.__version__,sklearn.__version__,joblib.__version__,PySide6.__version__)"
~~~

Alternatively, to create and install manually in a new checkout

~~~powershell
py -3.12 -B -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip --version
python -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements-lock.txt
python -m pip check
deactivate
~~~

Activation is optional when invoking .\.venv\Scripts\python.exe directly.
If activation is blocked by policy, use that executable. Where permitted by
your organization, a session-only alternative is
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned.
Do not change machine-wide policy. In VS Code open the repository folder,
run **Python: Select Interpreter**, and select
.venv\Scripts\python.exe. Reopen the terminal and check
python -c "import sys; print(sys.executable)".

## Dependency files

Install requirements-lock.txt for the shared desktop, collector, research,
testing and packaging environment. requirements.txt includes
requirements/all.txt, which groups base, ml, collector and desktop inputs.
The numbered module requirements and 05_ML_MODELS/requirements-runtime.txt
are narrower specifications, not replacements for the desktop lock.
requirements/desktop-environment-before.txt is a historical snapshot.
The lock pins Python-compatible packages including NumPy 2.5.3, SciPy 1.18.1,
pandas 3.0.5, scikit-learn 1.9.1, joblib 1.6.0, PySide6 Essentials 6.12.1
and PyInstaller 6.22.3. Keep model compatibility and the lock aligned when
proposing changes. The repository ignores .venv and other local environments.

## Optional local model

Basic stabilization works without a model. The approved prototype artifact
must be supplied separately by the model owner through a trusted channel.
There is no approved public download URL or automatic installation flow.
The filename is random_forest.joblib, size 221854034 bytes, SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8.
The local source path is 05_ML_MODELS/models/random_forest/random_forest.joblib.
The runtime requires the pinned Python and numerical library versions above,
the 46 ordered columns in 05_ML_MODELS/models/feature_columns.json and
ml_schema.json in the same directory. Training metadata is recorded in
05_ML_MODELS/models/training_metadata.json. Only load the trusted approved file.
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
use the source model check below. The backend verifies the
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
To inspect the latest log in PowerShell

~~~powershell
Get-Content -LiteralPath (Join-Path $env:APPDATA 'TREMORSHIELD\logs\tremorshield.log') -Tail 80
~~~

Review logs for private input before sharing. If the app still runs after
closing the window, use the tray icon and choose Exit.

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
Run the packaged startup smoke check without enabling mouse output

~~~powershell
$p = Start-Process -FilePath $exe -ArgumentList "--packaging-smoke-test" -Wait -PassThru
$p.ExitCode
~~~

Exit code 0 indicates the safe startup check passed. The optional Inno Setup
prototype can be built after the standalone build with
.\scripts\build_installer.ps1. Install ISCC.exe or set
INNO_SETUP_COMPILER to its full path first.
A clean Windows machine test remains necessary. The PyInstaller warning
for scipy.special._cdflib is recorded in the project audit. The existing
Inno Setup script is retained for future packaging work; an installer is
outside the current prototype handoff.

## Troubleshooting and safe development

- Python not recognized — install the x64 launcher from python.org, reopen
  PowerShell and run py -0p and Get-Command python to inspect interpreters.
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


## Verify the approved model without mouse output

The identifier is actual_final_windows_4model_actualFinalML. After verifying
the trusted artifact and restoring it as described above, run the source check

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

On GitHub open the repository, select the pushed branch and choose Compare
& pull request. Set the base to main and the compare branch to your feature
branch. Describe the change, test
results and remaining limitations. Keep datasets, models, logs, builds and
environments out of commits. Report issues with the commit, platform,
reproduction steps and sanitized logs. Historical privacy remediation is
separate from the current file tree. Coordinate changes to shared history
with the repository owner.

## Collector and research workflows

The collector is a separate local FastAPI service. From the repository root,
start it in one terminal and open http://127.0.0.1:8000/ in a browser

~~~powershell
.\.venv\Scripts\python.exe -B -m uvicorn main:app --app-dir 01_DATA_COLLECTION/backend --host 127.0.0.1 --port 8000
~~~

Stop it with Ctrl+C. Collection creates local data. Obtain consent and
authorization before collecting or sharing participant information. See the
module README and the private data manifest for collection and storage rules.

Research scripts require authorized inputs and may write large outputs. Inspect
their options first. These help commands do not train or generate data

~~~powershell
.\.venv\Scripts\python.exe -B 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py --help
.\.venv\Scripts\python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py --help
.\.venv\Scripts\python.exe -B 05_ML_MODELS/scripts/train_models.py --help
.\.venv\Scripts\python.exe -B 05_ML_MODELS/scripts/evaluate_models.py --help
~~~

For an authorized cleaned input with timestamps in seconds, generation can be
run with an explicit new output directory. Verify the unit against the input
manifest first. The example uses a private location outside the checkout

~~~powershell
$inputFile = Read-Host 'Full path to authorized cleaned CSV'
$out = Join-Path $env:LOCALAPPDATA ('TremorShieldResearch\generation-' + (Get-Date -Format yyyyMMdd-HHmmss))
.\.venv\Scripts\python.exe -B 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py --input $inputFile --timestamp-unit seconds --outdir $out
~~~

Validation requires the corresponding train, test and metadata CSVs. Use
--train, --test, --metadata and --outdir with authorized paths. Training
requires a matching generation directory. Evaluation requires its matching
run directory and generation directory. Follow the module documentation and
record provenance; never overwrite a previous research run.

For an authorized new validation or training run, supply the matching paths.
These commands can consume significant CPU, memory and disk. They are not
part of ordinary desktop setup.

~~~powershell
$train = Read-Host 'Full path to generated train_combined.csv'
$test = Read-Host 'Full path to generated test_combined.csv'
$metadata = Read-Host 'Full path to generated tremor_metadata.csv'
$base = Join-Path $env:LOCALAPPDATA ('TremorShieldResearch\run-' + (Get-Date -Format yyyyMMdd-HHmmss))
.\.venv\Scripts\python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py --train $train --test $test --metadata $metadata --outdir (Join-Path $base 'validation')
$generation = Read-Host 'Full path to the matching generation directory'
.\.venv\Scripts\python.exe -B 05_ML_MODELS/scripts/train_models.py --generation-dir $generation --output-root (Join-Path $base 'training')
$run = Read-Host 'Full path to the resulting training run directory'
.\.venv\Scripts\python.exe -B 05_ML_MODELS/scripts/evaluate_models.py --run-dir $run --generation-dir $generation --output-dir (Join-Path $base 'evaluation')
~~~

The cleaning entry point 02_DATA_CLEANING/scripts/final_clean.py uses
configured repository data paths and writes combined output. Review its
paths and preserve existing results before running it on authorized inputs.

## Verification scope

The paths, options and script behavior in this guide were reviewed against
the current source. Prior development-machine checks are recorded in the
handover and audit. Fresh-machine dependency installation, collector launch,
native interaction and standalone deployment still require independent
validation. A prior clean install was interrupted by network access; retry
with the pinned versions on a reliable connection. Do not substitute packages
to make installation appear successful.
