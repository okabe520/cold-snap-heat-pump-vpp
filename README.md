# VelaGrid VPP Studio — V3

VelaGrid VPP Studio is an interactive residential virtual power plant platform for personalized cold-snap demand response. It combines automated retrieval of enrolled home profiles, household comfort preferences, emergency-event compensation, centralized optimization of 180 heat pumps, a 33-bus distribution network, customer savings forecasts and advanced research analytics.

The platform provides a personalized customer workflow and an emergency compensation schedule through a shared deterministic optimization engine. The study uses a fixed historical New England event; its numerical assumptions and input processing are documented in [Data Sources](DATA_SOURCES.md).

## Platform preview and launch

![VelaGrid V3 personalized customer results](platform/screenshots/customer-review/results.jpg)

[Customer homepage](platform/screenshots/customer-review/home.jpg) · [Overview](platform/screenshots/overview-review/full-page.jpg) · [Households](platform/screenshots/household-review/temperature.jpg) · [Network](platform/screenshots/network.jpg) · [Shadow Prices](platform/screenshots/shadow-prices/full-page.jpg) · [Model](platform/screenshots/model-review/model.jpg) · [Heat-pump curves](platform/screenshots/model-review/equipment.jpg) · [Platform guide](platform/README.md)

With the dependencies installed, launch from the repository root:

```text
python -B platform/launch.py
```

On Windows, [START_PLATFORM.bat](platform/START_PLATFORM.bat) uses the project-local environment when available. Open **http://127.0.0.1:8768/**. New optimization inputs, logs and results are saved under the ignored platform/work/ directory.

## Personalized customer experience

1. **Auto-Detect My Home** retrieves an existing enrolled profile. The current implementation uses the fixed H001 record.
2. **Set My Comfort** accepts preferred, minimum and maximum indoor temperatures, with Fahrenheit as the initial display unit.
3. **Optimize My Savings** recomputes the baseline and solves the complete 180-household problem.
4. **See My Rewards** shows DR compensation, electricity bill savings, heating power, thermostat commands and indoor-temperature trajectories.

Personalization replaces one existing household's temperature preference and indoor comfort bounds. The population remains **180**. Its physical R/C parameters, heat-pump performance and network node stay fixed; the other 179 homes retain their preferences and physical inputs.

The preferred temperature updates the selected home's initial thermal states, controller feedforward and normal-operation baseline. The portfolio baseline and task are recalculated:

$$
E_{\mathrm{base,new}}=E_{\mathrm{base,old}}-E_{j,\mathrm{base,old}}+E_{j,\mathrm{base,new}},
\qquad E_{\mathrm{required,new}}=0.05E_{\mathrm{base,new}}.
$$

All 180 homes are jointly optimized again. The cap and terminal references use the updated baseline. Customer indoor bounds are distinct from the physical thermostat command limits.

## Optimization model

The event is **January 25, 2026, 12:00–18:00 EST**, with **24 fifteen-minute intervals**. The shared Python engine uses CVXPY and CLARABEL to solve a convex quadratic objective with affine thermal/control equations and second-order-cone feeder capacity constraints.

For signed net event reduction and positive compensated reduction,

$$
e_i=\Delta t\sum_{t=0}^{23}(P^b_{i,t}-P_{i,t}),\qquad r_i=\max(e_i,0),
$$

the allocation objective is

$$
\min J=\sum_i\left(c_0r_i+\frac{\beta}{2}r_i^2\right)
+\gamma\Delta t\sum_i\sum_{k=1}^{24}(T_{a,i,k}-T^b_{a,i,k})^2.
$$

The model enforces:

- Individual 2R2C air/mass dynamics with exact zero-order-hold discretization.
- Thermostat-mediated electrical input and temperature-dependent heat-pump conversion/capacity.
- Household-specific indoor limits and separate 18–22.5°C thermostat command bounds.
- At least 5% cumulative portfolio HVAC energy reduction.
- Aggregate HVAC power no greater than its updated baseline in every interval.
- Terminal air temperature within ±5/9°C (±1°F) of each home's updated baseline.
- Baran–Wu 33-bus LinDistFlow, 0.90–1.05 pu voltage limits and 6.0/2.6 MVA branch capacities.

All commands are planned once for the six-hour event. The feeder uses a benchmark topology, while the scenario's regional load shape and Boston weather come from the documented inputs.

## V3 compensation and accepted results

Actual household DR compensation is

$$
C_i(r_i)=F+c_0r_i+\frac{\beta}{2}r_i^2.
$$

| Parameter | V3 value |
|---|---:|
| Fixed participation reward F | USD 1/household/event |
| Initial marginal rate c0 | USD 1.50/kWh |
| Curvature beta | USD 1.25/kWh² |
| Comfort weight gamma | 1.348086998 USD/(°C²·h) |
| Residential retail electricity price | USD 0.305/kWh |

