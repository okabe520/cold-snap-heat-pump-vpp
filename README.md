# Residential Heat Pump VPP Optimization During a New England Cold Snap

**Version 2 — centralized, deterministic, six-hour open-loop optimization.** This repository coordinates 180 residential heat pumps to meet a fixed cumulative demand-response requirement while accounting for household comfort, compensation and a modeled distribution network.

The active implementation is Version 2. The former rolling MPC prototype is available in [Git history](https://github.com/okabe520/cold-snap-heat-pump-vpp/tree/midterm-final), rather than as a competing execution path. The repository's existing visibility is unchanged.

## Interactive platform

The local [VelaGrid VPP Studio](platform/README.md) adds a personalized household reward preview using the same 180-home optimization engine. The winter schedule and three customer comfort inputs extend the solver's configuration. Accepted V2 results and the portfolio, household, network, economic–comfort and model-input views remain available under Advanced Analytics. The customer-platform extension was reviewed locally and approved for GitHub publication on November 18, 2026.

After installing the pinned dependencies, run from the repository root:

```text
python -B platform/launch.py
```

On Windows, double-click [platform/START_PLATFORM.bat](platform/START_PLATFORM.bat). Open `http://127.0.0.1:8768/`. The platform uses the existing root model and data; new solves write to ignored `platform/work/runs/`. The launcher uses the project-local environment when present. See the [local review results](reports/customer_review.md) for compensation, baseline and feasibility checks.

![VelaGrid VPP Studio](platform/screenshots/overview.jpg)

## Motivation and scope

Extreme cold can concentrate electric heating demand in New England. A virtual power plant can coordinate thermostat commands across households, using their thermal flexibility to provide a specified reduction while keeping temperatures and network operation within modeled limits.

This is a reproducible course research model, not an operational ISO-NE product or a calibrated representation of a Massachusetts feeder. Historical regional load and Boston weather inform the scenario; the network is a standard test feeder, and the residential parameters and compensation contract include explicit research assumptions.

## Optimization architecture

```mermaid
flowchart LR
    V[Central VPP optimization] --> S[Household thermostat setpoints]
    S --> P[Local heat pump controller: electrical input]
    W[Fixed outdoor-temperature series] --> P
    P --> Q[Thermal output: COP times electrical input]
    Q --> B[Household 2R2C air and thermal-mass dynamics]
    B --> C[Comfort and terminal constraints]
    P --> N[Nodal active and reactive loads]
    N --> F[33-bus LinDistFlow: voltages and branch capacities]
```

The heat pump model converts thermostat commands and sensed/free-drift temperatures into electrical input, then converts electricity to heat using manufacturer-derived performance curves. The building model describes how that heat, outdoor conditions and internal/solar gains change air and thermal-mass temperatures. Electrical power is constrained by this thermostat response; it is not an unconstrained direct dispatch command.

All 24 commands are planned once from fixed inputs. There are no rolling updates, forecast-error corrections or MPC execution loops.

## Objective and constraints

For each household, event net reduction is

$$E_{\mathrm{red},i}=\Delta t\sum_{t=0}^{23}(P^{\mathrm{base}}_{i,t}-P^{\mathrm{HP}}_{i,t}),\qquad r_i=\max(E_{\mathrm{red},i},0).$$

The VPP minimizes

$$J=\sum_i\left(c_0r_i+\frac{\beta}{2}r_i^2\right)+\gamma_C\Delta t\sum_i\sum_{t=1}^{24}(T_{a,i,t}-T^{\mathrm{base}}_{a,i,t})^2.$$

The first term is actual modeled compensation. The second is a monetary-equivalent discomfort penalty, **not a cash payment**. Positive-net-reduction epigraph variables preserve convexity.

The model enforces:

- Household-specific exact-ZOH 2R2C dynamics, thermostat response, and electrical-to-thermal conversion.
- Heat pump input between zero and the preserved temperature-dependent maximum.
- Thermostat commands and indoor air temperatures within **64.4–72.5°F** (18–22.5°C).
- Terminal air temperature within **±1°F** (±5/9°C) of the household's corresponding baseline. Thermal-mass temperature has no terminal recovery constraint.
- Total net reduction of at least **5% of baseline HVAC energy**.
- At every interval, **aggregate controlled HVAC power ≤ aggregate baseline HVAC power**. Individual households may temporarily exceed their own baselines.
- Nodal P/Q balance, lossless LinDistFlow, **0.90–1.05 pu** voltage bounds, and the original apparent-power branch limits.

The objective is convex quadratic, building/controller equations and the aggregate cap are linear, and branch capacities are second-order-cone constraints. Implementation: [optimization.py](src/optimization.py), [heat_pump_model.py](src/heat_pump_model.py), [building_model.py](src/building_model.py), and [feeder_model.py](src/feeder_model.py).

## Numerical scenario

| Item | Accepted Version 2 configuration |
|---|---|
| Event | January 25, 2026, 12:00–18:00 EST (17:00–23:00 UTC) |
| Resolution | 24 intervals × 15 minutes |
| Portfolio | 180 households: A/B/C = 90/54/36; fixed household-to-bus mapping |
| Network | Baran–Wu/MATPOWER 33-bus radial test feeder; 32 closed branches |
| Electrical bases | 12.66 kV line-to-line; 10 MVA total three-phase |
| Branch capacities | Original five designated main branches: 6.0 MVA; remaining 27: 2.6 MVA; synthetic assumptions |
| Initial states | Each household's air and mass temperatures equal its own normal setpoint; identical baseline/control initialization |
| Uncertainty | Fixed retrospective inputs; no forecast uncertainty |
| Requirement | Fixed 5% of the newly computed heterogeneous six-hour baseline |

### Three improvements over Version 1

1. **Increasing marginal compensation.** Uniform linear compensation became effectively constant when the reduction task bound and all household net reductions were positive. Version 2 uses marginal payment $c_0+\beta r_i$ and total payment $c_0r_i+\beta r_i^2/2$, making expenditure depend on allocation across households.
2. **Household heterogeneity.** Only normal thermostat preference, external thermal resistance and internal thermal-mass capacitance vary within each archetype. Normal temperature follows a truncated normal with center **68°F**, standard-deviation parameter **0.9°F**, and bounds **66.2–69.8°F**; internally this is $TN(20,0.5^2;19,21)$ in °C. External resistance is the archetype value times $1+U(-0.15,0.15)$; thermal-mass capacitance uses $1+U(-0.20,0.20)$. Seed **20261114** is fixed, and the accepted [180-house realization](data/processed/heterogeneous/houses_180.csv) and baseline trajectories are preserved. All other type-specific physical parameters remain unchanged.
3. **Aggregate power cap.** The per-interval cap prevents event-period portfolio demand above baseline while preserving the cumulative task and bilateral terminal air-temperature condition. It does not establish that rebound is absent after 18:00.

These distributions are transparent research assumptions informed by available sources, not fitted New England population statistics. The quadratic household compensation is a research contract, not a claim about an implemented utility tariff. See [DATA_SOURCES.md](DATA_SOURCES.md).

Exact calibration is stored in [economic_parameters.json](config/economic_parameters.json):

| Parameter | Accepted value |
|---|---:|
| Base marginal compensation, $c_0$ | 0.50 USD/kWh |
| Reference household reduction | 1.1987243264677636 kWh |
| Marginal compensation at that reference | 1.00 USD/kWh |
| Compensation curvature, $\beta$ | 0.41711008024116053 USD/kWh² |
| Comfort weight, $\gamma_C$ | 0.4495216224254114 USD/(°C²·h) |
| Equivalent Fahrenheit comfort weight, $\gamma_F$ | approximately 0.138741241489 USD/(°F²·h) |

The reference reduction is the mean per-household share of the 5% task. It is a calibration anchor, not a requirement that every household provide the same amount.

## Main results

Accepted [main summary](results/tables/main_5pct/summary.json), from the full 180-household network-constrained CLARABEL solve:

| Metric | Version 2 |
|---|---:|
| Baseline HVAC energy | 4,315.41 kWh |
| Controlled HVAC energy | 4,099.64 kWh |
| Net reduction | 215.77 kWh |
| Reduction percentage | 5.00% |
| Actual compensation | $162.39 |
| Comfort metric | 663.989 °F²·h (204.935 °C²·h) |
| Weighted comfort penalty, monetary equivalent | $92.12 |
| Total objective | $254.51 |
| Minimum bus voltage | 0.916307 pu |
| Maximum branch loading | 72.52% |
| Aggregate power rebound above baseline within event | 0 kW, within numerical tolerance |
| Solver status | Optimal |

Temperature presentation is converted consistently: $T_F=1.8T_C+32$, $\Delta T_F=1.8\Delta T_C$, $J_{\mathrm{comfort},F}=3.24J_{\mathrm{comfort},C}$, and $\gamma_F=\gamma_C/3.24$. Thus the weighted penalty is unchanged. The solver, CSV/NPZ results and original technical plots retain their explicitly labeled Celsius/SI units.

![Aggregate HVAC power with and without the cap](results/figures/01_aggregate_power.png)

### Findings and their limits

- The portfolio met the fixed task. Heterogeneity produced differentiated household allocations and controls; it does not by itself prove that heterogeneity lowers cost.
- Nonlinear compensation created an allocation-dependent economic–comfort trade-off. At fixed default β, raising γ from 0.5× to 2× changed the controls, but improved the unweighted comfort metric by only about **0.50%**. This is a modest effect.
- The cap removed approximately **43.94 kW** of event-period above-baseline rebound present in the otherwise identical no-cap comparison. Mean air-temperature recovery began at 17:30 rather than 17:45 EST under the report's stated recovery definition.
- Modeled voltages and branch loadings remained safe. **Network constraints were inactive in these scenarios**; they were not tightened to manufacture congestion.
- Terminal air temperatures remained within the allowed baseline-relative band; thermal-mass deficits and post-event recovery remain limitations. Results are six-hour event reductions, not a demonstrated full-day energy saving.

![Economic–comfort sensitivity](results/figures/06_economic_comfort_tradeoff.png)

The completed experiment set contains **12 unique scenarios**: the 3×3 β/γ grid including the main scenario, plus linear-compensation, homogeneous-household and no-cap comparisons. All returned `optimal` and passed saved-trajectory physical checks. The homogeneous comparison uses its own baseline and 5% task; direct cash comparisons across different β values also change the payment contract. [Focused comparisons](results/tables/focused_comparisons.csv) include a common-contract revaluation to separate this effect from allocation changes.

For non-main scenarios, the existing implementation first solves a network relaxation and checks every original voltage and branch limit. A feasible relaxation optimum is also optimal for the full problem within numerical tolerance; otherwise the code falls back to the full network SOCP. Every scenario still explicitly represents all 180 households. The main scenario was solved directly with all network constraints.

## Reproduction

Use **Python 3.11** and the pinned [requirements](requirements.txt). The accepted project ran with CVXPY 1.5.3 and CLARABEL 0.9.0. Work from a writable checkout, preferably on a data drive such as F:. No keys, private services or downloads are needed after dependency installation.

```text
python -m venv .venv
# Activate .venv using the normal command for your operating system.
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install --cache-dir ./work/pip-cache -r requirements.txt
```

Re-solve the main scenario, including the full 180-household network model:

```text
python -B run.py --mode main --force
```

Reproduce the economic grid and the three focused comparisons, and regenerate the report and figures:

```text
python -B run.py --mode all --force
```

Regenerate the eight figures and the full technical report **from the accepted results, without optimization**, or verify saved trajectories:

```text
python -B run.py --mode report
python -B verify.py
```

Without `--force`, `main`/`all` reuse existing scenario summaries. Use `--force` when an actual new solve is intended. The accepted main solve took about 225 seconds on the original machine; this is not a hardware-independent runtime claim. No optimization campaign was rerun for this repository publication.

`run.py` directs its temporary files and Matplotlib cache to `work/` inside the checkout. That directory and `.venv/` are ignored. The frozen household CSV is reused on later runs; no scenario resamples households. If recreating inputs in a fresh directory, the fixed seed generates the same realization. Technical outputs use time indices 0–23 for intervals and 0–24 for states.

## Repository map

```text
run.py, verify.py          Entry point and saved-result physical checks
platform/                 VelaGrid UI, result adapters and isolated solver jobs
src/                      Input preparation, baseline, physical models,
                          convex optimization, result export and plotting
config/                   Accepted physical/scenario and economic settings
data/original/            Compact original weather/solar/feeder/performance
                          and ISO-NE PDF source snapshots
data/v1_reference/        Fixed V1 inputs and concise decision evidence
data/processed/           Heterogeneous and homogeneous inputs, per-house
                          matrices, HP coefficients, baselines and backgrounds
results/tables/           All 12 solved cases, controls, states, network outputs,
                          sensitivity tables and concise validation results
results/figures/          Eight accepted presentation figures
reports/                  Complete accepted Version 2 technical report
docs/DECISIONS.md         Curated research decisions and evidence boundaries
DATA_SOURCES.md           Source distinctions and parameter assumptions
```

The [complete technical report](reports/optimization_results_v2.md) is preserved in Chinese; this English README and the [decision log](docs/DECISIONS.md) provide the primary project overview. Each scenario includes 4,320 household-control rows, 4,500 state rows, 792 node-voltage rows and 768 branch-flow rows, plus arrays and summary tables.

The project does not model forecast error, three-phase imbalance, equipment defrost/backup heat, occupant opt-out, or event-aftercare. Baseline initialization, RC distributions, equivalent equipment scaling and branch ratings are research choices. ISO-NE load shape was digitized approximately from official figures; Boston weather is interpolated from observations; NASA solar is a gridded product. None makes the test feeder a measured New England distribution system. See [sources and assumptions](DATA_SOURCES.md) and [research decisions](docs/DECISIONS.md) before interpreting results operationally.
