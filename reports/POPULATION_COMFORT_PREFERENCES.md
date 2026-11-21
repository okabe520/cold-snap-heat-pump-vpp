# Population-Level Comfort Preferences

## Question and fixed model

Can individual comfort preferences retain a meaningful comfort–reward choice when all 180 homes have heterogeneous weights? The accepted V3 main and frontend are unchanged; all work remains on `research/individual-comfort-preferences`. No remote service is accessed.

The objective uses the original compensation term plus household-weighted squared baseline air deviation:

\[J=c_0\sum_i r_i^+ + \frac{\beta}{2}\sum_i(r_i^+)^2 + \Delta t\sum_i m_i\gamma\sum_{t=1}^{24}(T_{a,i,t}-T^{base}_{a,i,t})^2.\]

Weights: Comfort First 4, Balanced 1, Rewards First 0.25. Gamma = 1.3480869982463206 USD/(°C² h); c0 = 1.50 USD/kWh, beta = 1.25 USD/kWh², F = 1 USD; retail bill savings use 0.305 USD/kWh. Fixed participation and bill savings are outside the dispatch objective. Rewards use positive net reduction while bill savings retain its sign. The six-hour January 25, 2026 event, 24 intervals, 5% task, physical inputs, 2R2C/controller/network equations, hard comfort bounds, aggregate cap and ±1 °F terminal limits are identical to Phase 1.

## Assignment and experimental control

Seed 20261120. S0: 0/180/0; S1: 54/90/36; S2: 36/54/90 (Comfort/Balanced/Rewards). These are scenario assumptions, not population statistics. Within each building archetype, one seeded random ordering allocates proportional integer quotas; deviation from exact proportional expectation is at most 0.2 household. No thermal or bus feature is used to select membership and no assignments are selected using outcomes. Exact finite-sample independence is not asserted; group means and bus counts are saved for inspection.

S1 A/B/C quotas: 27/45/18, 16/27/11, 11/18/7. S2 quotas: 18/27/45, 11/16/27, 7/11/18. Columns follow Comfort/Balanced/Rewards. Reusing the random order makes all 36 original S1 Rewards First homes retain that preference in S2. This enables a matched-household competition comparison as well as group averages. S1→S2 changes all three group shares, so the contrast measures this composition change as a whole.

H001 is randomly assigned Comfort First in S1. Its three-choice experiment reuses S1 for that option and solves the other two options, holding every other assignment and physical input fixed. There are five full 180-household CVXPY + CLARABEL solves.

The Phase 1 frozen snapshot is loaded directly: no building parameter generator or baseline simulation is called. Byte identity checks before and after cover every frozen input file. S0 is compared against accepted V3 in `S0_reference_check.json`.

## Portfolio results

| Case | Reduction kWh | Variable DR $ | Fixed $ | VPP payout $ | Weighted comfort $eq | Objective $eq |
| --- | --- | --- | --- | --- | --- | --- |
| S0 | 215.7704 | 486.9974 | 180.0000 | 666.9974 | 276.2695 | 763.2669 |
| S1 | 215.7704 | 522.7879 | 180.0000 | 702.7879 | 244.7482 | 767.5361 |
| S2 | 215.7704 | 512.9774 | 180.0000 | 692.9774 | 143.4316 | 656.4090 |

| Case | Mean deviation °F | Maximum deviation °F | Unweighted °C²h | DR shadow $/kWh | Min voltage pu | Max branch % |
| --- | --- | --- | --- | --- | --- | --- |
| S0 | 0.7075 | 1.7602 | 204.9345 | 7.0061 | 0.9163 | 72.5158 |
| S1 | 0.7128 | 3.6969 | 283.7827 | 6.6087 | 0.9163 | 72.5134 |
| S2 | 0.7132 | 2.5464 | 259.6059 | 5.1682 | 0.9163 | 72.5124 |

Weighted objectives across scenarios use different preference weights and cannot be interpreted as a common welfare ranking. Unweighted air deviation and actual payout provide common comparisons.

