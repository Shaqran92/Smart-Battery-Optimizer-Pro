# Smart Battery Optimizer Pro · v4.1.1 production readiness review

**Baseline** [324d2c7](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/commit/324d2c7d8f3525c843bb8ddb719041880522774a) on Windows, Python 3.14.6. This is an engineering assessment of the existing application. The recommendations below have not been implemented.

## Decision

Keep the current build available for supervised use. Hold a broad managed rollout until the P0 tests below pass, release identity is established and the supported hardware matrix is documented. There is no measured evidence in this audit for a specific percentage of battery savings or for long-term forecast accuracy. The most useful next release would improve the reliability of what gets measured and what can be undone.

## Evidence and limits

| Check | Result | Interpretation |
| --- | --- | --- |
| Inventory | 99 tracked Python files, including 85 application and support files totaling 23,544 physical lines | Parsed all 85. Imported 84 in a separate test process. Exercised the entry point through the packaged smoke test. Import success alone does not validate behavior. |
| Existing regression suite | 114 passed in 19.53 s under branch coverage | 6,613 of 12,994 executable statements and 822 of 2,566 branches. Combined 47.8%. [Per-file inventory](coverage-v4.1.1.csv) excludes tests and virtual environment. Additional manual probes are outside those totals. |
| Existing CI scopes | Ruff on src and tests, critical Python checks across repository, Black on src and tests, mypy on src passed locally | Default full-tree Ruff reported 539 diagnostics, including 132 broad exception catches, 109 unused imports and 14 bare excepts. These are maintenance findings, not 539 product failures. |
| Test environment | Local packaging virtual environment failed pip check for pytest-qt dependencies pytest and pluggy | Used the host Python with the local Qt supplement, pytest-qt and coverage tools. Rebuild development and packaging environments independently from clean manifests. This does not establish a broken clean install. |
| Windows UI | 16 of 16 pages opened twice at 1100 × 740 and once at 900 × 600 with extra Qt scaling | Hidden native Qt window, 48 page visits. Checked selection and scroll ranges. Does not validate all controls or accessibility. |
| Packaged build | Both local release files matched SHA256SUMS.txt, both were unsigned. Standalone --smoke-test exited 0 | main.py:383 returns before elevation, splash, shortcuts and normal event loop. Prior isolated installer test is documented in [desktop audit](../DESKTOP_AUDIT.md). No installer run over an existing copy here. |
| API and storage | All nine application routes exercised in-process with missing and synthetic data. Additional 100,000-row database fixture | Never used the personal battery history for stress, deletion or contention tests. |
| Container | Compose configuration validated with obsolete version warning | Docker Desktop Linux engine was unavailable. No fresh runtime or container persistence claim. [Earlier CI](https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro/actions/runs/52133595538) built the image. |

## P0 · Release blockers for unattended use

### 1. A database lock blocks the desktop and loses a sample

**Reproduced.** Hold BEGIN IMMEDIATE on a second connection, call BatteryHealth.record_battery_state, release the lock and repeat the same sample. The first call took 5.62 seconds. The database stayed at 100,000 rows while memory contained the new sample. The failed write is logged, then appended in memory, causing the next attempt to be suppressed by the five-minute duplicate check.

