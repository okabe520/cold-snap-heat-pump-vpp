# Cold-Snap Residential Heat-Pump Peak Flattening

This repository contains the midterm-frozen optimization framework for a course research project on autonomous residential heat-pump control during extreme cold events in ISO New England. It demonstrates local rolling model predictive control (MPC), explicit comfort tradeoffs, passive population aggregation, and a separate system-evaluation layer. The current house and heat-pump model is a simplified placeholder; a high-fidelity building-model workflow is being developed independently. This is an optimization-side midterm research snapshot, with preliminary numerical results rather than a final research conclusion.

## Research Question

**Can individually controlled residential heat pumps use limited building thermal flexibility to reduce short-duration winter peak demand without centralized coordination and without unacceptable comfort loss?**

Each home acts independently using its own state, comfort settings, control constraints, and weather forecast. We examine whether these local actions, aggregated after execution, reduce coincident residential portfolio peaks. This separates a controller's decision problem from a researcher's later assessment of the combined outcome.

## Why ISO New England?

The study uses an ISO-NE cold-snap setting to examine heating demand under winter stress. Its frozen evaluation window is January 25, 2026, 12:00–18:00 EST. Boston Logan observations provide a station-level outdoor-temperature proxy, while regional load supplies a normalized background shape. This regional context motivates the experiment; it does not make the hypothetical population a representative housing-stock model or convert per-house results into ISO-NE-wide impact estimates.

The window and processed inputs were selected and frozen before local optimization. This snapshot reuses them without new weather selection, source downloads, parameter searches, or additional scenarios. Data-source references are retained in [`data/frozen_inputs.json`](data/frozen_inputs.json).

## System Concept

```mermaid
flowchart TD
    W[Weather forecast] --> C[Independent local controller]
    S[Own house state and comfort settings] --> C
    C --> U[Heating setpoint]
    U --> M[Dynamic house / heat-pump model]
    M --> P[Executed heating electric power]
    M --> S
    P --> A[Passive aggregation across homes]
    A --> E[Residential portfolio evaluation]
    B[Researcher-added background load] --> E
```

There is no feedback from aggregation or evaluation to local controllers. A home is not asked to track an aggregate target or respond to a centrally identified peak time.

## Control Architecture

The three strategies share the same model interface and execution path:

| Strategy | Current behavior | Future weather used? |
|---|---|---|
| Fixed | Hold the heating setpoint at 21°C | No |
| Simple | Hold 20.515°C, using the frozen comfort-matched setback δ = 0.485°C | No |
| Rolling MPC | Optimize a six-hour heating-setpoint trajectory and execute its first action | Yes |

The optimized control is **heating setpoint**, not delivered heat, compressor speed, or electric power. HVAC availability is represented in the interface but fixed **ON**. The cooling setpoint is fixed at 26°C and ignored by the heating-only Dummy model. Direct power-limit and compressor-command controls remain unsupported; no binary availability optimization is introduced.

Each house has separate execution and prediction model instances. States remain opaque to the optimizer: the model supplies cloning, observation, and stepping operations. Named weather features, declared units, and capabilities allow future adapters to expose richer inputs without inserting building physics into the MPC core.

## Information Available to the Controller

Controllers may use:

- Their own complete state and local model.
- Local comfort preferences, flexibility, and control constraints.
- Weather forecasts; Fixed and Simple receive only current weather through the shared execution interface.

They do **not** receive future ISO-NE load, background load, other homes' states or actions, system peak time, evaluation endpoint, prices, or a central dispatch signal. The researcher adds background only after independent house execution and aggregation. The portfolio result therefore reflects passive aggregation of local behavior rather than coordinated system optimization.

## Comfort and Peak Objective

Comfort flexibility is an explicit resource with a cost. The preferred indoor temperature is 21°C, with a hard comfort envelope of 20–22°C. Heating-setpoint bounds are 19–23°C; these differ from the indoor-temperature limits enforced on predicted and executed states.

For the current α = 0.4 configuration, the MPC objective is

