# VelaGrid V3: Personalized Optimization Validation and Dual Sensitivity

Verified locally on November 20, 2026. No frontend files, accepted V2 inputs/results, compensation settings or Git history were changed.

## 1. Implementation and scope

The inspected implementation is the repository working tree, initially at commit 8b0b63e645ce6795611108d2c94d6442cb74eb7b. V3 in this report means the personalized customer workflow with the emergency compensation configuration, rather than the older V2 economic scenario. No remote checkout was used.

The analysis imports [customer.prepare_run](../platform/customer.py), [VPPProblem](../src/optimization.py), the existing baseline simulator and the existing residual/reporting functions. The population remains 180 households, with 90/54/36 homes in archetypes A/B/C, the original bus assignments, 24 quarter-hour controls and 25 states. The event remains January 25, 2026, 12:00–18:00 EST.

The exact active parameters are F=USD 1, c0=USD 1.50/kWh, beta=USD 1.25/kWh² and gamma=USD 1.3480869982463206/(°C²h), from [emergency_parameters.json](../config/emergency_parameters.json). The USD 0.305/kWh retail assumption is used only in financial reporting.

Instrumentation retains references to every existing constraint group. Three RHS parameters expose required energy, interval cap relaxation and individual terminal-lower relaxation. Their default values reproduce the original 5% task, zero cap exceedance and ±5/9°C terminal band. The apparent-power norm inequality is represented as the equivalent explicit SOC to retrieve its vector dual. No physical equations, nominal feasible set or objective coefficients were changed.

The numerical environment is Python 3.12.14, CVXPY 1.5.3, CLARABEL 0.9.0, NumPy 1.26.4 and SciPy 1.14.0. Solver absolute/relative gap and feasibility tolerances are 1e-8, with at most 200 iterations. Every reported solve includes the complete network model; no network-relaxation shortcut was used.

## 2. Personalized-model validation

### Actual input integration

H001 is the same physical home in all three cases. The API preparation path replaces its normal thermostat preference and its two indoor bounds in the frozen 180-household table. The solver reads the resulting 180-by-1 lower/upper arrays and broadcasts them across all 24 controlled states:

$$
T_{\min,i}\le a_{i,t}\le T_{\max,i},\qquad t=1,\ldots,24.
$$

The other 179 rows retain their original normal preferences and 18–22.5°C indoor limits. Physical thermostat commands remain independently bounded by 18–22.5°C for every home, including H001.

A new preference sets both initial states to the new normal temperature, updates the controller bias and regenerates the home's normal baseline. At the terminal time the constraints reference that updated baseline, rather than the original preference or a stale trajectory.

The analysis independently checks

$$
E_{\mathrm{base,new}}
=E_{\mathrm{base,old}}-E_{j,\mathrm{base,old}}+E_{j,\mathrm{base,new}},
\quad E_{\mathrm{required}}=0.05E_{\mathrm{base,new}}.
$$

The cap uses the updated sum of baseline powers separately in every interval. The other 179 baseline power trajectories are unchanged. Backgrounds satisfy

$$
P^{bg}_{n,t}+\sum_{i\in H_n}P^{base}_{i,t}=\lambda_tP^0_n,
\quad
Q^{bg}_{n,t}+\tan(\arccos0.98)\sum_{i\in H_n}P^{base}_{i,t}=\lambda_tQ^0_n.
$$

Only the selected bus's background changes when its heat-pump baseline changes. This is the retained baseline-preserving background convention: total reference nodal demand is held fixed, with heat-pump baseline subtracted once. It does not assume that a measured exogenous background changed physically.

### Cases and solved results

