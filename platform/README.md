# VelaGrid VPP Studio

An interactive interface for the completed Version 2 model: portfolio results, individual household schedules, the 33-bus feeder, economic–comfort comparisons and model inputs.

## Start

From the repository root, using Python 3.11:

```text
python -m pip install --cache-dir ./work/pip-cache -r requirements.txt
python -B platform/launch.py
```

On Windows, double-click [START_PLATFORM.bat](START_PLATFORM.bat). The interface opens at `http://127.0.0.1:8766/`.

## Workspace

| Page | Contents |
|---|---|
| Overview | Baseline/control power, cumulative reduction, temperatures, compensation, comfort and network metrics |
| Households | 180 homes, type filters, thermostat commands, electrical/thermal power, air/mass states, RC parameters and interval schedules |
| Network | 33 buses, 32 branches, voltage matrix, P/Q/S flows and timeline navigation |
| Trade-offs | Nine β/γ combinations, compensation curves and three focused comparisons |
| Model | Objective, constraints, household distributions, weather, solar and heat pump performance |

Choose a scenario in the header. The temperature switch converts temperatures, differences, comfort metrics and comfort weights consistently between °F and °C. **Export** downloads the selected results, inputs and actual scenario settings. **Run again** starts a new solve with the selected preset and adds its result to the scenario menu.

## Model integration

The platform reads the existing repository-root `src/`, `config/`, `data/`, `results/` and `reports/`. It does not contain a duplicate model tree.

- `adapter.py` reads accepted outputs without rewriting them.
- `bridge_worker.py` imports the original `load`, `simulate`, `VPPProblem`, `validate` and `save` functions from the root model.
- Each solve copies inputs into `platform/work/runs/<id>/` and writes all new results there. Original model files and accepted results remain untouched.
- `server.py` serves the interface on loopback and exposes the result, export and asynchronous job endpoints.

The solver, equations, parameters, 180-household population, fixed event, 5% task and selected scenario constraints are unchanged. Live runs use the original complete network formulation. Job polling has no 180-second browser deadline.

All runtime files, solver logs, temporary files and caches live in `platform/work/`, which Git ignores. There are no JavaScript package dependencies or external font/chart downloads.

![Portfolio overview](screenshots/overview.jpg)