```math
J = \alpha\frac{z}{P_{\mathrm{ref}}}
  + (1-\alpha)\frac{1}{H}\sum_{k=1}^{H}
    \left(\frac{T_{k}-21^\circ\mathrm{C}}{1^\circ\mathrm{C}}\right)^2,
\qquad z\geq P_{\mathrm{heating},k}.
```

Here, $z$ bounds total heating electric power over the horizon, and $P_{\mathrm{ref}}$ is each house type's frozen Fixed-baseline peak. The penalty uses predicted interval-end temperatures. The controller trades peak power against deviation from the preferred temperature while preserving hard comfort constraints. Energy is reported separately and is not an additional objective term. SLSQP, its numerical settings, and the absence of ramp or terminal constraints remain unchanged.

## Rolling MPC

The control interval is **15 minutes** and the prediction horizon is **6 hours**: 24 future actions per optimization. Every 15 minutes, the controller:

1. Observes the current local state.
2. Receives the next six hours of weather.
3. Optimizes future heating setpoints under comfort and control constraints.
4. Executes only the first 15-minute action.
5. Updates the state and repeats.

The weather tape extends beyond the evaluation window so the final decision still receives a complete horizon. Planning does not end at the evaluation boundary. Only executed trajectories are retained; full rolling prediction arrays are regenerated during a run rather than archived.

## Population and System Evaluation

Four hypothetical house types represent differences in insulation, thermal capacitance, and heat-pump performance. Each has a 25% population weight and 100% smart-control adoption. These are illustrative parameters, not calibrated regional archetypes.

Completed powers are aggregated on an aligned time grid. A separate background provider uses regional-load normalization for shape and RECS non-space-heating electricity for the per-house scale. Portfolio total power is heating aggregate plus background. Reported power and energy are **per-house equivalents for a hypothetical residential portfolio**, not total regional demand.

Comfort RMS averages squared deviations within each home's 24 executed end states, weights across homes, and then takes the square root. It is not RMS of a population-average temperature. Maximum deviation is the largest home/end-state deviation; hard violations count home trajectories with any envelope violation, including the initial state.

## Current Model Status

The repository uses a simplified placeholder house/heat-pump model to exercise the architecture, rolling execution, comfort formulation, information boundaries, aggregation, and evaluation workflow. Its thermal parameters, COP response, and equipment behavior are not validated representations of real New England homes.

The standard objective field is **total heating electric power**. In the Dummy model it equals the original HP-power field because detailed component physics is absent. The implementation does not fabricate compressor, fan, backup, or defrost measurements.

A separate workflow is developing high-fidelity residential and heat-pump models using OpenStudio HPXML / EnergyPlus. Those models and datasets are not included or integrated here. Interface readiness should not be interpreted as physical validation.

## Preliminary Results

| Strategy | Heating peak (kW/house) | Portfolio total peak (kW/house) | Portfolio peak reduction | Comfort RMS (°C) |
|---|---:|---:|---:|---:|
| Fixed | 3.353148 | 4.084800 | 0.0000% | 0.000000 |
| Simple | 3.099723 | 3.837538 | 6.0532% | 0.417855 |
| Rolling MPC | 3.119344 | 3.850996 | 5.7238% | 0.415810 |

MPC's portfolio peak-reduction increment relative to Simple is approximately **−0.3295 percentage points**. These are preliminary results from the simplified placeholder model. Complex predictive control does not automatically outperform a well-designed simple local controller under this simplified setup; the comparison must be revisited after high-fidelity integration. Similar RMS values do not imply identical temperature service, and the difference is not a causal attribution of forecasting's value.

![Heating electric power comparison](results/figures/02_heating_power.png)
![Portfolio total-load comparison](results/figures/03_portfolio_total.png)
![Indoor temperatures and comfort envelope](results/figures/04_indoor_comfort.png)

The [result summary](results/MIDTERM_RESULTS_SUMMARY.csv) includes heating and portfolio energy, maximum deviation, violations, and mean final temperature. See [MIDTERM_RESULTS.md](results/MIDTERM_RESULTS.md) for definitions and the complete comparison.

## Repository Structure

