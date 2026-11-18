# Research decisions

This is a curated account of choices supported by the surviving implementation, reports and numerical results. It distinguishes tested results from design rationale. It is not a claim that every alternative was implemented or compared experimentally.

| Decision | Question |
|---|---|
| [D01](#d01--use-the-baranwu-33-bus-feeder) | How much network detail is justified? |
| [D02](#d02--replace-rolling-mpc-with-a-fixed-event-optimization) | Why change the control architecture? |
| [D03](#d03--separate-heat-pump-conversion-from-building-dynamics) | What does a thermostat actually control? |
| [D04](#d04--make-compensation-allocation-dependent) | Why did the original comfort-weight sweep barely change dispatch? |
| [D05](#d05--retain-archetypes-but-represent-individual-households) | Why did households share trajectories? |
| [D06](#d06--limit-aggregate-power-in-every-event-interval) | Why could an energy-reduction solution rebound? |
| [D07](#d07--retain-the-network-without-manufacturing-congestion) | What is learned when network constraints are inactive? |
| [D08](#d08--price-a-winter-scarcity-event) | How should an emergency event reward participants? |
| [D09](#d09--personalize-one-enrolled-home) | How can one customer's comfort preferences enter the shared optimization? |

## D01 — Use the Baran–Wu 33-bus feeder

**Problem.** The design needed a distribution-network representation that could be combined with 180 individual thermal models within the course scope. IEEE 123-node modeling would introduce unbalanced three-phase and equipment detail beyond the retained single-phase-equivalent formulation.

**Evidence.** The executable V1/V2 inputs contain the [33-bus reference loads](../data/v1_reference/buses.csv) and [32 closed-branch parameters](../data/v1_reference/branch_limits.csv). There is no archived IEEE 123-node implementation, timing comparison or numerical failure in the inspected Git history and accepted V1/V2 package. The trade-off here is therefore **design rationale**, not evidence that a tested 123-node model failed.

**Decision.** Use the established Baran–Wu/MATPOWER radial benchmark with lossless LinDistFlow, preserving its topology and impedances. Accept lower network detail in exchange for a compact, inspectable model. Do not imply that either standard feeder is geographically representative of New England merely because regional weather and demand inform the scenario.

**Outcome.** Network physics can be checked alongside the household decisions. The result is a benchmark feasibility study rather than a three-phase utility planning assessment. See [network data sources](../DATA_SOURCES.md#5-distribution-network-and-background-load) and [feeder_model.py](../src/feeder_model.py).

## D02 — Replace rolling MPC with a fixed event optimization

**Problem.** The archived midterm studied independent household controllers, followed by passive aggregation. The later research question is a centralized portfolio meeting a specified six-hour DR obligation. These are different objectives and information boundaries.

**Evidence.** The [midterm README at commit 828c471](https://github.com/okabe520/cold-snap-heat-pump-vpp/blob/828c4717a35b35473d51d409a821d1050f296a78/README.md) records 15-minute replanning with a six-hour forecast, execution of only the first action, a Dummy thermal model, and no terminal penalty. Retrospective weather served as a perfect forecast; no forecast-ablation experiment established a causal prediction benefit. Its fairness audit established dominance over a specified candidate, not global optimality or portfolio superiority. V2 instead explicitly formulates a fixed event task in [optimization.py](../src/optimization.py).

**Decision.** Adopt one deterministic six-hour open-loop plan. Use fixed weather and an explicit bilateral terminal air-temperature band relative to the normal baseline. Do not carry rolling updates or prediction-error correction into an experiment with no forecast uncertainty.

**Outcome.** A single convex problem now coordinates 180 households and the network for the fixed event. This is a scope and architecture choice; it is **not** an experiment proving open-loop control superior to MPC. The old prototype remains available through `midterm-final` and its commits, while obsolete runtime/scripts are removed from active main.

## D03 — Separate heat pump conversion from building dynamics

**Problem.** Treating heat-pump electric power as a freely dispatchable input can hide the connection to the thermostat command. Treating a building model as the heat pump can also obscure conversion efficiency and state dynamics.

**Evidence.** [heat_pump_model.py](../src/heat_pump_model.py) maps the thermostat/free-drift temperature difference to electrical input and uses COP for thermal output. [building_model.py](../src/building_model.py) propagates air and thermal-mass temperatures with exact-ZOH matrices. [prepare.py](../src/prepare.py) recomputes household-dependent response coefficients. The main accepted plant/controller residuals are approximately 10⁻¹² in their reported units, as recorded in the [main summary](../results/tables/main_5pct/summary.json).

**Decision.** Retain thermostat setpoints as explicit decisions, the affine active-band controller with power bounds, manufacturer-derived conversion curves, and separate 2R2C dynamics. Do not silently clip an infeasible affine baseline or replace the thermostat equation with free electric-power dispatch.

**Outcome.** Every saved command is linked to electrical power, delivered heat, temperature and nodal load. This is still a simplified controller/equipment model: manufacturer data do not validate the assumed internal control law, part-load COP, or omitted defrost/backup dynamics.

## D04 — Make compensation allocation-dependent

**Problem.** V1's uniform positive-net-energy payment did not produce a meaningful trade-off in its comfort-weight sensitivity.

**Evidence.** In [V1's three-weight reference](../data/v1_reference/linear_gamma_reference.csv), γ = 0.0625/0.25/1 USD/(°C²h) yielded the same approximately $107.323 payment and 187.443 °C²h comfort metric. Saved [trajectory differences](../data/v1_reference/gamma_comparison.json) were only numerical-scale. With all net reductions positive and the total task binding, compensation is simply $c_0E_{\rm required}$; a positive γ only rescales the remaining comfort objective.

**Decision.** Use $C_i(r_i)=c_0r_i+\beta r_i^2/2$, whose marginal price rises as $c_0+\beta r_i$. Calibrate β at the average household task share and recalibrate γ; keep explicit distinctions between actual compensation, discomfort and its monetary-equivalent weight. The quadratic contract is a research assumption, not an identified New England tariff.

**Outcome.** Allocation now affects $\sum r_i^2$. At fixed default β, increasing γ from 0.5× to 2× changes comfort from 205.639 to 204.606 °C²h and compensation from $162.170 to $162.593: a real but small effect. [Sensitivity](../results/tables/economic_sensitivity.csv), [strategy differences](../results/tables/strategy_changes.csv), and the [trade-off figure](../results/figures/06_economic_comfort_tradeoff.png) preserve the evidence. Across different β values, payment-contract changes must not be mistaken for fixed-price efficiency gains.

## D05 — Retain archetypes but represent individual households

**Problem.** A portfolio of 180 households with only three identical parameter sets is not 180 different thermal responses. Without active location constraints, symmetry leads same-type households to share trajectories.

**Evidence.** The [homogeneous comparison](../results/tables/heterogeneity_comparison.csv) has effectively zero within-type reduction dispersion. The accepted heterogeneous main case has within-type standard deviations of approximately 0.118, 0.118 and 0.142 kWh for A/B/C. These are computed outcomes, not household survey observations.

**Decision.** Vary exactly normal thermostat setpoint, external thermal resistance and internal thermal-mass capacitance. Freeze the realization with seed 20261114, preserve 90/54/36 households and their bus assignments, and recompute each household's RC matrices, controller coefficients, baseline and background-load subtraction. Keep all other type-specific parameters unchanged.

**Outcome.** [Household controls](../results/tables/main_5pct/household_controls.csv) and allocations differ within types. These three variables represent preferences, heat loss and storage without adding a high-fidelity population model. Their distribution widths and independence are explicitly weakly supported research assumptions; [within-type correlations](../results/tables/within_archetype_correlations.csv) do not establish causal effects. The homogeneous case has a different baseline and its own 5% target, so its total cost is not a pure same-energy measure of heterogeneity's benefit.

## D06 — Limit aggregate power in every event interval

**Problem.** A cumulative reduction obligation allows reductions early in the event to offset above-baseline consumption later. Terminal air-temperature recovery can make that late compensation attractive.

**Evidence.** [V1's saved aggregate series](../data/v1_reference/main_aggregate_timeseries.csv) ends at approximately 609.455 kW baseline versus 650.711 kW controlled: a 41.256 kW rebound. Under V2's heterogeneous baseline and nonlinear payment, the [no-cap comparison](../results/tables/comparison_no_cap/summary.json) reaches 43.940 kW above baseline.

**Decision.** Add 24 aggregate constraints $\sum_iP_{i,t}^{HP}\le\sum_iP_{i,t}^{base}$. Do not add individual household power caps, a peak penalty, or a weaker terminal constraint.

**Outcome.** The [main case](../results/tables/main_5pct/summary.json) meets the same heterogeneous 5% task without aggregate exceedance, with two intervals at the cap and 193 individual household-intervals still above their own baselines. Relative to no cap, objective rises about $6.02. The defined mean-air recovery begins at 17:30 instead of 17:45 EST ([timing table](../results/tables/recovery_timing.csv)). This is **event-period** rebound prevention; post-18:00 power and complete thermal-mass recovery were not simulated.

## D07 — Retain the network without manufacturing congestion

**Problem.** A network-constrained formulation does not guarantee that voltage or capacity limits bind. Inactive limits can tempt arbitrary parameter tightening or claims of congestion relief that the results do not support.

**Evidence.** The accepted main minimum voltage is 0.916307 pu against a 0.90 lower bound; maximum branch loading is 72.516%, well below 100%. [Network outputs](../results/tables/main_5pct/branch_flows.csv) and the [safety figure](../results/figures/08_network_safety.png) show substantial remaining margin. Original capacities are synthetic assumptions, not utility equipment ratings.

**Decision.** Preserve the 33-bus model, original impedances, spatial loads, 6.0/2.6 MVA branch capacities and voltage bounds. Check each scenario's network feasibility. Keep the full main solve; for other cases, accept a network-relaxation optimum only after it is feasible for every original network limit, otherwise fall back to the complete SOCP.

**Outcome.** The network supplies a feasibility boundary in this experiment, not a demonstrated binding dispatch driver. No congestion was manufactured. A feasible optimum of a relaxation attains both a full-problem lower bound and full-problem feasibility, which justifies the existing acceleration within solver tolerance; it does not justify skipping voltage/branch checks or assuming that an aggregate reduction makes every local branch safer.

## Evidence and preservation boundary

V2's [complete technical report](../reports/optimization_results_v2.md), [configuration](../config/economic_parameters.json), accepted inputs, all 12 results and eight figures remain the source of numerical claims. Compact V1 records explain the linear-cost and rebound decisions. The old MPC implementation and its original evidence remain accessible at [midterm-final](https://github.com/okabe520/cold-snap-heat-pump-vpp/tree/midterm-final), without duplicated executable trees, old manifests or obsolete source caches in current main. No model redesign, new parameter research or optimization campaign was performed for publication.


## D08 — Price a winter scarcity event

**Decision.** Add a separate local emergency schedule: F=$1, c0=$1.50/kWh and beta=$1.25/kWh². At 1.2 kWh, variable reward is $2.70 and total reward is $3.70. The $1 fixed component stays modest relative to the variable component at the portfolio's reference reduction. Recalibrate gamma to $1.3480869982463206/(°C²h) using variable reward at the unchanged reference share and 2 °C²h of discomfort.

**Implementation.** The existing VPPProblem reads c0 and F from the run configuration; beta and gamma remain solver parameters. The objective includes variable compensation and weighted discomfort. Reporting separates fixed rewards, variable rewards, total compensation and weighted discomfort. Retail savings at $0.305/kWh are calculated afterward. The original V2 inputs and accepted results are preserved.

**Evidence.** The adopted numerical references and representative payments appear in [Data Sources](../DATA_SOURCES.md#9-winter-emergency-compensation). The local review runs include the full revised main case, a linear-payment comparison and a doubled-comfort-weight comparison.

## D09 — Personalize one enrolled home

**Decision.** Put My Savings before Advanced Analytics, while retaining the original VelaGrid palette, typography, card styling and charts. Auto-Detect My Home retrieves the fixed H001 record. Customers edit three temperatures rather than building or equipment parameters.

**Implementation.** Only the selected home's normal temperature and indoor bounds change. Its physical parameters and bus stay fixed; the other 179 homes retain their preferences. Existing preparation and baseline functions recompute feedforward, initial states, baseline energy and background loads. The shared solver then optimizes the complete 180-home network problem with its original thermostat bounds, aggregate cap and terminal recovery band. Each request creates a separate result; editing a preference hides the previous preview until a fresh solve completes.

**Review boundary.** The frontend was implemented and reviewed locally before publication. The user explicitly approved GitHub upload on November 18, 2026.
