# Orchestrator-AI

A local hydro-operations dashboard prototype covering synthetic water-flow, structural-monitoring, control, maintenance, environmental, and water/asset camera examples.

## Run locally

Requirements: Python 3.10+; no third-party packages required.

```powershell
python -m orchestrator
```

Open <http://127.0.0.1:8000>. To choose a different local port:

```powershell
python -m orchestrator --port 8080
```

The server binds only to a loopback address, makes no outbound calls, and reads no plant, SCADA, PLC, or camera systems.

## Prototype contents

- 24 synthetic hourly samples for inflow, release, downstream flow, reservoir level, displacement, seepage, vibration, gate position, turbine output, water temperature, and turbidity.
- A dashboard with grouped metric cards and a trend explorer.
- A temporary, in-memory control-request simulator. Requests update only demo state and are never sent to any device.
- A rule playground for one-off comparisons against synthetic values. It creates no real alarm and stores no threshold.
- Example maintenance records, synthetic camera observations, and a generated camera illustration. No live video or identifiable people are processed.
- Read-only JSON endpoints at `/api/overview` and `/api/health`, plus the isolated `/api/simulation/commands` demo endpoint.

## Safety boundary

Every displayed reading, control value, event, camera scene, and rule is synthetic. The demo has no real control connection and no site-specific thresholds. It is not a hydraulic model, structural-integrity assessment, environmental compliance tool, alarm system, or operational system. Do not use it to operate equipment or make safety decisions.

Any real deployment would require qualified engineering and safety review, validated site data and models, facility-approved limits, cybersecurity assessment, access controls, auditability, fail-safe design, and applicable regulatory approvals. This repository intentionally does not implement production PLC/SCADA writes or live video access.

## Tests

```powershell
python -m unittest discover -s tests
```
