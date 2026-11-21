# Individual Comfort Preference Experiment

## Research question

Does changing only H001’s comfort weight produce a useful comfort–reward choice in the accepted 180-household V3 optimization?

## Mathematical modification

\[J= c_0\sum_i r_i^+ + \frac{\beta}{2}\sum_i(r_i^+)^2 + \Delta t\sum_i\gamma_i\sum_{t=1}^{24}(T_{a,i,t}-T^{base}_{a,i,t})^2,\quad \gamma_{H001}=m\gamma_{V3}.\]

All other weights equal the accepted scalar gamma. Fixed participation and bill savings remain outside the optimization objective. The production solver file and frontend are unchanged; this research script replaces only the objective expression while reusing every original constraint.

## Fixed configuration

Accepted main: `76383530536c99ef2764a19f1ca60def818ca8fb`. H001 preference 69.324095 °F; indoor bounds 64.4–72.5 °F. Gamma = 1.348086998246 USD/(°C² h); beta = 1.25 USD/kWh²; c0 = 1.5 USD/kWh; F = 1 USD; retail = 0.305 USD/kWh. Event: January 25, 2026, 12:00–18:00 EST, 24 quarter-hour intervals. Required reduction 215.770378764 kWh (5%).

The baseline is prepared exactly once, then reused for all five full CVXPY + CLARABEL solves. Initial states, 180 homes, weather, equipment, network, aggregate cap and ±1 °F terminal air limits are fixed. Hash checks cover every baseline array. There is no frontend integration, merge, remote branch or upload.

## Customer results

| m | Reduction (kWh) | Variable DR ($) | Fixed ($) | Bill saving ($) | Total benefit ($) | Min air (°F) | Max deviation (°F) | Mean deviation (°F) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 2.218270 | 6.402856 | 1.00 | 0.676572 | 8.079429 | 66.1117 | 3.2259 | 1.6554 |
| 0.5 | 1.662364 | 4.220704 | 1.00 | 0.507021 | 5.727725 | 66.9964 | 2.3412 | 1.1443 |
| 1 | 1.145351 | 2.537919 | 1.00 | 0.349332 | 3.887251 | 67.8285 | 1.5091 | 0.7302 |
| 2 | 0.757177 | 1.494088 | 1.00 | 0.230939 | 2.725026 | 68.3338 | 1.0000 | 0.4374 |
| 4 | 0.509987 | 0.927534 | 1.00 | 0.155546 | 2.083080 | 68.3338 | 1.0000 | 0.2559 |

Deviations use the 24 optimized end-of-interval air states; the common initial state is excluded. Total benefit = fixed + variable DR + signed retail bill saving. Maximum deviation is an event maximum, not an endpoint measure.

![Customer comfort and benefit](../results/individual_comfort_preferences/figures/comfort_reward.png)

![Actual optimized trajectories](../results/individual_comfort_preferences/figures/customer_trajectories.png)

## Portfolio results

| m | Reduction (kWh) | Other 179 (kWh) | Variable DR ($) | Weighted comfort ($ equivalent) | Objective ($ equivalent) |
|---:|---:|---:|---:|---:|---:|
| 0.25 | 215.770379 | 213.552109 | 487.615508 | 273.128724 | 760.744232 |
| 0.5 | 215.770379 | 214.108015 | 487.116147 | 274.952614 | 762.068761 |
| 1 | 215.770379 | 214.625028 | 486.997354 | 276.269508 | 763.266862 |
| 2 | 215.770379 | 215.013202 | 487.128118 | 277.085036 | 764.213154 |
| 4 | 215.770379 | 215.260392 | 487.309859 | 277.642690 | 764.952549 |

Objective values across multipliers use different preference weights and therefore are not a common welfare ranking. The unweighted trajectories and compensation are the comparable outcomes.

## Active constraints and feasibility

- m=0.25: H001 active entries (terminal_lower: 1, reduction_epigraph: 1); aggregate cap active in 2 intervals; terminal lower active for 180 homes; H001 terminal deviation -1.000000 °F. Minimum voltage 0.916303 pu; maximum branch loading 72.5160%.
- m=0.5: H001 active entries (terminal_lower: 1, reduction_epigraph: 1); aggregate cap active in 2 intervals; terminal lower active for 180 homes; H001 terminal deviation -1.000000 °F. Minimum voltage 0.916305 pu; maximum branch loading 72.5159%.
- m=1: H001 active entries (terminal_lower: 1, reduction_epigraph: 1); aggregate cap active in 2 intervals; terminal lower active for 180 homes; H001 terminal deviation -1.000000 °F. Minimum voltage 0.916307 pu; maximum branch loading 72.5158%.
- m=2: H001 active entries (terminal_lower: 1, reduction_epigraph: 1); aggregate cap active in 2 intervals; terminal lower active for 180 homes; H001 terminal deviation -1.000000 °F. Minimum voltage 0.916308 pu; maximum branch loading 72.5157%.
- m=4: H001 active entries (terminal_lower: 1, reduction_epigraph: 1); aggregate cap active in 2 intervals; terminal lower active for 180 homes; H001 terminal deviation -1.000000 °F. Minimum voltage 0.916308 pu; maximum branch loading 72.5156%.

