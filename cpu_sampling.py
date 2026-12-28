"""CPU percentages use the whole machine as the denominator."""

import math
import threading
import time

import psutil


def cpu_share(value, processors=None):
    count = processors or psutil.cpu_count(logical=True)
    if not count or value is None or not math.isfinite(value):
        return None
    return round(min(100.0, max(0.0, value / count)), 2)


def idle(pid, name):
    return pid == 0 or (name or "").casefold() in {"system idle process", "idle"}


def snapshot():
    result = {}
    for index, proc in enumerate(
        psutil.process_iter(["pid", "name", "create_time", "cpu_times", "memory_info"])
    ):
        # Some Windows process queries hold the interpreter for multiple calls.
        # Yield between small batches so Qt callbacks can run during sampling.
        if index % 8 == 7:
            time.sleep(0.001)
        info = proc.info
        times = info["cpu_times"]
        if idle(proc.pid, info["name"]) or not times or info["create_time"] is None:
            continue
        key = (proc.pid, info["create_time"])
        result[key] = (
            times.user + times.system,
            info["name"] or "Unknown",
            info["memory_info"],
        )
    return result


def sample(include_inactive=False):
    """Worker only. Match PIDs by creation time and skip reset counters."""
    before = snapshot()
    start = time.monotonic()
    psutil.cpu_percent()
    time.sleep(0.6)
    after = snapshot()
    total = psutil.cpu_percent()
    elapsed = time.monotonic() - start
    if not 0 < elapsed < 10:
        raise RuntimeError("Sampling interrupted. Refresh to retry.")
    count = psutil.cpu_count(logical=True)
    rows = []
    for key, (seconds, name, memory) in after.items():
        if key not in before or seconds < before[key][0]:
            continue
        share = cpu_share((seconds - before[key][0]) * 100 / elapsed, count)
        if share or (include_inactive and share is not None):
            rows.append(
                dict(
                    pid=key[0],
                    created=key[1],
                    name=name,
                    cpu_percent=share,
                    memory_mb=memory.rss / 1048576 if memory else None,
                )
            )
    rows.sort(key=lambda row: row["cpu_percent"], reverse=True)
    return total, rows


_lock = threading.Lock()
_latest = None


def shared_sample(include_inactive=False):
    """Coalesce simultaneous requests. Consumers get independent rows."""
    global _latest
    with _lock:
        if _latest is None or time.monotonic() - _latest[0] >= 1:
            total, rows = sample(include_inactive=True)
            _latest = (time.monotonic(), total, rows)
        _, total, rows = _latest
        return total, [
            row.copy() for row in rows if include_inactive or row["cpu_percent"]
        ]