```text
run_midterm_demo.py       Single entry point
runtime/                 Interfaces, controllers, MPC, model adapter,
                         aggregation, evaluation, and result export
config/                  Frozen midterm configuration
data/                    One weather/background input with provenance
results/                 Executed trajectories, summaries, and four figures
templates/               Report text separated from runtime logic
tests/                   Seven core smoke, interface, and regression checks
verification/            Reproducibility and dependency-audit evidence
docs/                    Model-interface and future-integration contracts
```

The flat runtime layout preserves validated imports and avoids an algorithm refactor for archival purposes. The repository does not contain the full development history, parameter sweeps, a Python environment, historical ZIPs, or external high-fidelity files.

## Quick Start

Validated environment: **Python 3.12.14**, with three direct dependencies pinned in `requirements.txt`. From the cloned repository root, create a local environment:

```bash
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS/Linux or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell, then run:

```bash
python -m pip install -r requirements.txt
python run_midterm_demo.py
```

No historical script is required. The entry runs all strategies, aggregates, evaluates background, regenerates outputs, and checks the fixture. A full run contains 96 MPC replans and normally takes a few minutes. It uses local inputs without network access; installation is the only step requiring downloads.

Outputs go to `results/`, with verification records in `verification/`. Matplotlib uses the noninteractive Agg backend and project-local `.cache/matplotlib`, ignored by Git. The default command requires no system-user font-cache path.

## Reproducibility

[`MIDTERM_EXPECTED_RESULTS.json`](results/MIDTERM_EXPECTED_RESULTS.json) is the independent reference fixture for the three-strategy comparison and executed arrays. A run fails if results drift beyond the absolute tolerance of 1e−6; rerunning does not rewrite the fixture. Run the core suite with:

```bash
python -m unittest discover -s tests -p test_midterm_regression.py -v
```

The seven checks cover imports, baseline execution, an MPC plan/first-step execution, interface sanity, cloning/information boundaries, frozen inputs, and full single-entry regression. Clean-run acceptance compares **69 summary fields and 45 trajectory arrays**, with **maximum numerical difference 0** in the validated environment. Different platform libraries may produce small differences, so the tolerance remains explicit.

Inputs and modules are local to the repository. Dependency auditing remains enabled, separating installed-library resources and optional caches from project inputs. NOAA-derived weather, EIA regional-load data, and RECS scaling references remain in input metadata and provenance notes.

## Current Limitations

- Simplified placeholder building and HVAC physics.
- Retrospective perfect forecast; no forecast uncertainty.
- One frozen cold-snap evaluation setup.
- Approximate background and hypothetical population parameters.
- No centralized coordination or system-aware dispatch.
- No validated EnergyPlus-derived dynamic surrogate connected yet.
- Results are not ISO-NE-wide impact estimates.

## Planned High-Fidelity Integration

The intended path is high-fidelity EnergyPlus modeling, followed by dynamic data and a reduced-order / surrogate model, then a standard `DynamicHouseModel` adapter into this framework. No final surrogate family is selected or claimed.

The goal is to replace the Dummy Adapter and initialization/configuration wiring without rewriting the MPC core. External models must provide complete initial states, reliable cloning, declared weather features and controls, correct total-heating-power outputs, units/time semantics, and validation evidence. The current runner requires compatible prediction/execution states, 15-minute average power, and boundary temperatures. A complete EnergyPlus run is not directly step-compatible; non-smooth surrogate behavior still needs numerical evaluation.

See the [interface contract](docs/MODEL_INTERFACE_CONTRACT.md) and [integration notes](docs/FUTURE_SURROGATE_INTEGRATION.md). The [method summary](MIDTERM_METHOD_SUMMARY.md) and [technical status](MIDTERM_TECHNICAL_STATUS.md) provide detail without expanding this landing page into a development log.

## Project Status

**Midterm optimization snapshot: frozen and reproducible.** Research parameters, algorithms, and numerical conclusions remain fixed. High-fidelity integration is a separate future step.

Private course-research repository; redistribution/licensing not yet determined. No open-source license is assigned by this snapshot.