Active means slack ≤ 1e-5 in the constraint’s native units; positive duals are reported separately in the numerical files. Every case passes independent plant dynamics, controller, conversion, initial-state, power, setpoint, indoor, terminal, DR, nodal balance, voltage, branch capacity and aggregate-cap checks. Full dual arrays and constraint summaries are retained. Network capacity is not the binding mechanism in these cases. Terminal bounds and the shared aggregate cap limit scheduling freedom; the compensation curvature and remaining 179 homes also discourage concentrating reduction on H001. A zero change in one endpoint does not imply unchanged event comfort.

## Interpretation and research decision

Across m=0.25 to m=4, total benefit spans $2.083080–$8.079429 (range $5.996349); total DR compensation spans $1.927534–$7.402856. Maximum change from m=1 in total benefit is $4.192178. Comparing the two extreme weights, maximum deviation changes by 2.225919 °F and mean deviation by 1.399539 °F.

Reduction nonincreasing with m: True. Total benefit nonincreasing with m: True. Mean absolute deviation nonincreasing with m: True. These are observations in this five-case sweep, not a general monotonicity theorem for energy or money. The objective directly penalizes squared air deviation, rather than directly rewarding H001.

The five actual solutions show a substantial, understandable tradeoff in this fixed event: the customer benefit range is much larger than cent rounding, while both reduction and mean air deviation decrease as the weight increases. This supports further development of individual comfort preferences. It does not establish user willingness or a universal weight calibration.

### Three-level numerical candidate

| Choice | Tested m | Reduction (kWh) | Total benefit ($) | Mean deviation (°F) | Maximum deviation (°F) |
|---|---:|---:|---:|---:|---:|
| Comfort First | 4 | 0.509987 | 2.083080 | 0.255907 | 1.000000 |
| Balanced | 1 | 1.145351 | 3.887251 | 0.730199 | 1.509107 |
| Maximize Rewards | 0.25 | 2.218270 | 8.079429 | 1.655446 | 3.225919 |

These multipliers are selected from the observed separation, rather than automatically assigning 0.5/1/2. The adjacent benefit gaps are $1.804171 and $4.192178; adjacent mean-deviation gaps are 0.474292 and 0.925247 °F. The low-weight option has the highest reward among the tested choices; this is not an optimization of the household's own payoff. All three retain the same baseline and hard limits.

Across the extreme options, DR compensation changes by $5.475323, retail bill savings by $0.521026, and total benefit by $5.996349. The corresponding increase in maximum deviation is 2.225919 °F and in mean deviation 1.399539 °F.

Relative to m=1, m=0.25 assigns H001 1.072919 additional kWh and assigns the other 179 households the same amount less in aggregate. At m=4, H001 sheds 0.635364 fewer kWh and the other households absorb that difference. The 5% portfolio task remains binding in every case. Uniform gamma therefore masks a real allocation decision; changing an absolute temperature preference had largely shifted both baseline and control instead.

All five cases finish H001 exactly 1 °F below baseline, and the terminal lower constraint has a positive dual in each. All 180 terminal lower constraints remain active. The shared aggregate cap binds in the last two intervals (17:30–18:00). These constraints restrict recovery and leave a terminal dip even for m=4; consequently maximum deviation is identical at m=2 and m=4 although their mean deviation and reduction differ. H001's absolute indoor limits, setpoint limits and equipment power bounds are not binding in any of the five cases. Voltage and branch limits are also inactive. These are observations about the active set; this task did not relax constraints to estimate a causal upper limit on personalization.

Recommendation: a three-level selector is numerically justified as a candidate for further research on this profile and event. Keep the accepted V3 frontend unchanged. Before choosing product defaults, validate the same relationship over other existing households and events and assess whether users value the dollar/temperature exchange. No new frontend feature is implemented in this branch.

## Reference and preservation checks

The m=1 solution exactly matches the accepted V3 power and air arrays (maximum differences 0). Objective difference is -1.14e-13 USD. Baseline arrays remain identical across the five solves. All 12 independent validation residual types and the aggregate-cap residual pass the original tolerances. The main ref remains at the accepted commit.

## Reproducibility

Run from the repository root: `work\venv\Scripts\python.exe -X utf8 -B scripts\individual_comfort_experiment.py`. Outputs remain under `results/individual_comfort_preferences/`. `fixed_inputs/` retains the single prepared input snapshot; each `m_*` folder contains all 180 homes’ power, air, mass, setpoints, thermal output, network arrays, allocation, duals and feasibility checks. `preservation.json` records baseline identity and comparison with accepted V3. Existing accepted reports and datasets are untouched.
