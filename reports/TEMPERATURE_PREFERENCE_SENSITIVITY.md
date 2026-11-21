# Temperature Preferences, Comfort Bounds and Optimization Sensitivity

## Experimental configuration

This local Phase 3 study uses the exact Phase 2 S1 assignment (54 Comfort First, 90 Balanced, 36 Rewards First; seed 20261120). It runs 19 new full 180-household CVXPY + CLARABEL solves and explicitly links 6 reference/control records to 3 compatible prior full-system solutions. No assignment or physical population is regenerated. The accepted main and frontend remain unchanged.

H001 is Comfort First (m=4) in A–C. D changes only its multiplier and indoor lower bound. Other 179 weights, normal preferences and physical inputs remain fixed. Six hours, 24 intervals, outdoor-driven heat-pump performance, RC matrices, controller, LinDistFlow, 5% task, aggregate cap, terminal limits, compensation and retail price are unchanged. The aggregate-cap rule stays sum of optimized HVAC power ≤ sum of baseline HVAC power at each interval. Its absolute right-hand side follows the recomputed HVAC baseline in A, as in V3; it remains identical in the fixed-baseline tests. Normal-temperature changes alone update the selected initial state, feedforward bias, baseline, 5% task and nodal background accounting through the existing equations. Bounds/weights alone reuse identical baseline arrays.

\[J=c_0\sum_i r_i^+ + \frac{\beta}{2}\sum_i(r_i^+)^2 + \Delta t\sum_i m_i\gamma\sum_t(T_{a,i,t}-T^{base}_{a,i,t})^2,\quad T_{\min,i}\le T_{a,i,t}\le T_{\max,i}.\]

Gamma = 1.3480869982463206 USD/(°C²h), F = $1, c0 = $1.50/kWh, beta = $1.25/kWh², retail = $0.305/kWh. Total customer benefit is fixed + variable DR + retail bill savings. Neither fixed participation nor bill savings is added to the dispatch objective. The hard bounds constrain indoor air; the separate thermostat command limits remain 64.4–72.5 °F.

## A — Preferred normal temperature

| Normal °F | Baseline kWh | Optimized kWh | Reduction kWh | Benefit $ | Portfolio baseline kWh | 5% task kWh | Peak electrical P/Pmax |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 67.500000 | 27.430654 | 26.927178 | 0.503475 | 2.067202 | 4314.371090 | 215.718555 | 0.714674 |
| 69.300000 | 28.453447 | 27.949869 | 0.503578 | 2.067453 | 4315.393884 | 215.769694 | 0.738640 |
| 69.324095 | 28.467139 | 27.963559 | 0.503580 | 2.067457 | 4315.407575 | 215.770379 | 0.738961 |
| 70.000000 | 28.851200 | 28.347582 | 0.503618 | 2.067551 | 4315.791637 | 215.789582 | 0.747960 |

Across the tested normal preferences, baseline consumption changes by 1.420547 kWh, but net reduction spans only 0.000143371 kWh and total benefit spans $0.000349027. Absolute air translation error relative to the normal-temperature shift is at most 0.000159280 °F in optimized trajectories.

Within the unsaturated affine controller, the existing feedforward update makes the selected baseline translate in temperature and change its electrical input by the building heat-loss requirement:

\[\Delta P_{base,j,t}=\frac{\Delta T_{normal,j}}{R_{ao,j}COP_t},\qquad \frac{\partial E_{base,j}}{\partial T_{normal,j}^{\circ F}}=\frac{\Delta t}{1.8}\sum_t\frac{1}{R_{ao,j}COP_t}.\]

The selected air and thermal-mass initial states are both reset to the new normal temperature. The model therefore starts already at that normal operating condition; it does not charge this six-hour window for warming the mass from the old normal temperature. This is why the incremental baseline heat-loss formula contains Rao and COP but not Cm or Ram. Those RC properties still shape deviations, recovery and the use of flexibility during the event. The baseline and optimized absolute temperatures shift together. The objective penalizes deviation from that updated baseline, so shifting normal temperature does not itself express a different willingness to deviate. Small remaining allocation changes arise because the 5% HVAC energy task changes and absolute bounds or equipment/command margins need not be translation invariant. Each case records actual active sets and capacity use; this is an approximate optimum invariance, not a claim that arbitrary temperature shifts leave every constraint unchanged.

For H001 the measured/analytic baseline slope is 0.568219 kWh/°F. Building Rao and COP therefore remain physically consequential even when baseline-relative reduction barely changes. Higher absolute energy consumption is not rewarded: payment is calculated on the difference between the new baseline and optimized energy.

