"""History projections. Never assign energy use to an application from CPU alone."""

from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean, median

from src.insights import local_time


def sessions(rows):
    result = []
    segment = []
    skipped = 0

    def finish(reason):
        if len(segment) > 1:
            start, a = segment[0]
            end, b = segment[-1]
            mins = (end - start).total_seconds() / 60
            if mins >= 15:
                drop = a["percent"] - b["percent"]
                loads = [r["cpu_load"] for _, r in segment if r["cpu_load"] is not None]
                result.append(
                    {
                        "start": start.isoformat(),
                        "end": end.isoformat(),
                        "minutes": round(mins, 1),
                        "initial": a["percent"],
                        "final": b["percent"],
                        "drop": round(drop, 2),
                        "rate": round(drop * 60 / mins, 2),
                        "plan": a["power_plan"],
                        "samples": len(segment),
                        "reason": reason,
                        "cpu": round(mean(loads), 1) if len(loads) >= 4 else None,
                    }
                )
        segment.clear()

    for row in rows:
        try:
            stamp = local_time(row["timestamp"])
            if not 0 <= row["percent"] <= 100:
                raise ValueError
        except (TypeError, ValueError):
            finish("Invalid reading")
            skipped += 1
            continue
        if row["power_plugged"]:
            finish("AC connected")
            continue
        if segment:
            prev, last = segment[-1]
            if not 0 < (stamp - prev).total_seconds() <= 600:
                finish("Sampling gap")
            elif row["percent"] > last["percent"]:
                finish("Charge rose")
            elif row["power_plan"] != last["power_plan"]:
                finish("Plan changed")
        segment.append((stamp, row))
    finish("Last reading")
    return result, skipped


def build_report(db, days=30):
    now = datetime.now()
    start = (now - timedelta(days=days - 1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    bounds = (start.isoformat(), now.isoformat())
    samples = db.fetch_all(
        """SELECT timestamp,percent,power_plugged,power_plan,cpu_load
        FROM battery_states WHERE timestamp BETWEEN ? AND ? ORDER BY timestamp DESC,id DESC LIMIT 50001""",
        bounds,
    )
    runs, invalid = sessions(reversed(samples[:50000]))
    baseline = []
    for run in runs:
        forecast = median(baseline[-20:]) if len(baseline) >= 4 else None
        run["forecast"] = forecast
        run["absolute_error"] = (
            round(abs(run["rate"] - forecast), 2) if forecast is not None else None
        )
        baseline.append(run["rate"])
    rates = defaultdict(list)
    for run in runs:
        if run["cpu"] is not None and run["plan"]:
            bucket = min(90, int(run["cpu"] // 10) * 10)
            rates[(run["plan"], bucket)].append(run["rate"])
    plans = []
    for (plan, bucket), values in sorted(rates.items()):
        peers = sum(b == bucket and len(v) >= 3 for (_, b), v in rates.items())
        plans.append(
            {
                "plan": plan,
                "load": bucket,
                "sessions": len(values),
                "rate": round(median(values), 2),
                "low": min(values),
                "high": max(values),
                "comparable": len(values) >= 3 and peers >= 2,
            }
        )
    health = db.fetch_all(
        """SELECT timestamp,health_percent,cycle_count,design_capacity,full_charge_capacity
        FROM health_metrics WHERE timestamp BETWEEN ? AND ? ORDER BY timestamp DESC,id DESC LIMIT 1000""",
        bounds,
    )
    return {
        "days": days,
        "storage": db.get_stats(),
        "sessions": runs,
        "plans": plans,
        "health": [dict(r) for r in reversed(health)],
        "truncated": len(samples) > 50000,
        "invalid": invalid,
        "samples": min(50000, len(samples)),
    }
