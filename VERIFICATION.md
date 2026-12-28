# Windows verification

See [v5 verification](docs/version-5.md) and the [v4.1.1 desktop review](DESKTOP_AUDIT.md). The following section records historical builds.

# Smart Battery Optimizer Pro 4.1.0

## Refreshed Windows build

The refreshed packages use [8570bab](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/commit/8570baba1a7c0c038426baa3c6d440ac16695772). The [CI run](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/runs/51982755136) passed lint, type checks, Windows tests on Python 3.11 and 3.14, Windows packaging, and the Docker build. The table below documents the original verification.

The refreshed local run passed 98 tests in 23.89 seconds. The standalone app started offscreen. A disposable Windows installation used the original v4.1.0 installer followed by the new installer. Both payloads matched their respective standalone SHA-256 digests. The updated installation started offscreen and uninstalled successfully. See the [README](README.md#verify-your-download) for the updated hashes.

## Original Windows build

Use either the standalone executable or the per-user installer in `release/4.1.0/`. Existing build outputs were retained. Both new files are unsigned. Compare the SHA-256 values in `SHA256SUMS.txt` to verify file integrity. The checksums do not authenticate a publisher.

## Verification checklist

| Phase | Evidence | Result |
| --- | --- | --- |
| P0 and P1 | Windows regression suite including persistence, configuration, monitoring, optimization, UI and API contracts | 92 passed |
| P2 | Shared version, keyboard switches, diagnostics, settings recovery and layout changes | 94 passed |
| P3 | Database upgrade, discharge windows, forecast evaluation, health history and API integration | 96 passed |
| Final | Added recovery and empty trends preview UI tests | 98 passed in 36.63 seconds |
| Packaging | PyInstaller 6.22.3 and Inno Setup 6.7.3 on Windows 11 | Standalone and installed offscreen startup exited successfully |
| Installer | Silent per-user installation into a fresh test directory, same-version reinstall and removal | Installed SHA-256 matched after both installs. Uninstaller exited successfully and removed the test executable |
| Container | Python 3.11 Linux image, no published ports | Health returned 200 and missing history returned 503. Populated history and insights exercised with the API test client |

The tests used Python 3.14.6, an isolated user profile and offscreen Qt. Coverage was 58% for `src`, `ui`, `optimizer`, `battery_health` and `analytics_ml`. Ruff and Black passed for src and tests. Mypy passed for src with missing imports ignored and default handling of untyped functions. Repository-wide critical Ruff checks and git diff whitespace checks passed. The full Ruff run still reported 169 findings outside src and tests, including 112 unused imports. Optional integrations and legacy modules were retained for compatibility.

## Using the improvements

- Under Reports & Export, Save diagnostics writes the app version, OS family and release, Python version and history count. The export excludes file paths, process names, logs and individual readings.
- Advanced settings can restore the previous saved configuration. Recovery validates the backup and preserves the replaced configuration as the next backup.
- Tab to a toggle and press Space to switch it. The main window uses the available screen area on startup.
- Battery trends uses up to 5,000 recent records. It groups uninterrupted discharge into intervals of at least 15 minutes, breaking on AC power, percentage increases, plan changes or gaps over ten minutes. Windows plan names are sampled periodically and can miss short changes. Older records without a plan contribute only to the overall estimate.
- The forecast uses the median of up to 20 prior intervals after at least four observations. Each subsequent interval is scored against the estimate from earlier intervals. This is a historical evaluation. Real-world accuracy over extended use remains unmeasured. Plan averages are observational and depend on workload.
- Health change compares the oldest and newest of up to 365 metrics spanning at least 30 days with matching design capacity. Replacing a battery with one of identical capacity can affect this comparison.
- The optional API exposes the same analysis at `GET /api/v1/insights`. Configure BATTERY_DATA_DIR for the history database. The desktop works independently of the API.

## Hardware and remaining validation

Windows and the app both reported 88% charge and 8,072 seconds remaining during a live sample. The capacity values produced 74.9% health. Same-level audio control and termination of a disposable loopback process passed. No live power-plan changes were made. Brightness and CPU temperature could not be verified through the available hardware interfaces. OEM charging controls, signed automatic distribution, enterprise policy enforcement, long-duration battery trials, visible wizard interactions and upgrades from versions before 4.1.0 remain unverified or deferred. No signing certificate or trusted release feed was configured. The standalone smoke test took about 13.4 seconds including one-file extraction, initialization and shutdown in a single run.

## Rebuild

From the repository root in PowerShell with the project dependencies, PyInstaller and Inno Setup installed, run the following. Use the supplied spec to include version metadata and Qt components.

```powershell
$version = (Get-Content version.json -Raw | ConvertFrom-Json).version
$out = "$PWD\release\$version"
python -m pytest -q tests
python -m PyInstaller --noconfirm --distpath $out --workpath .venv\work SmartBatteryOptimizer.spec
ISCC.exe "/DMyAppVersion=$version" "/DAppSource=$out\SmartBatteryOptimizer.exe" "/O$out" setup.iss
Get-ChildItem "$out\*.exe" | Get-FileHash -Algorithm SHA256
```