The existing V3 accounting subtracts the changed HVAC baseline from the fixed nodal reference demand to obtain background demand. The nodal normal-operation total therefore stays at the reference profile. This is the actual bookkeeping rule used here; the preferred-temperature experiment does not independently add a new load to that reference feeder profile. Per-case audits check the portfolio baseline identity, both P/Q background identities, selected-bus localization and unchanged other-179 baselines.

![Normal temperature sensitivity](../results/temperature_preference_sensitivity/figures/normal_temperature.png)

## B — Minimum acceptable temperature

| Allowed minimum °F | Actual minimum °F | Smallest slack °F | Minimum at hour EST | Active intervals | Sum lower dual $/°F | Terminal lower dual $/°F | Reduction kWh | Benefit $ | Mean deviation °F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 64.400000 | 68.333795 | 3.933795 | 18.000000 | 0 | 0.000000 | 0.744083 | 0.503580 | 2.067457 | 0.246433 |
| 67.930121 | 68.333795 | 0.403674 | 18.000000 | 0 | 0.000000 | 0.744083 | 0.503580 | 2.067457 | 0.246433 |
| 68.233795 | 68.333795 | 0.100000 | 18.000000 | 0 | 0.000000 | 0.744083 | 0.503580 | 2.067457 | 0.246433 |
| 68.433795 | 68.433795 | 0.000000 | 18.000000 | 1 | 0.841252 | 0.000000 | 0.484237 | 2.020602 | 0.243665 |
| 69.024095 | 69.024095 | 0.000000 | 18.000000 | 5 | 1.873316 | 0.000000 | 0.317236 | 1.635510 | 0.208489 |

With the other inputs fixed at the S1 Comfort First reference, the unconstrained-by-indoor-lower-bound optimum reaches 68.333794762 °F. A lower limit below that value cannot cut off this optimum. The targeted cases test 0.1 °F below and above it. The transition is the lowest optimized post-interval air state, rather than a universal household or equipment temperature threshold.

## C — Maximum acceptable temperature

| Allowed maximum °F | Actual maximum °F | Smallest upper slack °F | Active intervals | Sum upper dual $/°F | Reduction kWh | Benefit $ | Above-baseline power intervals | Terminal °F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 69.324095 | 69.194052 | 0.130043 | 0 | 0.000000 | 0.503580 | 2.067457 | 0 | 68.333795 |
| 70.000000 | 69.194052 | 0.805948 | 0 | 0.000000 | 0.503580 | 2.067457 | 0 | 68.333795 |
| 72.500000 | 69.194052 | 3.305948 | 0 | 0.000000 | 0.503580 | 2.067457 | 0 | 68.333795 |

Upper-bound and preheating conclusions use these actual feasible cases. No preheating behavior, extra recovery horizon or loosened terminal limit is introduced to make the upper input influential. Selected trajectories, late-event power differences and all upper-bound duals are saved. A nonbinding indoor maximum is distinct from the unchanged upper thermostat command limit.

![Hard temperature bounds](../results/temperature_preference_sensitivity/figures/comfort_bounds.png)

## D — Hard bounds × soft weights

The lower-bound grid is 64.400000, 67.930121, 69.024095 °F: existing permissive limit; 0.1 °F above the Balanced solution’s minimum; and 0.3 °F below H001’s normal preference. This grid is selected from existing physical trajectories, not from desired reward differences. The upper bound and normal preference are fixed.

| m | Lower °F | Actual min °F | Reduction kWh | Benefit $ | Mean deviation °F | Max deviation °F | Active lower | Sum lower dual $/°F | Other 179 kWh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.250000 | 64.400000 | 66.065760 | 2.175392 | 7.884288 | 1.546435 | 3.271883 | 0 | 0.000000 | 213.594987 |
| 0.250000 | 67.930121 | 67.930121 | 1.662538 | 5.728402 | 1.375127 | 1.430836 | 20 | 0.886844 | 214.107841 |
| 0.250000 | 69.024095 | 69.024095 | 0.382658 | 1.782214 | 0.297982 | 0.336862 | 24 | 5.556413 | 215.387721 |
| 1.000000 | 64.400000 | 67.830121 | 1.125273 | 3.822518 | 0.696177 | 1.507522 | 0 | 0.000000 | 214.645105 |
| 1.000000 | 67.930121 | 67.930121 | 1.117185 | 3.796582 | 0.693890 | 1.407522 | 1 | 0.021966 | 214.653194 |
| 1.000000 | 69.024095 | 69.024095 | 0.382658 | 1.782214 | 0.297982 | 0.336862 | 24 | 4.440564 | 215.387721 |
| 4.000000 | 64.400000 | 68.333795 | 0.503580 | 2.067457 | 0.246433 | 1.000000 | 0 | 0.000000 | 215.266799 |
| 4.000000 | 67.930121 | 68.333795 | 0.503580 | 2.067457 | 0.246433 | 1.000000 | 0 | 0.000000 | 215.266799 |
| 4.000000 | 69.024095 | 69.024095 | 0.317236 | 1.635510 | 0.208489 | 0.320361 | 5 | 1.873316 | 215.453143 |