| Case | Preferred °C (°F) | Indoor min °C | Indoor max °C | Baseline kWh | Required kWh | Status | H001 net reduction kWh | H001 DR reward USD | H001 benefit USD |
|---|---|---|---|---|---|---|---|---|---|
| default | 20.735608 (69.324°F) | 18.000000 | 22.500000 | 4315.407575 | 215.770379 | optimal | 1.145351 | 3.5379 | 3.8873 |
| lower_preferred | 19.735608 (67.524°F) | 18.000000 | 22.500000 | 4314.384782 | 215.719239 | optimal | 1.144984 | 3.5368 | 3.8861 |
| narrow_comfort | 20.735608 (69.324°F) | 20.485608 | 20.985608 | 4315.407575 | 215.770379 | optimal | 0.569949 | 2.0579 | 2.2318 |

| Residual | Unit | Default | Lower preferred | Narrow comfort |
|---|---|---|---|---|
| plant_max_abs_C | °C | 3.329e-12 | 3.663e-12 | 9.592e-14 |
| controller_max_abs_kW | kW | 3.130e-12 | 3.445e-12 | 9.859e-14 |
| initial_max_abs_C | °C | 1.354e-12 | 1.478e-12 | 4.263e-14 |
| air_bound_max_violation_C | °C | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| terminal_air_max_violation_C | °C | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| aggregate_cap_max_violation_kW | kW | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| DR_shortfall_kWh | kWh | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| voltage_max_violation_pu | pu | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| branch_max_violation_kVA | kVA | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| stationarity_max | native coordinates | 2.030e-10 | 2.130e-10 | 2.190e-11 |
| scalar_complementarity_max_USD | USD | 1.284e-07 | 1.474e-07 | 2.019e-09 |
| soc_complementarity_max_USD | USD | 7.209e-11 | 7.727e-11 | 6.254e-12 |
| soc_dual_feasibility_max | native cone coordinates | 0.000e+00 | 0.000e+00 | 0.000e+00 |

All three full-network problems are DCP and solved optimally. The maximum baseline energy-identity error is 0.000e+00 kWh; other-179 baseline power change is 0.000e+00 kW. Maximum P/Q background reconstruction error is 5.684e-14 in kW/kvar. The narrow-comfort case changes the baseline by 0.000e+00 kWh and changes at least one thermostat command by 0.659464°C. H001 has 24 economically active lower indoor bounds in that case. The other homes' optimized commands can change through portfolio coupling even though their preferences, physical parameters and normal baselines remain fixed. The maximum positive-reduction epigraph error across these cases is 5.538e-11 kWh. [Personalized temperature checks](../results/v3_validation_dual_20261120/tables/personalized_temperature_validation.csv) retain all 24 controlled temperatures, actual thermostat commands, indoor bounds and their duals for H001 in each case.

These cases validate mathematical integration, rather than a behavioral response model. Preferred-temperature changes alter the baseline and the 5% task; changing only the comfort interval leaves the baseline/task unchanged and changes the feasible optimized trajectories.

Financial checks use the solved signed net reduction e_j:

$$
r_j=\max(e_j,0),\quad
C_j=1+1.5r_j+0.625r_j^2,\quad
B_j=0.305e_j,\quad \mathrm{benefit}_j=C_j+B_j.
$$

The epigraph variable r is checked against positive solved net reduction, and the reporting objective is reconstructed independently. The fixed reward is paid to the fixed participant set; bill savings can be negative if signed net reduction is negative.

## 3. Actual primal formulation

Let t=0,...,23 and state index k=0,...,24. The actual CVXPY decisions are deviations in electric power, thermostat command, air and mass temperature, and a nonnegative positive-reduction epigraph:

$$
z=(\delta p,\delta u,\delta a,\delta m,r).
$$

Absolute values are recovered from the newly simulated baseline: $p=p^b+\delta p$, $u=T_{normal}+\delta u$, $a=a^b+\delta a$ and $m=m^b+\delta m$. With $\Delta t=0.25$ h,

$$
e_i=-\Delta t\sum_t\delta p_{i,t},\qquad
r_i\ge e_i,\quad r_i\ge0.
$$