[Main window](../ui/main_window.py#L721) collects sensor data in a worker but commits history in the UI callback. [BatteryHealth](../battery_health.py#L118) also makes separate database calls for health and state.

**Change** — Give one worker ownership of persistence, batch related writes, distinguish displayed data from committed data, retry transient failures with a bounded queue and show pending or failed counts. Make clear-history and shutdown explicit barriers for queued writes. Move weekly summaries and heatmap reads off the UI thread.

**Pass when** a five-second lock leaves navigation responsive, the sample is committed once after recovery and no older queued sample reappears after clearing. Also test disk full, read-only storage and forced restart.

### 2. Multiple instances lose preferences and dispatch duplicate tasks

**Reproduced.** Two Config objects opened the same temporary directory. One saved a low threshold of 17, the other a high threshold of 86. Reload returned 20 and 86. Two TaskScheduler objects loaded the same scheduled occurrence. Polling each twice generated two signals. This demonstrates duplicate dispatch, not duplicate execution of a destructive action. A simulated save error also left a disabled task in memory and an enabled task on disk.

[Config](../config.py) atomically replaces the file, but writers can overwrite newer state. [TaskScheduler](../scheduler.py#L36) checks cached tasks and changes some of them before persistence. No single-owner guard was evident in the normal launch path.

**Change** — Enforce a single interactive instance per user with activation of the existing window. Make task occurrence claims durable and unique by task ID and scheduled instant. Use revision checks for settings and copy before toggle or removal. Record due, awaiting review, declined, completed and failed separately.

**Pass when** two competing starts produce one claim, failed saves restore the visible state, and sleep, time changes, missed schedules and restart during review follow one documented policy.

### 3. Declining Windows elevation can end the application

**Reproduced with a mock.** A ShellExecuteW result of 5 led to SystemExit with no error status. [admin_utils.py](../admin_utils.py) exits after failed relaunch and [main.py](../main.py#L404) also exits after calling the helper. The smoke test bypasses this path.

**Change** — Start monitoring as a standard user. Request the extra permission only for the selected operation. Keep the current window alive until the new operation is confirmed. Test canceled, unavailable and successful elevation on source and packaged paths without changing the user's settings.

### 4. Policy changes need independent recovery

**Observed in code and simulated.** When physical brightness control was unavailable, the [fallback](../optimizer.py#L145) wrote battery and AC policy, reactivated the plan and returned success for matching policy values. [Change review](../change_review.py) saves a display reading but lacks the two original plan brightness values. The UI warns about this. A successful policy readback cannot establish that the panel changed. A profile can also switch the plan before a later step fails.

**Change** — Record plan GUID, separate AC and DC values, display identity, reachable values and verified outcomes per step. Offer policy editing explicitly. Persist reversible steps before applying them and support recovery after interruption. Keep irreversible cleanup separate from rollback.

**Pass when** a test with distinct AC and DC values, failure at every step and a restart recovers the exact originals or lists each unresolved value. Require a separate hardware run for physical displays.

## P1 · Measurement, data and product correctness

| Finding | Evidence and impact | Change and acceptance check |
| --- | --- | --- |
| Power plan attribution expires | [Dashboard](../ui/dashboard_widget.py#L694) skips hardware refresh when hidden. [Sample handling](../ui/main_window.py#L721) uses the observed plan for less than 90 seconds. Long tray sessions can lose plan labels. recent_records also omits the stored plan. Unknown-plan windows can feed the overall median. | Sample the plan independently of the current page. Persist its GUID separately from the localized label. Test 30 minutes in tray, a plan change and relaunch. Label gaps and never assign unknown readings to a known plan. |
| Chart timestamps imply fresh battery readings | Twenty calls to [Analytics collection](../ui/analytics_charts_widget.py) with one cached value produced 20 battery points. A missing value removed all 20 from the graph while the table retained 21 rows. The analytics timer is 3 seconds and the default battery timer is 60. | Store actual measurement timestamps and freshness. Allow a held value with a visible age or plot only real readings. Preserve historical points across missing data and break the line. Test a 300-second sample interval. |
| A weekly report can show eight dates | A rolling seven-day query on the 100k fixture returned eight date groups. The heatmap collapsed the two partial weekdays into 168 weekday-hour slots. Event-driven saving makes a plain sample mean weight rapidly changing periods more heavily. | Choose seven local calendar dates or name the rolling window and mark partial dates. Label sample means explicitly or compute duration-weighted averages excluding gaps. Test midnight, clock changes and travel. |
| Mixed timestamps break Insights | Adding one offset-aware ISO reading to naive local rows produced HTTP 500. The repository accepts either type and [discharge windows](../src/insights.py) subtracts the two. | Define UTC storage and a documented assumption for legacy local rows. Migrate with a backup. Skip and count unparseable rows. Replay mixed offsets, repeated hours and missing samples through desktop and API. |
| Exports do not handle a disappearing destination | [CSV and JSON](../ui/reports_widget.py#L280) both wrote to a valid directory and both propagated FileNotFoundError after a simulated destination disappeared. | Write a temporary sibling, replace only after success and keep the prior file on failure. Offer retry. Test locked files, cancellation and full storage. |
| History controls lack a complete data inventory | Clearing a fixture removed battery, health and prediction rows but retained the test alert. The command specifically says battery history. No desktop caller for cleanup_old_states was found. A 100,001-row database remained 11.64 MiB after clearing, which is allocated space and does not establish retained rows. | Document separate retention for alerts, samples, exported files, logs and backups. Show counts and let people choose what to clear. Preserve long-term summaries with explicit retention. Verify restart and pending callbacks. |
| UI latency and exit waits | First pass around AI Insights and Analytics took 810 and 677 ms for page change plus event processing. Second pass was 100 and 96 ms. The scaled pass was 781 and 503 ms. [Exit](../ui/main_window.py) waits on workers without a deadline. | Instrument per-operation timings before attributing latency. Bound shutdown waits, cancel pending jobs and suppress obsolete results. Test delayed workers and rapid switching. |
| Compact layout | At 900 × 600 logical pixels, device pixel ratio 1.875, Analytics needed 10 pixels of horizontal scroll and Achievements 154. At 1100 × 740 no visible page scroll area needed horizontal scrolling. | Reflow cards by available width. Test keyboard focus, dark and high-contrast modes, Narrator, large fonts and mixed-DPI monitor movement. |
| Release identity and repeatability | Executables have no Authenticode signature. CI checks startup before compiling the installer. Root contains no license file. Published checksums must follow the final bytes. | Establish distribution rights and third-party notices. Use a trusted signer, timestamp the standalone, embed that signed copy, sign and timestamp the installer, verify both and the installed payload, then publish the final hashes and build provenance. Add upgrade, uninstall and rollback tests in disposable VMs. |

### Forecast and scoring checks

- **Historical estimates** use the median of up to 20 earlier qualifying intervals. The 100k fixture yielded 1,612 eligible intervals from the latest 5,000 rows. The summary took 89 ms, weekly aggregation 8 ms and heatmap 16 ms on this run. These measurements are single observations. The current baseline is valuable because it is understandable.
- **Live trend** uses a separate weighted linear model. Six one-minute readings at 80% produced a flat 80% forecast. Five at 80% and one at 79% yielded a rapid-drain label and 69.7% one hour ahead. A linear 80 to 75 sequence yielded 15%. Test quantization, gaps, workload changes and different sample intervals before classifying a one-point drop as rapid drain. Show the forecast horizon and data age.
- **Wear estimates** use assumed stress factors. At 100 cycles and 25 cycles/month, the predictor returned 0.98 confidence for every tested health value from 0 to 95 with no measured temperature. The desktop appropriately labels this heuristic. The API exposes the numeric value. Remove unsupported precision or return an evidence-quality label with missing inputs and a model version.
- **Acceptance** — Compare predictions chronologically against last-value, median and available Windows estimates on held-out devices. Split results by laptop, power plan, session length, sampling interval and load. Report error in percentage points at one hour, runtime error in minutes, eligible fraction and count. Withhold a prediction if evidence is insufficient. Publish no improvement claim until replicated.

### API and packaging

| Probe | Observed result | Recommended contract |
| --- | --- | --- |
| Root, status | Root 200 even without history. Missing battery 404. Synthetic AC with 80% and 3,600 seconds remaining returned charging and 1h 0m remaining. | Separate liveness and readiness. Represent AC with charging unknown when the hardware does not confirm it. Suppress discharge runtime on AC. |
| Health, history, alerts, insights | Missing database returned 503. Populated cases returned 200, including health 84%, 400 cycles. Invalid days and invalid prediction inputs returned 422. | Add fixtures for old schemas, partial records, pagination and unavailable sensors. Initialize the schema once instead of constructing DatabaseManager and running setup on each history request. |
| Prediction, energy score, optimization | Prediction returned 200. Energy score always raises 503, even with 100k state records. Optimization explicitly returns 501. [API examples](api.md) still show version 3.0.0 and successful responses for unavailable functionality. | Keep machine changes desktop-only. Remove unsupported operations from active examples or label them unavailable. Generate the reference from OpenAPI and test the examples. Include history and insights. |
| Container and deployment | Compose uses a separate volume, a development source mount and loopback binding. It does not supply the desktop database automatically. The Dockerfile checks the root endpoint. | Document how a supported snapshot reaches the container and how freshness is measured. Test an empty volume, populated snapshot, restart, read-only operation and missing hardware. Keep the local-only default. |

## Older modules and engineering debt

The original suite left 19 nonempty files at zero coverage. Follow-up probes were deliberately kept separate from the coverage calculation.

- **Alternate monitoring service.** Feeding 89, 90 and 100 percent on AC with a 90% threshold emitted only “Battery at 80%”. [BatteryMonitorService](../src/application/services/battery_monitor_service.py) sets charging false at 100 then requires charging for a full notification. The desktop has separate logic. Share one transition function and table-test threshold crossings, plug changes and full state.
- **Calibration.** In [CalibrationWizard](../ui/calibration_wizard.py), three Next clicks with a steady plugged-in 75% marked completion. No battery still showed a completion message. The active [Battery Health page](../ui/battery_health_widget.py#L253) uses a separate instruction dialog. Retire or repair the unused flow. Replace a fixed recurring discharge prescription with device-specific manufacturer guidance.
- **Pattern and report utilities.** After 600 synthetic samples, PatternLearner saved and reloaded the expected CPU average with 201 entries for a nominal 200-entry cap. A monthly [30, 60, 90] fixture returned mean and median 60. Legacy CSV and JSON exports wrote successfully. Use bounded deques and distinguish a recorded score from the date of the best day.
- **Architecture.** Root config and src/core/config, several report paths, multiple estimators, alternate tray and monitoring implementations coexist. No other module directly imported several top-level helpers, including location_time_service, power_tracking and platform_adapter, in the absolute-import scan. Check entry points, optional usage and packaging before removing anything. Keep any network-based location lookup opt-in. Never present a fixed 15 W device assumption as measured per-app energy.
- **Ownership.** Move one workflow at a time behind an interface for sensor reads, history, reviewed power changes and reports. Keep Qt responsible for presentation. Start with the 974 executable statements in ui/main_window.py. Retain working adapters until behavior matches contract tests.
- **Build quality.** CI's coverage list misses root modules. Start with the measured whole-tree baseline, forbid new lint debt and raise branch coverage on persistence, optimizer and scheduling first. Verify a clean install on each supported Python version or narrow the support statement. Refresh CHANGELOG.md, setup_config.py version text, architecture and deployment docs. Evaluate dependency updates in tested batches with a locked build environment and a software bill of materials.

## What would distinguish this product

1. **A controlled power-plan comparison.** Pair similar sessions on the same laptop with comparable brightness and workload. Show both drain rates, duration, sample count, excluded gaps and uncertainty. Return “insufficient comparable data” instead of ranking a plan on a single light workload.
2. **An explainable session report.** For each unplugged session show observed charge drop, sleep periods, plan switches, forecast error and significant workload changes. Distinguish correlation from attribution. Report watts only when the underlying energy and duration measurements support it.
3. **A change ledger with recovery.** Show original value, requested value, observed result and undo status. Let someone try a reversible configuration for a fixed time with a restart-safe restore option. Exclude file deletion and process termination from that mode.
4. **A monitoring-only edition for managed devices.** Make it possible to disable all modification controls. Include deployment instructions, configurable retention, local diagnostics preview, explicit data export, support lifecycle and tested upgrades. Keep the consumer installation local by default.
5. **Publish the monitor's own cost.** Run the same repeatable workload with the app closed, in the tray and with Analytics visible. Alternate run order. Track energy, CPU, wakeups, memory and disk activity. Publish the hardware, OS, sample count and variability.

## Delivery sequence and proposed gates

| Milestone | Work | Evidence required before advancing |
| --- | --- | --- |
| Reliability patch | P0 writer, task ownership, launch cancellation and policy snapshots. Fix destination errors and timestamp handling. | Automated failure and restart tests. No duplicate claims, lost acknowledged samples or silent partial changes. |
| Measurement release | Independent sensor collection, timestamped graphs, defined weekly boundaries, confidence labels and API parity. | Replay fixtures for AC, missing battery, charge caps, plan changes, sleep and time zones. No fabricated chart points or unsupported success examples. |
| Supported Windows release | Signing, installer validation, clean dependencies and documentation, device testing and accessibility. | Signed artifacts verified after download. Fresh install, prior-version upgrade, uninstall and recovery in disposable machines. No release if required jobs fail. |
| Differentiation | Session reports, comparable plan experiments, measured overhead and optional managed mode. | Reproducible device-level results. Publish limits alongside any performance claims. |

**Suggested initial engineering targets** — Measure at least 100 transitions per configuration. Aim for warm page-switch p95 under 200 ms, first-use p95 under 500 ms, UI responsiveness during a five-second DB lock and a bounded shutdown with an explicit recovery state. Run at least 24 hours in the tray with sleep/resume and repeated unplug cycles. Track memory and handles after warm-up. Two passes here went from 172 to 176 MiB and 1,087 to 1,091 handles. This is too short to infer a leak.

**Remaining validation** — Real brightness, audio, power policy, startup, process termination and file cleanup on disposable targets. Physical AC transitions, multiple batteries, no battery, limited firmware, external displays, Modern Standby, remote desktop, different Windows languages, standard users, high contrast, screen readers and prolonged workload tests. Verify packaging and updates on the actual supported Windows editions. A separate policy and distribution review is needed before enterprise deployment. No destructive actions, external publication, signing or product-code changes were part of this audit.

## Reproducing the baseline

Use a fresh development environment and an isolated Windows user profile. Install requirements-dev.txt with the CI tooling versions. For the full inventory use coverage.py with the repository root as the source and exclude tests and the virtual environment. For the manual probes use the synthetic inputs documented above. In particular, use disposable databases for every lock, migration and clear-history test.

~~~powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m pip check
python -m coverage run --branch --source=. --omit="*/.venv/*,*/tests/*" -m pytest -q tests
python -m coverage report
python -m ruff check src tests
python -m ruff check --select E9,F63,F7,F82 .
python -m ruff check .
python -m black --check src tests
python -m mypy src --ignore-missing-imports
docker compose -f docker/docker-compose.yml config -q
~~~
