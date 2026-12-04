from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import sin
from typing import Any


METRIC_DEFINITIONS = (
    ("inflow", "Reservoir inflow", "m³/s", "Water"),
    ("release", "Total release", "m³/s", "Water"),
    ("downstream_flow", "Downstream flow", "m³/s", "Environment"),
    ("reservoir_level", "Reservoir level", "m", "Water"),
    ("displacement", "Foundation displacement", "mm", "Structure"),
    ("seepage", "Seepage flow", "L/s", "Structure"),
    ("vibration", "Vibration", "mm/s", "Structure"),
    ("gate_position", "Reported gate position", "%", "Controls (read-only)"),
    ("turbine_output", "Turbine output", "MW", "Generation"),
    ("water_temperature", "Water temperature", "°C", "Environment"),
    ("turbidity", "Turbidity", "NTU", "Environment"),
)

SAFETY_NOTICE = (
    "SIMULATION ONLY: all readings, camera events, thresholds, and control actions are synthetic. "
    "This prototype has no plant connection and is not an alarm, engineering assessment, "
    "environmental compliance tool, or control system."
)


def build_demo_data(now: datetime | None = None) -> dict[str, Any]:
    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)

    series: dict[str, list[dict[str, Any]]] = {key: [] for key, _, _, _ in METRIC_DEFINITIONS}
    for hour in range(24):
        timestamp = current_time - timedelta(hours=23 - hour)
        wave = sin(hour * 0.42)
        slow_wave = sin(hour * 0.17)
        values = {
            "inflow": round(286 + 23 * wave + 7 * slow_wave, 1),
            "release": round(252 + 15 * sin(hour * 0.36 + 0.6), 1),
            "downstream_flow": round(272 + 19 * sin(hour * 0.38 + 0.3), 1),
            "reservoir_level": round(148.2 + 0.24 * slow_wave + 0.04 * wave, 3),
            "displacement": round(0.82 + 0.05 * slow_wave + 0.015 * wave, 3),
            "seepage": round(6.4 + 0.42 * sin(hour * 0.3 + 0.2), 2),
            "vibration": round(1.7 + 0.18 * sin(hour * 0.8), 2),
            "gate_position": round(36 + 2.5 * sin(hour * 0.2), 1),
            "turbine_output": round(82 + 8 * sin(hour * 0.31 + 0.8), 1),
            "water_temperature": round(12.4 + 0.6 * sin(hour * 0.12 - 0.5), 2),
            "turbidity": round(3.2 + 0.55 * sin(hour * 0.26 + 0.4), 2),
        }
        for key, value in values.items():
            series[key].append({"time": timestamp.isoformat(), "value": value})

    metrics = []
    for key, label, unit, group in METRIC_DEFINITIONS:
        points = series[key]
        first = points[0]["value"]
        latest = points[-1]["value"]
        change = round(latest - first, 3)
        trend = "rising" if change > 0 else "falling" if change < 0 else "steady"
        metrics.append(
            {
                "key": key,
                "label": label,
                "unit": unit,
                "group": group,
                "current": latest,
                "change_24h": change,
                "trend": trend,
                "series": points,
            }
        )

    flow_difference = metrics[0]["current"] - metrics[1]["current"]
    return {
        "generated_at": current_time.isoformat(),
        "source": "synthetic demonstration data",
        "safety_notice": SAFETY_NOTICE,
        "metrics": metrics,
        "observations": [
            {
                "kind": "information",
                "title": "Descriptive flow comparison",
                "detail": (
                    f"Latest inflow minus total release is {flow_difference:.1f} m³/s. "
                    "This is not a storage balance; reservoir geometry, routing, and other terms are not modeled."
                ),
            },
            {
                "kind": "information",
                "title": "Trends are not limits",
                "detail": "Values show a 24-hour synthetic trend. No site-specific operating or safety thresholds are configured.",
            },
            {
                "kind": "information",
                "title": "Camera events are simulated",
                "detail": "No live video or identifiable people are processed in this prototype.",
            },
        ],
        "maintenance": [
            {
                "asset": "Intake screen A",
                "task": "Example inspection record",
                "due_in_days": 4,
                "status": "scheduled",
            },
            {
                "asset": "Downstream sensor S-04",
                "task": "Example calibration record",
                "due_in_days": 11,
                "status": "planned",
            },
            {
                "asset": "Spillway camera C-02",
                "task": "Example lens-cleaning record",
                "due_in_days": 18,
                "status": "planned",
            },
        ],
        "camera_events": [
            {
                "camera": "Spillway overview (simulated)",
                "time": (current_time - timedelta(minutes=14)).isoformat(),
                "event": "Possible debris near the waterline",
                "status": "demo event — operator review required",
            },
            {
                "camera": "Tailrace channel (simulated)",
                "time": (current_time - timedelta(minutes=47)).isoformat(),
                "event": "Water surface visible; no sample event",
                "status": "demo event",
            },
        ],
        "simulated_controls": {
            "gate_position_pct": 36.0,
            "turbine_load_pct": 72.0,
        },
        "control_boundary": "Simulation only: requests change in-memory demo values and are never transmitted.",
    }


def api_response(path: str, now: datetime | None = None) -> tuple[int, dict[str, Any]]:
    if path == "/api/health":
        return 200, {"status": "ok", "mode": "synthetic-simulation"}
    if path != "/api/overview":
        return 404, {"error": "Not found"}
    return 200, build_demo_data(now)
