# Smart Battery Optimizer Pro 5.0.0

[Download the Windows release](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/releases/tag/v5.0.0). Close earlier versions and back up your profile before upgrading. The v5 database migration adds a CPU measurement column to the existing history. Older rows without CPU observations still contribute to session summaries.

## Refresh and updates

New profiles use a three-second live refresh interval and a 30-second battery sampling interval. Adjust them in **Settings → General** and **Settings → Battery**. Existing profiles retain their settings. **F5** requests a battery reading. While visible, AI insights refreshes every 15 seconds. Power plans and selected Studio tabs refresh every 30 seconds. Startup entries and the unpaused heatmap refresh every minute.

Background release checks start 15 seconds after launch and reuse results for six hours. If a check fails, the app retries in an hour. It contacts GitHub with the application version and does not send readings or process names. Disable checks under **Settings → General** or set `ui.release_checks` to `false` in the configuration before launch. **Help → Check for updates** requests a fresh check.

A newer stable version adds an update button. Confirm the download to save the installer under `%USERPROFILE%\.battery_optimizer\updates`. The app compares it with the published SHA256 checksum before opening the folder. This checks file integrity only. Verify the publisher and exit the app before running the installer yourself. If the release lacks the installer or checksum file, the button opens the release page.

## Explore the new workspace

Press **Ctrl+K** and type a page name, or choose **Battery studio**. Use **Refresh** to include recent readings. The period selector covers 7, 30, 90 or 365 local calendar dates including today. The report uses up to 50,000 battery readings and the latest 1,000 health records. **Export JSON** saves the report, including storage counts, separately from live process names and recovery details.

| Tab | How to read it |
| --- | --- |
| Sessions | A row represents at least 15 minutes unplugged on one recorded plan. A rising gauge, plan switch, charging, or a gap over ten minutes breaks a session. The latest session can still be in progress. The chart uses the last 60 sessions and the table shows up to 500. |
| Plan comparison | Each session needs at least four CPU observations and an identified plan. A matched band requires three sessions for each of at least two plans in the same ten-point average CPU band. Compare the range as well as the median. Brightness, network, GPU and workload can still differ. |
| Health passport | Check the firmware-reported full and design capacity, remaining health and cycle count. Missing firmware values and battery replacement affect interpretation. |
| Changes | Inspect the last 100 settings reviews across dates. Only the newest captured settings are available for restore. Profiles can also change alert thresholds. Restore those separately in Settings. The journal excludes irreversible file and process operations. |
| App cost | Inspect the optimizer's own CPU, resident memory and thread count. The tab collects up to 60 recent observations, every three seconds while visible. |
| Processes | Group process CPU by application name. View mean and peak CPU and active sample counts. The rolling snapshots stay in memory and cannot establish energy use in watt-hours. |
| Storage | Review record counts and file size. Choose a retention window to delete older battery samples once, after confirmation. This keeps health readings, alerts and exported files. SQLite may reuse the allocated space later. |

**Forecast interpretation.** Session expectations use the median of up to 20 preceding sessions in the selected period. They appear after four earlier sessions. Absolute error is the magnitude of the difference in percentage points per hour. AI Insights separately evaluates non-overlapping discharge intervals. After ten comparisons it displays the recent 90th percentile of observed absolute errors. Neither number is a probability. The live one-hour model withholds a trend based on just one gauge step.

**Charts.** In Analytics, pause live updates before inspecting a range. Hover or use the arrow keys. Ctrl + wheel zooms, Shift + wheel pans and Home resets. Battery readings have their own timestamps. Blank segments indicate missing data. Save CSV exports the displayed line series. The horizontal axis is ordered by sample, so unequal gaps in time can appear equally spaced.

## Recovery and operational limits

- Power Plans offers a 15-minute trial on inactive Windows plans. The app must stay open. When the trial ends the app checks whether the selected plan is still active before attempting restoration. If interrupted, inspect the current Windows plan and review the latest snapshot in Changes. Automatic recovery does not run after restart.
- The journal lives in `%USERPROFILE%\.battery_optimizer\changes.json`. Snapshot availability depends on readable device settings. Check each display manually on multi-monitor systems. Brightness policy verification covers plan values only. A new review replaces the previous restore point.
- The desktop writes to a bounded queue of 128 readings. It retries transient failures and displays storage warnings. A full queue drops newly arriving readings. A forced process exit can lose uncommitted data. Normal exit waits for workers and warns about pending work.
- The desktop enforces one owner per user profile. Starting v5 again requests that the existing window open. Close the app before starting it with a different mode. Scheduled tasks use local time and skip missed minutes. A trigger records dispatch only.
- To restrict changes in the desktop UI, set `$env:SBOP_MONITOR_ONLY = "1"` in PowerShell before starting the app. This blocks the reviewed Windows changes, startup modifications, storage pruning and process termination paths. Monitoring still writes local settings and readings. The flag is not a system policy or an access-control boundary.
- The application starts without prompting for elevation. Some Windows operations require a separately elevated launch. Exit the original process first.

## Validation

The standalone passed its smoke test. A disposable per-user installation with a unique test name and application ID passed an upgrade from 4.1.1 to 5.0.0. Both installed payloads matched their standalone executable hashes. The upgraded app passed startup and the test uninstaller removed its executable. This avoided modifying the registered installation. Both distributable files matched the final local SHA256SUMS.txt.

| File | SHA256 |
| --- | --- |
| SmartBatteryOptimizer_Setup_v5.0.0.exe | `5C71D96797C0F1DD8BA24C11FFADC5A04789D12F237ACA87DFCD16F5DDCF7F5A` |
| SmartBatteryOptimizer.exe | `FDB6BA31A51FB8BC747F81C45A1E43F4DC88153BB18551FD528DA7E9C6B15EF1` |

On the development Windows machine, 136 tests passed under Python 3.14.6. The suite measured 50.11% combined statement and branch coverage. Tests ran with isolated profile data and the local Qt and coverage supplements. Ruff and Black passed for the CI scopes, and mypy checked 24 source files. The repository-wide critical Python checks passed. Broader lint debt remains.

Native hidden-window checks visited 17 pages and seven Studio tabs at 900 × 600 logical pixels with extra scaling. No page scroll area required horizontal scrolling in that run. The full offscreen startup and exit test exercised monitoring-only mode and checked shutdown logs. Process sampling was deferred to avoid blocking initial page display. Further long-running responsiveness tests are needed.

The public v4.1.1 release remains unchanged. The new binaries are unsigned. Before managed deployment, validate signed packages, physical rollback and low-battery behavior across supported devices, long-running overhead, sleep and resume, accessibility, and a clean CI build. Review [the original audit](production-review-v4.1.1.md) for baseline risks. Docker Compose configuration was validated locally. A running Linux container was not validated.