S1 payout changes by $35.7905 versus S0; S2 changes by $-9.8105 versus S1. Relative to S0, S1 mean absolute deviation changes by 0.005291 °F and S2 by 0.005703 °F. Unweighted squared comfort changes from 204.934480 to 283.782657 and 259.605872 °C²h. These metrics need not move together.

Aggregate power remains close to S0 even though household allocation changes. Maximum aggregate changes are 5.273874 kW (S1) and 4.685590 kW (S2); maximum individual power changes are 1.502769 and 0.819233 kW. Mean absolute change in household energy allocation is 0.402993 and 0.463918 kWh. The numerical comparison is saved in `dispatch_redistribution.csv`.

## Preference groups

| Case | Preference | N | Mean reduction kWh | Median reduction kWh | Mean benefit $ | Median benefit $ | Mean deviation °F | Maximum deviation °F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | Comfort First | 54 | 0.5416 | 0.5430 | 2.1626 | 2.1645 | 0.2425 | 1.0000 |
| S1 | Balanced | 90 | 1.2008 | 1.2146 | 4.0766 | 4.1144 | 0.6833 | 1.7413 |
| S1 | Rewards First | 36 | 2.1793 | 2.1788 | 7.9147 | 7.8998 | 1.4918 | 3.6969 |
| S2 | Comfort First | 36 | 0.4515 | 0.4500 | 1.9433 | 1.9389 | 0.1833 | 1.0000 |
| S2 | Balanced | 54 | 0.9313 | 0.9405 | 3.2283 | 3.2503 | 0.4949 | 1.2017 |
| S2 | Rewards First | 90 | 1.6581 | 1.6650 | 5.7166 | 5.7379 | 1.0561 | 2.5464 |

Total customer benefit = fixed reward + variable DR compensation + retail bill savings. Group mean deviation averages all 24 optimized end states; maximum is over every member and time. Full reward and reduction distributions, including DR-only totals, quartiles and extrema, are in `preference_group_statistics.csv`. Empty S0 groups have n=0 and undefined statistics, not zero performance.

![Reward distributions](../results/population_comfort_preferences/figures/reward_distributions.png)

![Allocation and aggregate dispatch](../results/population_comfort_preferences/figures/reduction_and_dispatch.png)

![Comfort and benefit](../results/population_comfort_preferences/figures/comfort_and_benefit.png)

## Building archetype × preference

### S1

Cells show mean reduction (kWh) / mean total benefit ($) / mean deviation (°F).

| Archetype | Comfort First | Balanced | Rewards First |
|---|---|---|---|
| A | 0.519 / 2.105 / 0.253 | 1.203 / 4.082 / 0.723 | 2.193 / 7.978 / 1.575 |
| B | 0.561 / 2.211 / 0.241 | 1.218 / 4.134 / 0.673 | 2.151 / 7.786 / 1.459 |
| C | 0.569 / 2.232 / 0.219 | 1.169 / 3.976 / 0.599 | 2.189 / 7.954 / 1.331 |
### S2

Cells show mean reduction (kWh) / mean total benefit ($) / mean deviation (°F).

| Archetype | Comfort First | Balanced | Rewards First |
|---|---|---|---|
| A | 0.430 / 1.893 / 0.191 | 0.923 / 3.204 / 0.523 | 1.669 / 5.758 / 1.118 |
| B | 0.465 / 1.975 / 0.181 | 0.938 / 3.247 / 0.483 | 1.668 / 5.756 / 1.035 |
| C | 0.485 / 2.023 / 0.166 | 0.942 / 3.261 / 0.443 | 1.615 / 5.553 / 0.934 |

Descriptive Rewards First minus Comfort First differences within each archetype:

| Case | Archetype | Mean benefit gap $ | Mean reduction gap kWh | Mean deviation gap °F |
| --- | --- | --- | --- | --- |
| S1 | A | 5.8726 | 1.6745 | 1.3218 |
| S1 | B | 5.5747 | 1.5895 | 1.2173 |
| S1 | C | 5.7222 | 1.6194 | 1.1122 |
| S2 | A | 3.8656 | 1.2387 | 0.9268 |
| S2 | B | 3.7810 | 1.2033 | 0.8536 |
| S2 | C | 3.5299 | 1.1305 | 0.7672 |

