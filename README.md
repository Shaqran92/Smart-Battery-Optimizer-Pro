<p align="center"><img src="app_icon.png" width="88" alt=""></p>

# Smart Battery Optimizer Pro

Monitor battery health, compare Windows power plans, and see how quickly your laptop discharges during everyday use. The desktop app stores readings locally and works without the optional API.

[![CI](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Shaqran92/Smart-Battery-Optimizer-Pro)](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/latest)

## Download for Windows

Choose one executable for 64-bit Windows 10 or 11. Both include Python and Qt.

| Download | When to use it |
| --- | --- |
| [Windows installer](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v4.1.1/SmartBatteryOptimizer_Setup_v4.1.1.exe) | Install the app with an uninstaller and optional shortcuts. |
| [Standalone executable](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v4.1.1/SmartBatteryOptimizer.exe) | Run the app directly. Settings and history still use your Windows profile. |
| [SHA256SUMS.txt](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/download/v4.1.1/SHA256SUMS.txt) | Check either download before opening it. |

**Upgrading from an earlier version?** Exit the app, including its notification area icon. Run the installer or replace the standalone executable. Use the checksum file from the same release as your download.

## What's new in [v4.1.1](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/tag/v4.1.1)

- **AI Insights** plots measured battery drain alongside forecasts based only on earlier intervals. The first error measurement appears after five qualifying intervals.
- **Analytics** shows the latest 10, 30 or 60 samples. Pause the graphs and hover over a point, or focus a graph and use the arrow keys. Gray cells on the seven-day heatmap indicate missing readings.
- **Monitoring** shows when the battery was sampled and flags stale readings. Press **F5** to refresh. Process CPU percentages use the whole machine as the baseline and exclude idle time.
- **Optimize** starts with all actions off. Review each target before confirming. Restoring captured settings only covers readable values from the last reviewed change in this session. Deleted files and unsaved work cannot be restored.
- **Profiles** lets you edit saved preferences. Check **Power Plans** for the active Windows plan. Charge reminders leave charging under hardware control.

See the [desktop verification report](DESKTOP_AUDIT.md) for the tests performed and remaining hardware limitations.

### Verify your download

Save the executable and `SHA256SUMS.txt` in the same folder. Open PowerShell there and run the following, changing the filename if you chose the standalone app.

```powershell
$file = "SmartBatteryOptimizer_Setup_v4.1.1.exe"
$hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
if ((Get-Content .\SHA256SUMS.txt) -notcontains "$hash  $file") {
    throw "Checksum mismatch. Check the filename and release before continuing."
}
"Verified $file"
```

| Windows v4.1.1 file | SHA-256 |
| --- | --- |
| Installer | `723E423CE5FCDD2CF97B30FC20FA155E8B9F9C15F4A72EF47BE9FFA9CF322CB2` |
| Standalone | `A4E71D9CBF56B744A18EEA45884D4B37B8213D4399837832E8551582527180F3` |

The executables are unsigned. Matching checksums confirm file integrity. They do not authenticate a publisher.

## Using the app

| Goal | Where to start |
| --- | --- |
| Check charge and estimated runtime | Open **Dashboard** with **Ctrl+1**. Windows may need time to calculate an estimate after unplugging. |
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

For a support request, choose **Reports → Save diagnostics**. The JSON file includes OS, Python and app versions plus the history sample count. Version 4.1.1 also includes aggregate sample timing statistics. Review it before sharing. Missing temperature, brightness or health readings may reflect hardware or driver limitations.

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