The objective excludes the constant 180F:

$$
f(z)=\sum_i\left(c_0r_i+\frac{\beta}{2}r_i^2\right)
+\gamma\Delta t\sum_i\sum_{k=1}^{24}\delta a_{i,k}^2.
$$

It is convex quadratic. Since c0>0 and beta>0, minimizing forces r_i=max(e_i,0). The objective's discomfort is deviation from the individual normal-operation baseline, rather than deviation directly from the customer's preferred setpoint.

### Equality constraints

The initial deviations are zero. With fixed weather, solar, internal gains and heat-pump COP, the exact existing ZOH dynamics become

$$
\begin{aligned}
\delta a_{i,t+1}
 &= A_{i,00}\delta a_{i,t}+A_{i,01}\delta m_{i,t}
   +B_{i,0}COP_{i,t}\delta p_{i,t},\\
\delta m_{i,t+1}
 &= A_{i,10}\delta a_{i,t}+A_{i,11}\delta m_{i,t}
   +B_{i,1}COP_{i,t}\delta p_{i,t},\\
\delta p_{i,t}
 &=k^{eff}_{i,t}\left[
 \delta u_{i,t}-\tfrac12\left(\delta a_{i,t}
   +A_{i,00}\delta a_{i,t}+A_{i,01}\delta m_{i,t}\right)\right].
\end{aligned}
$$

Disturbances cancel in these deviation equations because both trajectories use the same prepared physical model and disturbances. They remain present in the baseline and in the independent absolute-state residual checks. Thermal output is COP*p, an expression rather than a separate independent decision. Write all initial, building and controller equalities compactly as h(z)=0.

### Inequalities and feeder

The economically relevant scalar constraints, written g<=0, are

$$
\begin{array}{ll}
g^{DR}=E_{\mathrm{required}}-\sum_i e_i,&
g^{cap}_t=\sum_i p_{i,t}-\sum_i p^b_{i,t}-b_t,\\
g^{T,L}_i=-\epsilon-\ell_i-\delta a_{i,24},&
g^{T,U}_i=\delta a_{i,24}-\epsilon,\\
g^{a,L}_{i,k}=T_{\min,i}-a_{i,k},&
g^{a,U}_{i,k}=a_{i,k}-T_{\max,i},
\end{array}
$$
where epsilon=5/9°C, and nominal b_t=0 and ell_i=0.

Also retain 0<=p<=Pmax, the separate 18<=u<=22.5°C command bounds, e-r<=0 and -r<=0.

Nodal demand, downstream branch flow and squared bus voltage are affine expressions obtained by substituting the lossless LinDistFlow relationships. They are not extra independent CVXPY decision variables, so the actual implementation has no separate explicit network-balance equality multipliers.

Let w_n,t denote squared voltage, and (fP,fQ) branch flows in per unit on S_B=10,000 kVA. The constraints are

$$
0.9^2\le w_{n,t}\le1.05^2,\qquad
s_{\ell,t}=(S^{max}_\ell/S_B,fP_{\ell,t},fQ_{\ell,t})\in\mathcal Q_3,
$$
with Q_3={(q0,q1,q2):q0>=sqrt(q1²+q2²)}. The feeder topology, impedances and 6,000/2,600 kVA capacities are unchanged.

## 4. Lagrangian and KKT conditions

Use nonnegative multipliers lambda for DR; kappa_t for the cap; tau_i^L,tau_i^U for terminal bounds; eta_i,k^L,eta_i,k^U for air bounds; sigma_n,t^L,sigma_n,t^U for squared-voltage bounds; mu_i for e_i-r_i<=0; and alpha_i for -r_i<=0. Let omega>=0 multiply the remaining electric-power and thermostat bounds. Equality multipliers y are unrestricted.

For each branch/time the conic multiplier is q_l,t=(nu,xiP,xiQ) in the self-dual cone Q_3. The consistent Lagrangian is

