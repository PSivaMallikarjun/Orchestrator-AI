from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from threading import Lock
from typing import Any


class DemoSimulation:
    def __init__(self) -> None:
        self._lock = Lock()
        self._controls = {
            "gate_position_pct": 36.0,
            "turbine_load_pct": 72.0,
        }
        self._events: list[dict[str, Any]] = []

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "controls": dict(self._controls),
                "events": [dict(event) for event in self._events],
            }

    def simulate_request(self, payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")
        channel = payload.get("channel")
        value = payload.get("value")
        if channel not in self._controls:
            raise ValueError("Unknown demo channel.")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Demo value must be a finite number.")
        try:
            is_finite = isfinite(float(value))
        except OverflowError:
            is_finite = False
        if not is_finite:
            raise ValueError("Demo value must be a finite number.")
        if not 0 <= value <= 100:
            raise ValueError("Demo value must be between 0 and 100 on the illustrative UI scale.")

        with self._lock:
            previous = self._controls[channel]
            self._controls[channel] = float(value)
            event = {
                "time": datetime.now(timezone.utc).isoformat(),
                "channel": channel,
                "previous_demo_value": previous,
                "requested_demo_value": float(value),
                "result": "SIMULATED ONLY — NOT TRANSMITTED",
                "command_sent": False,
            }
            self._events.insert(0, event)
            self._events = self._events[:20]
            return dict(event)