Within-archetype Comfort < Balanced < Rewards mean reduction ordering holds in 6/6 cells sets; benefit ordering in 6/6 and mean-deviation ordering in 6/6. These are randomized-group descriptions within each archetype, not controlled preference effects for every home. The H001 experiment below provides the same-household contrast. Physical archetypes influence levels; differences between A/B/C must not be attributed to preferences.

## H001: controlled choice under S1

| Preference | Reduction kWh | Variable DR $ | Total benefit $ | Mean deviation °F | Max deviation °F | Min air °F | Other 179 kWh |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Comfort First | 0.5036 | 0.9139 | 2.0675 | 0.2464 | 1.0000 | 68.3338 | 215.2668 |
| Balanced | 1.1253 | 2.4793 | 3.8225 | 0.6962 | 1.5075 | 67.8301 | 214.6451 |
| Rewards First | 2.1754 | 6.2208 | 7.8843 | 1.5464 | 3.2719 | 66.0658 | 213.5950 |

| Preference | Phase 1 benefit $ | S1 benefit $ | Change $ | Phase 1 kWh | S1 kWh | Other 179 change kWh |
| --- | --- | --- | --- | --- | --- | --- |
| Comfort First | 2.0831 | 2.0675 | -0.0156 | 0.5100 | 0.5036 | 0.0000 |
| Balanced | 3.8873 | 3.8225 | -0.0647 | 1.1454 | 1.1253 | -0.6217 |
| Rewards First | 8.0794 | 7.8843 | -0.1951 | 2.2183 | 2.1754 | -1.6718 |

H001’s S1 benefit range is $2.067457–$7.884288, a spread of $5.816831, versus $5.996349 in Phase 1. Across the S1 extremes, mean deviation differs by 1.300002 °F and maximum deviation by 2.271883 °F. Every other household retains the exact S1 preference; total extra H001 reduction is offset by other participants within numerical tolerance. Full air, mass, thermostat setpoint and power trajectories are retained in the underlying case CSVs.

![H001 choices in the heterogeneous portfolio](../results/population_comfort_preferences/figures/H001_mixed_choices.png)

## Preference competition

Rewards First group mean reduction: 2.179348 → 1.658073 kWh. Mean total benefit: $7.914665 → $5.716648. Membership expands from 36 to 90, so these group averages alone mix competition and membership composition.

For the same 36 original Rewards First homes, mean reduction changes by -0.531481 kWh, mean benefit by $-2.238271, and mean deviation by -0.437119 °F. Reductions decrease for 36/36 and benefits decrease for 36/36. Their own weights, buildings and baselines do not change. This matched comparison is evidence of composition effects on existing participants, rather than a preference change by those participants. Detailed by-archetype matched changes are in `matched_cohort_summary.csv`.

## Feasibility and limiting constraints

- S0: status optimal; independent validation passes; maximum aggregate-cap violation 0 kW. Active terminal lower constraints 180/180; aggregate-cap intervals 2/24; indoor lower entries 0; setpoint lower entries 1; equipment power lower/upper entries 0/0; voltage lower/upper entries 0/0; branch entries 0.
- S1: status optimal; independent validation passes; maximum aggregate-cap violation 0 kW. Active terminal lower constraints 180/180; aggregate-cap intervals 2/24; indoor lower entries 0; setpoint lower entries 52; equipment power lower/upper entries 0/0; voltage lower/upper entries 0/0; branch entries 0.
- S2: status optimal; independent validation passes; maximum aggregate-cap violation 0 kW. Active terminal lower constraints 180/180; aggregate-cap intervals 2/24; indoor lower entries 0; setpoint lower entries 18; equipment power lower/upper entries 0/0; voltage lower/upper entries 0/0; branch entries 0.
- H001_Balanced: status optimal; independent validation passes; maximum aggregate-cap violation 0 kW. Active terminal lower constraints 180/180; aggregate-cap intervals 2/24; indoor lower entries 0; setpoint lower entries 51; equipment power lower/upper entries 0/0; voltage lower/upper entries 0/0; branch entries 0.
- H001_Rewards_First: status optimal; independent validation passes; maximum aggregate-cap violation 0 kW. Active terminal lower constraints 180/180; aggregate-cap intervals 2/24; indoor lower entries 0; setpoint lower entries 50; equipment power lower/upper entries 0/0; voltage lower/upper entries 0/0; branch entries 0.

