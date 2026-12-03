from collections import deque

from model import AVERAGE_SAMPLES


def accumulate(previous, readings):
    summary = {
        sensor: {**stat, "window": deque(stat["window"], maxlen=AVERAGE_SAMPLES)}
        for sensor, stat in previous.items()
    }
    for row in readings:
        stat = summary.get(row.sensor)
        if stat is None:
            stat = {"count": 0, "total": 0, "min": row.value, "max": row.value, "window": deque(maxlen=AVERAGE_SAMPLES)}
            summary[row.sensor] = stat
        stat["count"] += 1
        stat["total"] += row.value
        stat["min"] = min(stat["min"], row.value)
        stat["max"] = max(stat["max"], row.value)
        stat["window"].append(row.value)
    for stat in summary.values():
        stat["window"] = list(stat["window"])
    return summary


def describe(summary):
    return {
        sensor: {
            "count": stat["count"],
            "min": stat["min"],
            "max": stat["max"],
            "mean": round(stat["total"] / stat["count"], 2),
            "moving_mean": round(sum(stat["window"]) / len(stat["window"]), 2),
        }
        for sensor, stat in summary.items()
    }
