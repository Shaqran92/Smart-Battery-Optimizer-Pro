"""Bounded local discharge analysis shared by the desktop and API."""

from collections import defaultdict
from datetime import datetime
from statistics import mean, median


def local_time(value):
    stamp = datetime.fromisoformat(value)
    return stamp.astimezone().replace(tzinfo=None) if stamp.tzinfo else stamp


def discharge_windows(rows):
    """Non-overlapping windows reduce noise from whole-percent readings."""
    start = previous = None
    for row in rows:
        if row["power_plugged"]:
            start = previous = None
            continue
        try:
            now = local_time(row["timestamp"])
        except (ValueError, TypeError):
            start = previous = None
            continue
        if (
            previous is None
            or not 0 < (now - previous[0]).total_seconds() <= 600
            or row["percent"] > previous[1]
            or row["power_plan"] != previous[2]
        ):
            start = (now, row["percent"])
        previous = (now, row["percent"], row["power_plan"])
        if start is None:
            continue
        seconds = (now - start[0]).total_seconds()
        if seconds >= 900:
            yield row["power_plan"], (start[1] - row["percent"]) * 3600 / seconds
            start = (now, row["percent"])


def summarize(db):
    rows = db.fetch_all("""SELECT timestamp, percent, power_plugged, power_plan
           FROM battery_states ORDER BY timestamp DESC, id DESC LIMIT 5000""")
    rates: list[float] = []
    plans: dict[str, list[float]] = defaultdict(list)
    errors = []
    comparisons = []
    for plan, rate in discharge_windows(reversed(rows)):
        expected = median(rates[-20:]) if len(rates) >= 4 else None
        if expected is not None:
            errors.append(abs(rate - expected))
        comparisons.append((round(rate, 2), expected))
        rates.append(rate)
        if plan:
            plans[plan].append(rate)

    health = db.fetch_all(
        """SELECT timestamp, health_percent, design_capacity FROM health_metrics
           ORDER BY timestamp DESC, id DESC LIMIT 365"""
    )
    change = None
    if health and all(
        h["design_capacity"] == health[0]["design_capacity"] for h in health
    ):
        span = local_time(health[0]["timestamp"]) - local_time(health[-1]["timestamp"])
        if span.days >= 30:
            change = round(
                health[0]["health_percent"] - health[-1]["health_percent"], 2
            )
    return {
        "windows": len(rates),
        "recent_intervals": [
            {"observed": actual, "forecast": forecast}
            for actual, forecast in comparisons[-20:]
        ],
        "forecast_points_per_hour": median(rates[-20:]) if len(rates) >= 4 else None,
        "mean_absolute_error": round(mean(errors), 2) if errors else None,
        "evaluations": len(errors),
        "recent_error_p90": (
            round(sorted(errors[-100:])[int((min(100, len(errors)) - 1) * 0.9)], 2)
            if len(errors) >= 10
            else None
        ),
        "health_change_points": change,
        "plans": {
            name: {"windows": len(values), "points_per_hour": round(mean(values), 2)}
            for name, values in plans.items()
            if len(values) >= 4
        },
    }
