<p align="center"><img src="app_icon.png" width="88" alt=""></p>

# Smart Battery Optimizer Pro

Monitor battery health, compare Windows power plans, and see how quickly your laptop discharges during everyday use. The desktop app stores readings locally and works without the optional API.

[![CI](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Shaqran92/Smart-Battery-Optimizer-Pro)](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/latest)

## Windows downloads · v5.0.0

Choose one executable for 64-bit Windows 10 or 11. Both include Python and Qt.

| Download | When to use it |
| --- | --- |
| [Windows installer](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v5.0.0/SmartBatteryOptimizer_Setup_v5.0.0.exe) | Install the app with an uninstaller and optional shortcuts. |
| [Standalone executable](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v5.0.0/SmartBatteryOptimizer.exe) | Run the app directly. Settings and history still use your Windows profile. |
| [SHA256SUMS.txt](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v5.0.0/SHA256SUMS.txt) | Check either download before opening it. |

**Upgrading from an earlier version?** Exit the app, including its notification area icon. Back up `%USERPROFILE%\.battery_optimizer` before the first v5 launch, which updates the history database. Run the installer or replace the standalone executable. Use the checksum file from the same release as your download.

### Verify your download

Save the executable and `SHA256SUMS.txt` in the same folder. Open PowerShell there and run the following, changing the filename if you chose the standalone app.

```powershell
$file = "SmartBatteryOptimizer_Setup_v5.0.0.exe"
$hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
if ((Get-Content .\SHA256SUMS.txt) -notcontains "$hash  $file") {
    throw "Checksum mismatch. Check the filename and release before continuing."
}
"Verified $file"
```

| Windows v5.0.0 file | SHA-256 |
| --- | --- |
| Installer | `5C71D96797C0F1DD8BA24C11FFADC5A04789D12F237ACA87DFCD16F5DDCF7F5A` |
| Standalone | `FDB6BA31A51FB8BC747F81C45A1E43F4DC88153BB18551FD528DA7E9C6B15EF1` |

The executables are unsigned. Matching checksums confirm file integrity. They do not authenticate a publisher.

## What’s new in 5.0.0

Open **Battery studio** or press **Ctrl+K** to find a page. The new workspace combines discharge sessions, power-plan comparisons, a health passport, settings recovery, live app resource use and storage controls. [See the v5 guide and verification status](docs/version-5.md).

- The 17 pages use text navigation. **F5** requests a fresh battery sample. New profiles refresh live readings every three seconds and sample the battery every 30 seconds. Existing intervals are preserved.
- The app checks GitHub for stable releases every six hours by default. Use **Help → Check for updates** at any time or turn off background checks in **Settings → General**. Downloading an installer requires confirmation. After SHA256 verification, the app opens its folder for manual installation.
- Each session needs 15 minutes on one power plan without charging or long gaps. Select 7, 30, 90 or 365 days and export your results as JSON.
- **Analytics** keeps the sensor timestamp for each battery reading. Pause, zoom with **Ctrl + wheel**, pan with **Shift + wheel** and press **Home** to reset. Export the visible chart data as CSV.
- **Power Plans** offers a 15-minute trial. Keep the app running for automatic restoration. After an interrupted trial check **Battery studio → Changes** and restore manually.
- Set `SBOP_MONITOR_ONLY=1` before launch for a monitoring-only session. This setting is an application preference, not an administrative security boundary.

## Using the app

| Goal | Where to start |
| --- | --- |
| Check charge and estimated runtime | Open **Overview** with **Ctrl+1**. Windows may need time to calculate an estimate after unplugging. |
| Check battery wear | Open **Battery Health** with **Ctrl+3**. Capacity and cycle data depend on what your device reports. |
| Change power settings | Open **Profiles** with **Ctrl+4**. Review the selected actions before applying a profile. |
| Compare power plans | Open **Reports → Battery trends**. Compare similar workloads and screen brightness. |
| Save a report | Use **Reports** for weekly summaries, JSON or CSV exports, and diagnostics. |
| Undo a settings change | Press **Ctrl+,** and choose **Advanced → Restore previous settings**. |

### How to read battery trends

An estimated drain of 12 percentage points per hour means a battery starting at 80% would reach about 68% after an hour under similar conditions.

- **Forecast** uses the median of up to 20 recent discharge intervals. It appears after four intervals of at least 15 minutes each. Charging, rising charge levels, plan changes, and sampling gaps over ten minutes interrupt an interval.
- **Forecast error** averages the absolute difference between earlier predictions and later readings. Lower values indicate closer estimates.
- **Plan comparison** shows plans with at least four qualifying intervals each. Workload changes can influence the results.
- **Health change** needs readings spanning at least 30 days with the same design capacity. A battery replacement can affect this comparison.

## Data and troubleshooting

The app keeps settings and history under `%USERPROFILE%\.battery_optimizer`. Close the app before backing up this folder. It includes `config.json`, `backups\previous.json` when available, and `battery_data.db`.

For a support request, choose **Reports → Save diagnostics**. The JSON file includes OS, Python and app versions plus the history sample count. The file also includes aggregate sample timing statistics. Review it before sharing. Missing temperature, brightness or health readings may reflect hardware or driver limitations.

## Run from source

The Windows CI suite runs on Python 3.11 and 3.14. From PowerShell with Git and Python installed, run these commands.

```powershell
git clone https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro.git
Set-Location Smart-Battery-Optimizer-Pro
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Test and package

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m ruff check src tests
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest -q tests
Remove-Item Env:QT_QPA_PLATFORM
```

See [verification and build instructions](VERIFICATION.md) for the PyInstaller spec, Inno Setup command, and hardware checks. The [CI workflow](.github/workflows/ci.yml) also checks formatting, types, Windows startup, and the Docker build.

### Optional local API

Install `requirements-api.txt` in the virtual environment, then run the server from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-api.txt
.\.venv\Scripts\python.exe -m uvicorn src.presentation.api.main:app --host 127.0.0.1 --port 8000
```

Open [API documentation](http://127.0.0.1:8000/docs) or request [battery trends](http://127.0.0.1:8000/api/v1/insights). The API looks for the desktop database in the same user profile. Set `BATTERY_DATA_DIR` to use a different directory. History endpoints return HTTP 503 if the database is missing.

## Contributing

Include steps to reproduce the issue, relevant test results, and any device-specific limitations. For changes to battery calculations or storage, add a regression test under [tests](tests/).