The [exact emergency configuration](config/emergency_parameters.json) and [parameter provenance](DATA_SOURCES.md#9-winter-emergency-compensation) retain the full precision and selection basis.

At a representative 1.2 kWh reduction, total DR compensation is **USD 3.70**, plus **USD 0.366** of bill savings. Bill savings use signed net reduction: total customer benefit is DR compensation plus 0.305 times e_i.

For the already enrolled 180 homes, the total fixed reward is constant. It is an actual payment, while the allocation objective includes only **variable compensation plus weighted discomfort**. The discomfort penalty is a monetary-equivalent objective term; retail bill savings are calculated afterward.

| Accepted V3 main result | Value |
|---|---:|
| Baseline HVAC energy | 4,315.407575 kWh |
| Required / achieved reduction | 215.770379 kWh / 5% |
| Variable compensation | USD 487.00 |
| Fixed participation payments | USD 180.00 |
| Total household DR compensation | USD 667.00 |
| Average household DR compensation | USD 3.71 |
| Weighted comfort penalty | USD 276.27 |
| Allocation objective, excluding fixed rewards | USD 763.27 |
| Minimum voltage / maximum branch loading | 0.916307 pu / 72.5158% |

These figures come from the [accepted numerical record](reports/customer_review_results.json) and [customer-platform validation](reports/customer_review.md).

## Lagrangian dual and sensitivity analysis

The [completed V3 technical analysis](reports/V3_DUAL_SENSITIVITY_ANALYSIS.md) derives the Lagrangian and KKT conditions, retains conic branch duals, validates three personalized cases and checks shadow prices through finite-difference perturbations.

| Default V3 constraint | Shadow value |
|---|---:|
| Cumulative DR requirement | 7.00605149 USD/kWh |
| Aggregate cap, 17:30–17:45 EST | 0.06906484 USD/kW |
| Aggregate cap, 17:45–18:00 EST | 1.03988293 USD/kW |
| Terminal air lower bounds | 2.71036–3.73595 USD/°C |
| Voltage and branch-capacity constraints | Approximately zero |

Increasing the required reduction raises the optimized objective locally by the DR multiplier. Relaxing an interval cap or terminal lower requirement reduces it at the corresponding multiplier, with the stated units and sign conventions. These are internal optimization sensitivities, not market-clearing electricity prices.

The DR central finite difference is **7.00605148 USD/kWh**. Cap and terminal one-sided finite-difference errors are about **0.397%** and **0.099%**, respectively. Default, lower-preference and narrower-comfort cases all passed physical, comfort, task, cap, terminal and feeder checks. Numerical tables accompany the report.

## Advanced Analytics

The customer workflow and research views use the same engine:

| View | Contents |
|---|---|
| Overview | Portfolio power, interval power reduction, total VPP payout, baseline temperature deviations and network metrics |
| Households | Preferred temperatures, individual comfort limits, physical inputs, rewards and focused temperature trajectories |
| Network | 33-bus topology, voltage, branch flows and interval navigation |
| Shadow Prices | DR marginal costs, interval cap duals, household terminal multipliers, network duals, finite-difference validation and LaTeX KKT details |
| Model | LaTeX equations, actual A/B/C parameters, operating bounds and heat-pump source points versus outdoor temperature |

All pages and exports share the selected scenario. Fahrenheit/Celsius switching updates temperatures, comfort metrics and their coefficients together. Shadow Prices uses the exact selected published dual-analysis case; other runs show an unavailable state. The Model page renders the objective in LaTeX and plots the four original heat-pump performance points against outdoor temperature, using the existing A/B/C equipment scaling.

The launcher restores published solved trajectories on first launch, without rerunning optimization. It recognizes servers from the same checkout and selects another available port when a different copy is already running. New personalized solves use the current emergency schedule.

## Installation and reproduction

Use a writable checkout on a data drive. The V3 validation environment used Python 3.12.14, CVXPY 1.5.3 and CLARABEL 0.9.0; dependencies are pinned in [requirements.txt](requirements.txt). A Windows PowerShell setup keeps the environment and installation cache in the checkout:

```powershell
New-Item -ItemType Directory -Force work\tmp, work\pip-cache | Out-Null
$env:TEMP = (Resolve-Path work\tmp).Path
$env:TMP = $env:TEMP
python -m venv work\venv
.\work\venv\Scripts\python.exe -m pip install --cache-dir work\pip-cache -r requirements.txt
.\work\venv\Scripts\python.exe -B platform\launch.py
```

Use the customer workflow for a personalized solve. To reproduce the emergency main case and its linear-payment and doubled-comfort-weight comparisons:

```powershell
.\work\venv\Scripts\python.exe -B scripts\run_emergency_checks.py
```

These runs write isolated outputs under platform/work/. The [validation report](reports/customer_review.md) records the accepted results. Run the focused customer-input checks with:

```powershell
.\work\venv\Scripts\python.exe -B tests\test_customer_inputs.py
```

The [analysis script](scripts/v3_dual_analysis.py) uses the shared solver's constraint references and zero-default perturbation parameters. Recompute the three personalized cases, KKT checks and four finite-difference experiments with:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B scripts\v3_dual_analysis.py --case all
```

To rebuild the [dual report](reports/V3_DUAL_SENSITIVITY_ANALYSIS.md) from the supplied results without optimization:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B scripts\build_v3_dual_report.py
```

## Repository navigation and sources

| Location | Purpose |
|---|---|
| [platform/](platform/README.md) | Customer interface, Advanced Analytics, API and isolated run worker |
| [src/](src) | Shared building, heat-pump, feeder, optimization and reporting code |
| [Emergency configuration](config/emergency_parameters.json) | Active V3 compensation and retail assumptions |
| [V3 customer review](reports/customer_review.md) | Accepted economic and personalized-run checks |
| [V3 dual analysis](reports/V3_DUAL_SENSITIVITY_ANALYSIS.md) | Lagrangian, KKT, dual values and sensitivity checks |
| [Dual-analysis results](results/v3_validation_dual_20261120) | Solved-state snapshots, full duals, baselines and numerical tables |
| [Data Sources](DATA_SOURCES.md) | Adopted inputs, transformations and parameter selection |