$$
\begin{aligned}
\mathcal L={}&f(z)+y^\top h(z)
+\lambda\left(E_{\mathrm{required}}-\sum_i e_i\right)
+\sum_t\kappa_t g^{cap}_t\\
&+\sum_i(\tau_i^L g^{T,L}_i+\tau_i^U g^{T,U}_i)
+\sum_{i,k}(\eta_{i,k}^L g^{a,L}_{i,k}+\eta_{i,k}^U g^{a,U}_{i,k})\\
&+\sum_{n,t}\left[\sigma^L_{n,t}(0.9^2-w_{n,t})
+\sigma^U_{n,t}(w_{n,t}-1.05^2)\right]\\
&+\sum_i\mu_i(e_i-r_i)-\sum_i\alpha_i r_i
+\omega^\top g^{op}(z)
-\sum_{\ell,t}\langle q_{\ell,t},s_{\ell,t}(z)\rangle .
\end{aligned}
$$

The dual function and associated optimization are

$$
d(y,\lambda,\kappa,\tau,\eta,\sigma,\mu,\alpha,\omega,q)
=\inf_{z\in\mathbb R^{\dim z}}\mathcal L(z,y,\lambda,\ldots,q),
\qquad \max d,
$$

subject to the stated nonnegativity restrictions, unrestricted equality multipliers and one dual-cone membership per branch/time. All primal inequalities, including the r domain, are already represented in this Lagrangian. This compact form avoids expanding thousands of coordinates or introducing different model variables.

The minus sign on cone membership is essential. A branch SOC has a three-component dual, rather than only an ordinary nonnegative scalar multiplier.

The KKT conditions are:

1. **Primal feasibility:** h=0, all scalar g<=0, r>=0 and s_l,t in Q_3.
2. **Dual feasibility:** all scalar inequality multipliers are nonnegative; y is free; nu>=sqrt(xiP²+xiQ²).
3. **Complementarity:** each scalar multiplier times its residual is zero; alpha_i*r_i=0; and
   $$
   \langle q_{\ell,t},s_{\ell,t}\rangle
   =\nu S^{max}_\ell/S_B+\xi_P fP+\xi_Q fQ=0.
   $$
4. **Stationarity:** gradient_z L=0. For example,
   $$
   c_0+\beta r_i-\mu_i-\alpha_i=0.
   $$
   The air-state gradient includes 2*gamma*Delta t*delta a for states 1–24; all dynamics, controller, comfort, terminal and substituted network terms must also enter.

For this convex problem, a point satisfying these conditions is globally optimal. A constraint qualification is needed to guarantee existence of multipliers a priori. Here the numerical result is checked using the actual returned duals, primal residuals, complementarity and stationarity, rather than asserting an untested strict-Slater condition. CVXPY's nonnegative r domain is included in the KKT audit by recovering its domain multiplier from the remaining r-gradient.

