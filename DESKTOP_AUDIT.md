# Desktop audit follow-up · v4.1.1

## Changes and verification

| Area | Changes | Evidence |
| --- | --- | --- |
| CPU | Shared worker samples, PID and creation-time matching, idle exclusion, normalized whole-machine percentages, numeric sorting and consistently scaled bars | Unit tests for resets, PID reuse and normalization. One Windows sample measured 40.9% overall and 40.8% summed process usage. Independent CPU counters and short-lived processes can differ. |
| Battery | Local timestamp, F5 refresh, stale status, distinct power events and firmware cycles, no runtime or discharge estimate on AC | Windows 11 laptop reported 39% on AC, 33,700 / 45,000 mWh, 74.9% health and 1,479 firmware cycles. Discharge was unavailable. A separate unplugged run showed 41% and 2,485 seconds of OS runtime. |
| Safety | Options default off, setting previews, selection before deletion or termination, process identity recheck, readback and partial restore handling | Mocked changes, cancellation and partial restore tested. Live power settings were queried only. The app cannot restore unsaved work, removed files, every display policy or unreadable settings. |
| Desktop | Keyboard sidebar, restrained headings, dark battery plots, empty states, low storage guidance, thermal and GPU status, accessible measurement table | Native hidden Windows rendering checked at 1100 × 740. Low space was flagged at 97.9% use. System Monitor and Properties have additional background collection. |
| Profiles and scheduling | Inline profile validation, display names, editing and deletion with stable IDs, next eligible local time, last trigger and timeline | Tests cover persistence and skipped occurrences. Scheduled changes needing review wait for confirmation. A trigger records dispatch, not successful execution. |
| Reports | Health fields, sample timestamp, file destinations, performance sampling, aggregate timing diagnostics | CSV, preview and saved health data checked. Live performance export excluded idle. Diagnostics saved locally without process names. |
| AI Insights and Analytics | Historical discharge estimates, forecast error, selectable graph ranges, keyboard inspection and pause controls | Tested forecast warm-up, gaps, rising readings, late history callbacks, keyboard navigation and paused sampling. Checked the Windows layout using sample data. Forecast accuracy on real workloads still depends on recorded history. |
| Windows build | PyInstaller standalone and Inno Setup installer | 114 tests passed in 15.75 seconds. Ruff checks and standalone startup passed. An earlier 4.1.1 build passed a direct upgrade from 4.1.0. An existing installation prevented repeating that exact test for the analytics refresh. |

The analytics refresh passed a temporary per-user upgrade from 4.1.0 to 4.1.1 using a separate application name and ID. Both installed executable hashes matched, the upgraded app launched and the test installation uninstalled successfully. Both final release files matched SHA256SUMS.txt.

## Timing evidence

One Windows 11 machine, native Qt hidden window, 20 rapid manual refreshes after warming the battery report cache. These are exploratory measurements.

| Stage | p50 | p95 |
| --- | ---: | ---: |
| Cached battery collection | 0.09 ms | 0.16 ms |
| UI processing | 19.76 ms | 23.36 ms |
| Delay until next event-loop callback | 4.08 ms | 5.40 ms |

Cold collection took around 1.3 seconds in a separate run. The event-loop callback does not measure final screen painting. In a 13-transition run including window capture, median time was 103 ms and the slowest transition took 840 ms. During that run the process averaged 5.9% of machine CPU and reached a final resident size of 178 MiB. Screenshot work is included. These numbers do not establish idle cost, remote latency or battery savings.

The desktop marks a battery sample stale after the configured interval plus 15 seconds or after a failed refresh. Shared CPU samples are reusable for one second. A process sample interrupted for ten seconds is discarded. The session timeline retains 500 events. Clearing history and restoring settings are separate operations.

## Remaining acceptance work

- Test additional Windows 10 and 11 hardware, external displays, multiple batteries, missing sensors, remote desktop, screen readers, high DPI, sleep and resume. Repeat latency measurements under controlled load and measure idle and battery cost before claiming savings.
- Exercise real CPU, display, volume, startup, Wi-Fi and plan changes in an isolated device matrix. Verify cancellation, partial failures, scheduler delivery, calibration, notification behavior and recovery after interrupted writes. No live process was terminated or user file removed during these audit tests.
- Extend accessible data alternatives to every visualization, improve tight layouts, and complete stale and retry states across secondary pages. Long-term model accuracy and device-specific charging support remain unvalidated.
- The Windows binaries are unsigned. Signed distribution, a trusted update feed, rollback for automatic updates, full crash recovery and hardware-based release gates remain outstanding.