Active threshold is slack ≤ 1e-5 in native units; positive-dual counts are reported independently. `validation_summary.csv` contains every actual dynamics, controller, heat conversion, initial, balance, power, setpoint, air, terminal, DR, voltage, branch and aggregate-cap residual. These checks use the original tolerances without loosening constraints. The DR task and positive curvature discourage arbitrary concentration of reduction; active terminal and aggregate limits restrict temporal redistribution. The active set identifies restrictions in these solved cases, not the response to untested constraint relaxations.

## Research decision

Heterogeneous weights materially redistribute reduction even though all cases deliver the same 5% energy task. The mean comfort–reward ordering is visible within 6/6 archetype/scenario combinations, so it is not solely an artifact of comparing different building types.

Controlled H001 choice ordering under S1 is preserved in benefit and mean deviation. Adjacent benefit gaps are $1.755062 and $4.061769; the full range is $5.816831. This measures an actual preference choice with the other 179 participants fixed, not a comparison of unrelated homes.

Increasing the Rewards First share from 20% to 50% reduces the allocation and reward of existing Rewards First participants in this nested composition experiment: 36/36 earn less. The matched cohort's mean benefit changes by $-2.238271. Other participants become cheaper sources of reduction while the portfolio task remains fixed. The DR shadow cost falls from 6.608711 to 5.168208 USD/kWh. This is an optimization scarcity signal; the customer compensation coefficients do not change and it is not a new settlement price.

Mean absolute deviation remains close to S0, but concentration matters: unweighted squared deviation rises by 38.47% in S1 and 26.68% in S2. A lower weighted penalty therefore does not demonstrate a lower unweighted discomfort burden. S2 spreads reduction across more Rewards First homes than S1, reducing squared deviation relative to S1.

With a binding total reduction task, the linear compensation and 180 fixed participation rewards remain the same. Differences in payout arise from the quadratic term and the distribution of household reductions. Heterogeneous preferences permit more concentration and can increase payout; a higher Rewards First fraction does not necessarily monotonically increase total expenditure. The S1 and S2 expenditure figures are the actual outcomes of these two compositions, not a general law.

All population scenarios bind 180 terminal lower bounds and the last two aggregate-cap intervals. Thermostat lower limits bind at additional household/time entries, concentrated in Rewards First homes (52 in S1, 18 in S2). Power bounds, absolute indoor bounds and network constraints are inactive in these population solves. Preference effects are therefore constrained by recovery, shared timing and some setpoint limits rather than by feeder congestion in these solves. Within each tested scenario the benefit ranges are separated; this observed separation is not a guarantee for other assignments or events.

The three-level mechanism merits further numerical exploration because H001 retains a substantial, ordered comfort–reward choice in S1 and all cases remain feasible. This is not a recommendation to integrate the selector now. The study covers one frozen event, one stratified assignment and one controlled household; it does not establish the appropriate user calibration, guarantee rewards independent of others' choices, or validate behavior across future populations. No frontend implementation follows from this report.

## Local reproducibility

Run `work\venv\Scripts\python.exe -X utf8 -B scripts\population_comfort_experiment.py`, then `work\venv\Scripts\python.exe -X utf8 -B scripts\build_population_comfort_report.py`. The driver runs up to three independent full models at once. Inputs are read from the immutable Phase 1 snapshot rather than regenerated. All case outputs, assignments, group statistics, full household controls/states/network CSVs, solution and dual arrays, and preservation checks are under `results/population_comfort_preferences/`. The baseline and physical inputs are shared with the prior research commit; accepted main remains at `76383530536c99ef2764a19f1ca60def818ca8fb`. No frontend change, merge, GitHub access, upload or remote branch is part of this study.
