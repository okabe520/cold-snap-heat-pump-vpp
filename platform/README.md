# VelaGrid VPP Studio

A personalized heat-pump reward platform using the shared 180-household optimization engine.

## Launch

Double-click [START_PLATFORM.bat](START_PLATFORM.bat), or run from the repository root:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B platform\launch.py
```

The preferred address is **http://127.0.0.1:8768/**. The launcher reuses a server only when it belongs to this checkout; otherwise it selects an available port. Set `VELAGRID_PORT` to choose a preferred port.

A fresh checkout restores three published V3 trajectory snapshots into `platform/work/`, regenerates their display tables and validates physical residuals without optimizing again. Install the root requirements in a project-local environment, with package caches and temporary directories on the project drive.

## Shared scenario

My Savings, Overview, Households, Network, Trade-offs, Model and Export use the same selected result. Scenario changes synchronize the enrolled home's solved preferences and financial results. Editing comfort inputs hides the previous personal preview until another solve completes.

Households displays each home's acceptable indoor-temperature interval in its table, detail and temperature chart. Physical thermostat bounds remain separate from indoor-air bounds.

Trade-offs compares results only when household inputs, comfort limits, baselines, equipment inputs, feeder inputs and fixed/linear rewards match. Beta and gamma may vary. Total DR rewards include participation; the optimization objective remains variable rewards plus weighted discomfort.

## My Savings

1. Select **Auto-Detect My Home** for the enrolled H001 profile.
2. Set preferred, minimum and maximum indoor temperatures in °F or °C.
3. Select **Optimize My Savings** to run the full 180-home/network model.
4. View rewards, signed bill savings, heating, thermostat commands and indoor temperatures.

The active [economic schedule](../config/emergency_parameters.json) sets participation at $1, linear reward at $1.50/kWh, beta at $1.25/kWh² and gamma at $1.3480869982463206/(°C²h). The $0.305/kWh retail rate affects bill-savings reporting only.

## Model

Equations use locally hosted KaTeX. The A/B/C table reads the selected result's actual inputs; varying resistance and thermal mass appear as ranges.

Heat-pump charts use outdoor temperature on the horizontal axis. Four data points come from [the original manufacturer extraction](../data/original/hp_source_test_points.csv). Both electrical and thermal maxima use existing archetype scale factors; COP is their ratio. Lines connect the source points without generating additional points or extrapolated values. A/B/C COP coincides because the same factor scales both maxima. Event weather has its own time-series chart.

## Implementation

| File | Role |
|---|---|
| customer.py | Profile, preference validation and input preparation |
| bridge_worker.py | Full-model solve and residual validation |
| snapshots.py | Restore published trajectories for first launch |
| server.py | Loopback API, jobs and export |
| adapter.py | Selected inputs, results and comparison grouping |
| web/model.js | Equations, household parameters and equipment source points |
| web/economics.js | Matched comparisons and current reward curves |
| web/vendor/katex/ | KaTeX 0.16.22 browser assets and MIT license |

Export includes the selected trajectories, actual input/configuration snapshots and regenerated baseline. Customer exports include submitted preferences. Generated data, logs and caches stay under `platform/work/`. The optimization engine remains in `src/`.

See the [root README](../README.md) and [V3 analysis](../reports/V3_DUAL_SENSITIVITY_ANALYSIS.md) for reproduction.

## Screenshots

[Customer results](screenshots/customer-review/results.jpg) · [Overview](screenshots/overview.jpg) · [Households](screenshots/households.jpg) · [Network](screenshots/network.jpg) · [Trade-offs](screenshots/tradeoffs.jpg) · [Model equations](screenshots/model-review/model.jpg) · [Heat-pump curves](screenshots/model-review/equipment.jpg)