![Hard versus soft comfort](../results/temperature_preference_sensitivity/figures/hard_soft_interaction.png)

## A/B/C physical sensitivity

Representatives: {'A': 'H001', 'B': 'H132', 'C': 'H008'}. H001 is retained for A; B/C are existing Comfort First homes nearest their archetype medians of standardized Rao/Cm. This controls the starting soft weight at m=4. Their normal preferences and physical records are not homogenized. The common permissive limit of 64.4 °F therefore supplies different downward headroom; wide-limit group differences must not be attributed solely to building physics. Only one warmer normal temperature and the Rewards First permissive/narrow contrast are repeated for B/C; there is no full archetype-by-all-input sweep.

| Type | Home | Normal °F | Normal minus 64.4 °F | Rao K/kW | Ram K/kW | Ca kWh/K | Cm kWh/K | Pmax min kW | Pmax max kW |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | H001 | 69.324095 | 4.924095 | 2.815395 | 0.450000 | 0.450000 | 2.137942 | 7.120515 | 8.075610 |
| B | H132 | 66.968011 | 2.568011 | 3.636263 | 0.400000 | 0.550000 | 2.611244 | 5.340387 | 6.056708 |
| C | H008 | 66.347221 | 1.947221 | 4.961164 | 0.350000 | 0.620000 | 2.822273 | 3.874398 | 4.394082 |

| Type | Test shift °F | Baseline kWh/°F | Reduction kWh/°F | Benefit $/°F | Rewards permissive $ | Rewards narrow $ | Narrow active lower |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 0.675905 | 0.568219 | 0.000057 | 0.000140 | 7.884288 | 1.782214 | 24 |
| B | 1.000000 | 0.439946 | 0.000024 | 0.000060 | 7.414937 | 1.821218 | 24 |
| C | 1.000000 | 0.322457 | -0.000004 | -0.000009 | 6.209197 | 1.820927 | 24 |

These are within-household normal-temperature slopes and within-household reward changes, not an attribution of all cross-household dollar differences to archetype. The three selected records also have different normal temperatures and RC realizations. The exact baseline heat-loss/COP slope is independently checked against each actual recomputed baseline.

![Archetype subset](../results/temperature_preference_sensitivity/figures/archetype_comparison.png)

## Active constraints and shadow prices

For a uniform change of one household’s indoor bound, the local VPP objective sensitivities are $\partial J^*/\partial T_{min,j}^{\circ F}=\sum_t\lambda^{lower}_{j,t}/1.8$ and $\partial J^*/\partial T_{max,j}^{\circ F}=-\sum_t\lambda^{upper}_{j,t}/1.8$. The reported CSV duals already use USD/°F. These are marginal changes in the VPP optimization objective, not marginal payments to the customer. Soft-weight comparisons use different objective weights and are not a common welfare ranking.

Full lower/upper dual trajectories are retained for every case. Source full-solution dual arrays expose the equipment, setpoint, aggregate, terminal and network constraints. The active threshold is 1e-5 in native °C/kW/pu units; the report also shows actual slack and dual sizes. All completed numerical solutions, including linked prior cases, are independently revalidated against their exact case baseline and bounds. Baseline/assignment preservation checks are in `baseline_audit.json`, `input_identity.json` and `preservation.json`; actual equation and bound residuals are in `validation_summary.csv`. Infeasible cases, if any, remain labeled with their original solver status and no constraint relaxation.

## Findings and research decision

Normal temperature changes absolute consumption, not willingness to deviate. Across H001's tested normal temperatures, optimized electricity changes by 1.420403 kWh and the corresponding absolute retail cost changes by $0.433223, while the modeled customer benefit changes by only $0.000349027. Thus nearly unchanged displayed bill savings does not mean unchanged electricity consumption or unchanged absolute electricity expense.

The Comfort First lower-bound transition is 68.333794762 °F. At 0.1 °F below it, 0 lower-bound entries are active and benefit is $2.067457; at 0.1 °F above it, 1 entries are active and benefit is $2.020602. The terminal lower dual changes from 0.744083 to 0.000000 USD/°F across those two limits. The reference minimum occurs at hour 18 EST. The threshold can therefore reflect terminal recovery as well as an event-wide comfort tradeoff; it is not a fixed customer price threshold.