The [CVXPY dual-variable documentation](https://www.cvxpy.org/tutorial/advanced/index.html#dual-variables) identifies constraint.dual_value as the returned multiplier. The [official SOCP example](https://www.cvxpy.org/examples/basic/socp.html) documents explicit SOC constraints and their dual solutions. The numerical values here are from the pinned local V3 environment.

## 5. V3 dual values and active constraints

### Cumulative DR requirement

The newly extracted V3 multiplier is **lambda_DR=7.006051494 USD/kWh**. The task slack is 8.356e-11 kWh. An additional small kWh of required reduction therefore increases the optimized variable-payment-plus-comfort objective at this local rate. This value is computed afresh; the historical V2 value of approximately 2.3364 USD/kWh is not substituted. The instrumented default objective differs from the previously accepted V3 objective by only 1.009e-07 USD.

The fixed USD 180 participation payment can be added to both compared objective values without changing any derivative. Retail bill savings do not enter f.

### Aggregate HVAC power cap

A cap relaxation b_t is in kW of average power during one quarter-hour:

$$
\frac{\partial J^*}{\partial b_t}=-\kappa_t.
$$

Thus kappa has units USD/kW for that event interval; no additional quarter-hour factor is applied to the reported derivative. If expressed per kWh of extra interval energy, the coefficient is kappa/0.25. This is a local model sensitivity, not an electricity tariff.

| Interval EST | Cap slack kW | kappa USD/kW | Economically active |
|---|---|---|---|
| 12:00–12:15 | 70.19839446 | 0.00000000 | no |
| 12:15–12:30 | 42.77505019 | 0.00000000 | no |
| 12:30–12:45 | 35.43948553 | 0.00000000 | no |
| 12:45–13:00 | 29.86813509 | 0.00000000 | no |
| 13:00–13:15 | 25.67741176 | 0.00000000 | no |
| 13:15–13:30 | 22.63112894 | 0.00000000 | no |
| 13:30–13:45 | 20.53530707 | 0.00000000 | no |
| 13:45–14:00 | 19.23369898 | 0.00000000 | no |
| 14:00–14:15 | 18.80288221 | 0.00000000 | no |
| 14:15–14:30 | 18.93718635 | 0.00000000 | no |
| 14:30–14:45 | 19.80070618 | 0.00000000 | no |
| 14:45–15:00 | 21.39556667 | 0.00000000 | no |
| 15:00–15:15 | 23.95764663 | 0.00000000 | no |
| 15:15–15:30 | 27.38683000 | 0.00000000 | no |
| 15:30–15:45 | 34.94807780 | 0.00000000 | no |
| 15:45–16:00 | 29.06050684 | 0.00000000 | no |
| 16:00–16:15 | 37.13442860 | 0.00000000 | no |
| 16:15–16:30 | 46.26660969 | 0.00000000 | no |
| 16:30–16:45 | 57.37790564 | 0.00000000 | no |
| 16:45–17:00 | 71.81133189 | 0.00000000 | no |
| 17:00–17:15 | 90.32491576 | 0.00000000 | no |
| 17:15–17:30 | 99.51830828 | 0.00000000 | no |
| 17:30–17:45 | 0.00000051 | 0.06906484 | yes |
| 17:45–18:00 | 0.00000001 | 1.03988293 | yes |

There are 2 cap intervals with both slack below 1e-5 kW and multiplier above 1e-6 USD/kW. The largest multiplier is 1.03988293 USD/kW at 17:45 EST. The finite-difference test uses interval 23, the last active interval. Values below the stated numerical threshold are retained in the CSV rather than rounded into claims of binding constraints.

### Terminal air temperature

Increasing ell_i relaxes only home i's terminal lower requirement, so

$$
\frac{\partial J^*}{\partial\ell_i}=-\tau_i^L
\quad[\mathrm{USD/^{\circ}C}].
$$

The upper-bound relaxation has derivative -tau_i^U. Relaxing a shared bilateral band has local derivative -(tau_i^L+tau_i^U), if all other data are fixed. To express these multipliers per °F, multiply by 5/9.

| Bound | Minimum USD/°C | Median USD/°C | Maximum USD/°C | Mean USD/°C | Nonzero >1e-6 |
|---|---|---|---|---|---|
| Lower | 2.71036478 | 2.99026845 | 3.73594570 | 3.08778731 | 180 |
| Upper | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 |

| Home | Type | Bus | Lower slack °C | Lower dual USD/°C | Upper dual USD/°C |
|---|---|---|---|---|---|
| H018 | C | 5 | 0.000000000 | 3.73594570 | 0.00000000 |
| H014 | C | 4 | 0.000000000 | 3.73510102 | 0.00000000 |
| H168 | C | 32 | 0.000000000 | 3.73487281 | 0.00000000 |
| H058 | C | 14 | 0.000000000 | 3.73484250 | 0.00000000 |
| H024 | C | 7 | 0.000000000 | 3.73109059 | 0.00000000 |
| H026 | B | 7 | 0.000000000 | 3.14748877 | 0.00000000 |
| H155 | A | 30 | 0.000000000 | 2.71036478 | 0.00000000 |

The terminal finite-difference home is H026, selected as the upper central order statistic (rank 91 of 180) among homes with active lower terminal constraints.

All 180 lower/upper values are retained in [terminal_temperature_duals.csv](../results/v3_validation_dual_20261120/tables/terminal_temperature_duals.csv). The terminal experiment relaxes only the stated household's lower bound; its physical profile and bus remain fixed.

### Indoor comfort and network

The default minimum voltage is 0.916306511 pu against 0.90 pu; maximum branch loading is 72.515780%. Maximum voltage lower/upper multipliers are 2.079e-09 / 8.614e-10 USD/pu². The largest branch-cone scalar is 3.471e-10 USD/per-unit power, equivalent to 3.471e-14 USD/kVA. Minimum branch capacity slack is 1281.467977 kVA. Default economically active air lower/upper multipliers (>1e-6) number 0/0; H001's narrower-case lower-bound activity is reported separately above. These values are consistent with the feeder remaining slack; no network congestion was introduced.

Voltage multipliers are USD per unit of squared-voltage RHS. A relaxation of a voltage magnitude limit instead includes the chain-rule factor 2*V_limit. The SOC scalar nu is the sensitivity to a per-unit capacity radius; the equivalent marginal benefit of increasing a capacity in kVA is nu/10,000 USD/kVA. The vector components remain part of the conic certificate even when all three are near zero.

Primal network margin and numerical dual size are reported together. A small positive interior-point dual on a slack limit is numerical residue, not evidence of valuable congestion relief.

## 6. Finite-difference validation

These experiments freeze the default customer's prepared baseline and all other model data. Only the indicated RHS changes. The nominal case continues to use exactly 5% reduction; the energy perturbations are derivative checks around that nominal requirement.

| Test | Target | Step | Predicted derivative | Finite secant | Unit | Relative error |
|---|---|---|---|---|---|---|
| dr_plus | portfolio required reduction | 0.100000 | 7.006051494 | 7.011798919 | USD/kWh | 0.08204% |
| dr_minus | portfolio required reduction | -0.100000 | 7.006051494 | 7.000304038 | USD/kWh | 0.08204% |
| cap_relax | interval 23 | 0.100000 | -1.039882928 | -1.035757076 | USD/kW | 0.39676% |
| terminal_relax | H026 | 0.005000 | -3.147488766 | -3.144367271 | USD/degC | 0.09917% |

The central DR secant is 7.006051478 USD/kWh, with 2.265e-07% relative error against the default dual. Its cash-payment component is approximately 3.082005 USD/kWh and weighted-discomfort component 3.924046 USD/kWh. The largest one-sided relative error across the four perturbations is 0.39676%. Each solve meets its actual perturbed constraints and passes the same KKT audit.

The DR check uses ±0.1 kWh and a central secant. The cap test relaxes one active late interval by 0.1 kW; the terminal test relaxes one active household lower bound by 0.005°C. These finite secants approximate local derivatives. They are not exact predictions for a large 1-kWh, 1-kW or 1°C change, across which the active set or marginal cost can change.

Every perturbed solution is checked against its actual perturbed constraint; unperturbed limits, physical equations, indoor bounds, feeder and the remaining terminal/cap restrictions stay enforced.

## 7. Interpretation

At the nominal V3 solution, the marginal objective cost of tightening the event task is about USD 7.0061/kWh. Late-event cap restrictions limit recovery power: their nonzero multipliers identify where additional allowed interval power would lower that objective. The largest terminal-lower multiplier belongs to H018 (type C, bus 5), at 3.735946 USD/°C. Such a multiplier prices the system-level consequence of requiring that home's endpoint to stay close to its normal baseline, including the redistribution of the fixed energy task among homes. It is not a household's measured willingness to accept a temperature change. Slack network limits have negligible marginal value here, so the observed allocation is explained primarily by the DR task, thermal/recovery relationships, comfort and the late aggregate cap. All 180 default endpoints reach the lower recovery band, baseline minus 5/9°C (1°F), rather than the baseline temperature itself. The upper terminal band remains inactive. The narrow-comfort customer instead is held above that recovery-band lower endpoint by its tighter indoor limit.

Individual marginal DR payment c0+beta*r, the portfolio reduction shadow value, a terminal-temperature multiplier and a network capacity multiplier price different perturbations and have different units. They should not be substituted for one another.

The reported DR shadow price values the derivative of variable compensation **plus weighted discomfort**. It is not the derivative of cash expenditure alone and is not an ISO-NE market-clearing price. Preference changes also alter baseline/controller/task data, so lambda_DR alone does not price a complete preferred-temperature change.

## 8. Findings, preservation and reproduction

No mathematical defect in the tested personalized-preference integration was found. All three cases enforce household-specific indoor bounds, refreshed baselines and task/cap/terminal references, the original controller/dynamics and the complete feeder. The default model is numerically equivalent to the previously accepted V3 result. The V3 DR, cap and terminal sensitivities are supported by finite differences, and the network duals match the observed slack margins.

One audit implementation issue was discovered and corrected: CVXPY 1.5.3's automatic expression gradient for the matrix-slice quadratic objective used a vector ordering inconsistent with the stationarity assembly. This did not change the canonicalized optimization objective or invalidate its primal solve. The audit now uses the exact analytical objective gradient. A separate three-coordinate central-difference test (step 1e-5) agrees with that gradient to 1.980e-09; [objective_gradient_audit.csv](../results/v3_validation_dual_20261120/tables/objective_gradient_audit.csv) records the discrepancy and corrected check.

No test case required weakening a constraint or changing any physical/economic assumption. Feasibility for these three inputs is established numerically; arbitrary future preferences still require their own solver feasibility result.

The repository includes the [instrumented solver](../src/optimization.py), [complete analysis script](../scripts/v3_dual_analysis.py) and [report builder](../scripts/build_v3_dual_report.py). Constraint references and zero-default RHS parameters support the analysis while preserving the nominal model. Frontend files, economic parameters and accepted numerical inputs/results were checked by file hashes.

Recompute the three personalized cases and four finite-difference perturbations from the repository root:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B scripts\v3_dual_analysis.py --case all
```

Rebuild this report from the saved numerical results without optimization:

```powershell
.\work\venv\Scripts\python.exe -X utf8 -B scripts\build_v3_dual_report.py
```

The analysis writes to results/v3_validation_dual_20261120 and keeps temporary files under work/. The published snapshots retain the solved states, full constraint duals, regenerated baselines and numerical summaries. Platform startup instructions are in the [root README](../README.md#installation-and-reproduction).

Supporting numerical tables:

- [Aggregate cap duals: 24 intervals](../results/v3_validation_dual_20261120/tables/aggregate_cap_duals.csv)
- [Terminal duals: 180 homes](../results/v3_validation_dual_20261120/tables/terminal_temperature_duals.csv)
- [Indoor comfort duals](../results/v3_validation_dual_20261120/tables/indoor_temperature_duals.csv)
- [Voltage duals](../results/v3_validation_dual_20261120/tables/voltage_duals.csv)
- [Full branch-cone duals](../results/v3_validation_dual_20261120/tables/branch_cone_duals.csv)
- [Finite differences](../results/v3_validation_dual_20261120/tables/finite_differences.csv)
- [Sensitivity summary](../results/v3_validation_dual_20261120/tables/sensitivity_summary.json)