At the tightest tested maximum, the unchanged normal-operation baseline peaks at 69.360957 °F, 0.036862 °F above that input; the optimized peak is 69.194052 °F and satisfies the bound. The existing baseline controller is not reoptimized when only hard bounds change. This distinction is retained and recorded, not corrected by regenerating the baseline.

All tested upper bounds are inactive. The largest upper-bound dual sum is 3.95555e-08 USD/°F; the tested benefit span is $0.000000005. Maximum positive air deviation from baseline is 0.000000000 °F and there are at most 0 above-baseline power intervals. Above-baseline power is not by itself proof of preheating; air relative to baseline and timing are recorded separately. The terminal air deviations span -1.000000–-1.000000 °F; selected last-half-hour energy relative to baseline spans -0.167806–-0.167806 kWh, while 2 aggregate-cap intervals bind. The upper limit cannot earn extra compensation merely by being made looser when the optimum does not use that space.

Widening the interval from the narrow limit back to the permissive limit has the following actual effects:

| m | Additional benefit $ | Additional reduction kWh | Additional mean deviation °F | Narrow active entries |
| --- | --- | --- | --- | --- |
| 4.000000 | 0.431947 | 0.186344 | 0.037943 | 5.000000 |
| 1.000000 | 2.040304 | 0.742615 | 0.398195 | 24.000000 |
| 0.250000 | 6.102073 | 1.792734 | 1.248452 | 24.000000 |

Under the narrow floor, Balanced and Rewards First differ by only $0.000000000: the same cent-rounded payoff. Their active lower-bound counts are 24 and 24 out of 24. Thus the three soft labels do not automatically produce three meaningful choices when hard bounds saturate the trajectory.

The gain from widening is larger as comfort weight decreases in this tested contrast. Benefit separation across the three weights is $5.816831 with permissive bounds, $3.660945 with moderate bounds and $0.146704 with narrow bounds. Hard limits restrict what is feasible; soft weights choose among the remaining feasible trajectories. A low soft penalty cannot bypass a hard bound, and permissive limits do not force a Comfort First household to use all available flexibility.

In the Rewards First permissive subset, lower thermostat-command limits bind for 0, 4 and 10 intervals in the A/B/C records, while indoor lower bounds bind for 0, 0 and 0 intervals. Thus permissive indoor limits do not remove the separate command restrictions.

The fixed-baseline cases continue to deliver the same 5% reduction task. More reduction assigned to the selected home is offset by less reduction across the other 179 homes, within solver tolerance. This is portfolio allocation, not a changed compensation schedule or direct maximization of household payoff.

Across the three selected physical records, the measured baseline temperature slopes range from 0.322457 to 0.568219 kWh/°F and match the heat-loss/COP calculation. Net reduction and reward slopes are separately reported and can remain small despite those physical energy differences. The frozen COP curves are outdoor-temperature driven; capacity, RC behavior, existing normal preference and temperature headroom must be examined together when interpreting the archetype subset. In particular, the common absolute permissive floor provides different relative headroom; the table is not an isolated causal estimate of an archetype label.

The three original temperature inputs serve different purposes. Normal temperature defines normal operation and its counterfactual; a hard minimum can have substantial economic effects after it binds; the indoor maximum can remain inactive during this cold event. They do not provide three interchangeable financial controls. Household-specific comfort weights add a separate expression of willingness to accept deviations, with the observed usefulness conditioned on remaining hard-bound flexibility.

Further research on how to calibrate hard limits and soft willingness jointly is justified. The normal-temperature and upper-bound conclusions here are tested at H001's fixed Comfort First weight; other weights near different absolute limits are not exhaustively tested. These results do not justify changing the accepted V3 physics or forcing every temperature input to change rewards. They also do not establish robust three-level separation under arbitrary tight bounds, other populations or future weather. No frontend controls, new settlement model or model feature are implemented; the accepted platform remains unchanged.

## Local reproduction

On the existing research branch, run `work\venv\Scripts\python.exe -X utf8 -B scripts\temperature_preference_experiment.py`, then `work\venv\Scripts\python.exe -X utf8 -B scripts\build_temperature_preference_report.py`. New case directories preserve the complete 180-home controls, states, allocations, network CSVs, solution/dual arrays and validation results. Linked cases identify their prior full solution explicitly; selected-household trajectories and new-baseline snapshots are saved locally. No remote service, frontend modification, merge or feature implementation is part of this task.
