# Data Sources

Physical inputs shared by Version 2 and the local customer-platform extension: **January 25, 2026, 12:00–18:00 EST**, 180 households and 24 fifteen-minute intervals.

## Input map

| Model input | Origin | Repository files |
|---|---|---|
| Regional load shape | ISO New England weekly load chart | [Load scaling](data/processed/heterogeneous/load_scaling_24.csv) |
| Outdoor temperature | Boston Logan ASOS/METAR records archived by IEM | [Weather records](data/original/weather_BOS_raw.csv), [15-minute inputs](data/processed/heterogeneous/weather_24.csv) |
| Solar radiation | NASA POWER hourly radiation | [API snapshot](data/original/solar_power.json), [weather inputs](data/processed/heterogeneous/weather_24.csv) |
| Network topology, impedance and reference load | MATPOWER case33bw | [Original case](data/original/case33bw.m), [buses](data/processed/heterogeneous/buses.csv), [branches](data/processed/heterogeneous/branch_limits.csv) |
| Heat pump performance | Mitsubishi Electric FS18 submittal, January 2024 edition | [Extracted manufacturer points](data/original/hp_source_test_points.csv) |
| Internal sensible heat | LBNL occupant heat value, combined with study occupancy and appliance settings | [Base archetypes](data/v1_reference/archetypes.csv), [household HP inputs](data/processed/heterogeneous/hp_performance.csv) |
| Household properties and placement | Fixed study archetypes, bus assignment and seeded variation | [180 households](data/processed/heterogeneous/houses_180.csv) |
| Compensation calibration | Study base price and historical CPUC residential ELRP price reference | [Economic parameters](config/economic_parameters.json) |
| Operating bounds and solver settings | Fixed study configuration | [Scenario configuration](config/scenarios.json), [optimization code](src/optimization.py) |

## 1. Event and regional load

**Source:** ISO New England, *Weekly Market Summary: January 19–25, 2026*, page 15. [Official PDF](https://www.iso-ne.com/static-assets/documents/100031/we_2026_01_25_weekly_final.pdf) · [Saved PDF](data/original/iso_weekly_20260125.pdf)

The afternoon event uses the blue **Actual Load** curve. Hourly values were extracted from the PDF's vector coordinates and rounded to 100 MW; the retained working reading precision is approximately ±300 MW.

The six event hours are normalized by their maximum:

$$\lambda_t=\frac{L_t}{\max_{s\in\mathrm{event}}L_s}.$$

Each hourly value is held for four control intervals. The resulting 24-point series scales the standard feeder's nodal reference loads. Demand values and normalized factors are stored together in [load_scaling_24.csv](data/processed/heterogeneous/load_scaling_24.csv).

| Setting | Value |
|---|---|
| Local event | January 25, 2026, 12:00–18:00 EST |
| UTC event | January 25, 2026, 17:00–23:00 UTC |
| Interval length | 0.25 h |
| Control intervals / state times | 24 / 25 |
| Normalization | Maximum load within the event |

## 2. Weather and solar radiation

### Outdoor temperature

**Source:** Iowa Environmental Mesonet, *ASOS/METAR Archive*, Boston Logan station BOS/KBOS, January 25–26, 2026. [Original query](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=BOS&data=tmpf&data=sknt&year1=2026&month1=1&day1=25&year2=2026&month2=1&day2=27&tz=Etc%2FUTC&format=onlycomma&latlon=yes&elev=no&missing=M&trace=T&direct=no&report_type=3&report_type=4)

The saved records contain UTC timestamps and temperature in Fahrenheit. Regular and special METAR reports are retained. Temperature is linearly interpolated between surrounding observations at each control interval's midpoint, then converted:

$$T_C=(T_F-32)\frac59.$$

[weather_24.csv](data/processed/heterogeneous/weather_24.csv) retains the interval start, sampling midpoint, surrounding observation timestamps and temperature values. This series enters building disturbances, heat pump performance interpolation and controller feedforward.

### Solar radiation

**Source:** NASA POWER, hourly ALLSKY_SFC_SW_DWN, SYN1DEG, January 25, 2026; 42.3606°N, 71.0097°W; UTC. [API query](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN&community=RE&longitude=-71.0097&latitude=42.3606&start=20260125&end=20260125&format=JSON&time-standard=UTC) · [Hourly data documentation](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/)

| Event hour, EST | Hourly radiation, Wh/m² |
|---|---:|
| 12:00–13:00 | 89.10 |
| 13:00–14:00 | 95.28 |
| 14:00–15:00 | 65.65 |
| 15:00–16:00 | 39.33 |
| 16:00–17:00 | 8.30 |
| 17:00–18:00 | 0.00 |

Over one hour these values equal average irradiance numerically in W/m². Each is held for four control intervals. The product is gridded radiation. Its conversion to building heat uses selected effective apertures of **8 / 10 / 12 m²** for A/B/C:

$$Q_{\mathrm{sol},i,t}=\frac{GHI_tA_{\mathrm{eff},i}}{1000}\quad[\mathrm{kW_{th}}].$$

The effective aperture combines window area, transmission, orientation and shading. The selected air/mass allocation is **0.5 / 0.5**.

## 3. Buildings and internal gains

### Base archetypes

The following are the supplied study settings, retained in [archetypes.csv](data/v1_reference/archetypes.csv).

| Parameter | Unit | A | B | C |
|---|---|---:|---:|---:|
| Participating households | count | 90 | 54 | 36 |
| Floor area | ft² | 1,600 | 1,950 | 2,200 |
| External resistance, $R_{ao}$ | K/kW | 2.632 | 3.571 | 5.000 |
| Air–mass resistance, $R_{am}$ | K/kW | 0.450 | 0.400 | 0.350 |
| Air capacitance, $C_a$ | kWh/K | 0.450 | 0.550 | 0.620 |
| Mass capacitance, $C_m$ | kWh/K | 2.200 | 2.650 | 3.000 |
| Equivalent occupancy | persons | 2.0 | 2.5 | 3.0 |
| Appliance/lighting sensible gain | W/m² | 2.0 | 2.0 | 2.0 |
| Effective solar aperture | m² | 8 | 10 | 12 |

### Internal sensible heat

**Source value:** Lawrence Berkeley National Laboratory, *Home Energy Saver: Internal Gains*: **230 Btu/h/person**, approximately 67.406346 W/person. [LBNL documentation](https://hes-documentation.lbl.gov/calculation-methodology/calculation-of-energy-consumption/heating-and-cooling-calculation/internal-gains)

This value is combined with the study occupancy and appliance/lighting setting:

$$Q_{\mathrm{int},k}=0.002A_k+N_{\mathrm{occ},k}\times230\times0.0002930710701722222.$$

Here $A_k$ is in m² and $Q_{\mathrm{int}}$ is in kWth. The resulting A/B/C gains are **0.4321024203 / 0.5308377213 / 0.6109924144 kWth**. These fixed sensible gains enter the air-node balance.

### Household variation and initialization

The household distributions are selected study settings.

| Parameter | Household definition |
|---|---|
| Normal thermostat temperature | $TN(20,0.5^2;19,21)$ °C; center 68°F, scale 0.9°F, bounds 66.2–69.8°F |
| External resistance | $R_{ao,i}=R_{ao,k}[1+U(-0.15,0.15)]$ |
| Mass capacitance | $C_{m,i}=C_{m,k}[1+U(-0.20,0.20)]$ |
| Sampling | Independent parameter vectors; NumPy generator seed **20261114** |
| Initial temperatures | $T_{a,i,0}=T_{m,i,0}=T_{\mathrm{normal},i}$ |
| Normal baseline command | Constant $T_{\mathrm{normal},i}$ for each household |

The realized values and original bus assignment are stored in [houses_180.csv](data/processed/heterogeneous/houses_180.csv). $R_{am}$, $C_a$, equipment scaling, controller gain, internal-gain settings and solar aperture remain fixed within each type.

## 4. Heat pump performance and thermostat response

### Manufacturer performance

**Source:** Mitsubishi Electric, *MSZ-FS18NA-U1 / MUZ-FS18NAH-U1 Submittal*, form **202401**, page 1. [Manufacturer PDF](https://www.mitsubishitechinfo.ca/sites/default/files/SB_MSZ-FS18NA-U1_MUZ-FS18NAH-U1_202401.pdf) · [Saved numerical extraction](data/original/hp_source_test_points.csv)

| Outdoor temperature, °F (°C) | Maximum electrical input, kW | Maximum heat, Btu/h | Maximum heat, kWth |
|---|---:|---:|---:|
| −13 (−25) | 2.63 | 17,100 | 5.0115153 |
| 5 (−15) | 3.25 | 23,000 | 6.7406346 |
| 17 (−8.333333) | 3.82 | 27,000 | 7.9129189 |
| 47 (8.333333) | 3.99 | 30,000 | 8.7921321 |

Conversion: **1 Btu/h = 0.0002930710701722222 kWth**. Maximum electrical input and thermal output are interpolated separately at each interval's outdoor temperature; $COP=Q_{\max}/P_{\max}$. The interpolation domain is −25 to 8.333333°C.

### Equipment scaling

Type-specific reference inputs are study settings applied to the manufacturer curve.

| Setting | A | B | C |
|---|---:|---:|---:|
| Maximum electrical input at 5°F (−15°C), kW | 6.8 | 5.1 | 3.7 |
| Scale applied to both electrical and thermal maxima | 6.8/3.25 | 5.1/3.25 | 3.7/3.25 |
| Controller gain $k_{\mathrm{inst}}$, kW/K | 3.40 | 2.55 | 1.85 |

The interval COP is applied to modeled average electrical input. Each household's capacity, COP, gains and response coefficients are saved in [hp_performance.csv](data/processed/heterogeneous/hp_performance.csv).

### Controller coefficients

The controller uses the study setting $\alpha=0.5$. Effective coefficients are calculated from the household's discrete air-node input coefficient $B_{d,a}$:

$$P_{\mathrm{bias},i,t}=\frac{(T_{\mathrm{normal},i}-T_{\mathrm{out},t})/R_{ao,i}-Q_{\mathrm{int},i}-Q_{\mathrm{sol},i,t}}{COP_{i,t}},$$

$$d_{i,t}=1+\alpha k_{\mathrm{inst},i}B_{d,a,i}COP_{i,t},\qquad k_{\mathrm{eff},i,t}=\frac{k_{\mathrm{inst},i}}{d_{i,t}},\qquad P_{\mathrm{bias,eff},i,t}=\frac{P_{\mathrm{bias},i,t}}{d_{i,t}}.$$

Electrical input follows the original thermostat-response equation with $0\le P^{HP}_{i,t}\le P_{\max,i,t}$. Thermal output is $COP_{i,t}P^{HP}_{i,t}$.

## 5. Distribution network and background load

**Source:** MATPOWER, *case33bw.m*, the Baran–Wu 33-bus radial benchmark. [MATPOWER source](https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case33bw.m) · [Repository snapshot](data/original/case33bw.m)

The closed-branch topology, impedances and static nodal P/Q values are retained: **33 buses, 32 closed branches, 3,715 kW and 2,300 kvar** of static reference demand.

| Parameter | Value | Origin |
|---|---|---|
| Bus set and reference bus | 33 buses; bus 1 is the reference bus | MATPOWER case, bus IDs and bus types |
| Closed-branch connectivity | 32 branches; original radial topology retained | MATPOWER case, from/to bus IDs and branch status |
| Normally open tie branches | 5 branches excluded from the operating feeder | MATPOWER case, branch status = 0 |
| Line resistance and reactance | Original R/X values for all 32 closed branches, in Ω | MATPOWER case; converted to per unit using the impedance base below |
| Static nodal active-power demand | Original values at all 33 buses; total 3,715 kW | MATPOWER case, Pd column |
| Static nodal reactive-power demand | Original values at all 33 buses; total 2,300 kvar | MATPOWER case, Qd column |
| Line-to-line voltage base | 12.66 kV | MATPOWER case |
| Total three-phase power base | 10 MVA | MATPOWER case |
| Impedance base | 16.02756 Ω | Derived from MATPOWER bases: $Z_{base}=V_{base,LL}^{2}/S_{base,3\phi}=12.66^{2}/10$ |
| Slack voltage | 1.00 pu | Study setting, matching the MATPOWER reference-bus voltage |
| Voltage bounds | 0.90–1.05 pu | Study setting; original non-reference-bus bounds are 0.90–1.10 pu |
| Capacity: 1–2, 2–3, 3–4, 4–5, 5–6 | 6,000 kVA each | Study setting |
| Capacity: remaining 27 closed branches | 2,600 kVA each | Study setting |
| Heat pump power factor | 0.98 lagging | Study setting |

Branch capacities are assigned study limits; the source case's rateA entries are zero. The selected limits are saved in [branch_limits.csv](data/processed/heterogeneous/branch_limits.csv).

Nodal reference demand uses the regional scaling factor. Background load is computed by subtracting the participating heat pumps' normal baseline:

$$P^{bg}_{n,t}=\lambda_tP^0_n-\sum_{i\in H_n}P^{base}_{i,t},\qquad Q^{bg}_{n,t}=\lambda_tQ^0_n-\sum_{i\in H_n}P^{base}_{i,t}\tan(\arccos0.98).$$

The results are in [bus_loads_24.csv](data/processed/heterogeneous/bus_loads_24.csv). LinDistFlow uses squared voltage, lossless branch balances and exact apparent-power capacity circles. Network power in kW/kvar is divided by the 10,000 kVA base for per-unit equations.

## 6. Comfort, terminal state and task

These are the study's retained operating settings.

| Parameter | Current value |
|---|---|
| Thermostat command bounds | 18–22.5°C / 64.4–72.5°F |
| Indoor air bounds, states 1–24 | 18–22.5°C / 64.4–72.5°F |
| Terminal air deviation from the individual baseline | ±5/9°C / ±1°F |
| Terminal mass constraint | Disabled |
| Setpoint ramp constraint | Disabled |
| Electrical-power lower bound | 0 kW |
| Main aggregate power constraint | $\sum_iP^{HP}_{i,t}\le\sum_iP^{base}_{i,t}$ for every interval |
| Cumulative reduction task | 5% of the corresponding six-hour baseline |

The heterogeneous baseline is **4,315.407575283949 kWh** and the fixed main task is **215.77037876419746 kWh**, calculated with $\Delta t=0.25$ h. [Baseline summary](data/processed/heterogeneous/baseline_summary.json) · [Baseline arrays](data/processed/heterogeneous/baseline.npz)

The homogeneous comparison restores base-type R/C values and 20°C normal commands, then calculates its own baseline and 5% task. Its inputs are stored under [homogeneous](data/processed/homogeneous).

## 7. Archived V2 compensation and comfort weight

Household payment uses positive net event reduction:

$$r_i=\max(E_{\mathrm{red},i},0),\qquad C_i(r_i)=c_0r_i+\frac{\beta}{2}r_i^2,\qquad c_i^{marginal}=c_0+\beta r_i.$$

**Price reference:** California Public Utilities Commission, *Emergency Load Reduction Program*. The historical residential Power Saver Rewards group paid **$1/kWh** for incremental reduction through the 2025 program year. This supplies the higher marginal-price reference used in calibration. [CPUC program description](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/demand-response-dr/emergency-load-reduction-program)

| Parameter | Current value | Selection |
|---|---|---|
| Base price $c_0$ | 0.50 USD/kWh | Retained study base price |
| Reference reduction $r_{ref}$ | 1.1987243264677636 kWh | $0.05E_{base}/180$ |
| Reference marginal price $c_{ref}$ | 1.00 USD/kWh | Historical residential ELRP price reference |
| Curvature $\beta$ | 0.41711008024116053 USD/kWh² | $(c_{ref}-c_0)/r_{ref}$ |
| Comfort weight $\gamma_C$ | 0.4495216224254114 USD/(°C²h) | $C(r_{ref})/(1\mathrm{°C}^2\times2\mathrm{h})$ |
| Equivalent $\gamma_F$ | 0.13874124148932448 USD/(°F²h) | $\gamma_C/3.24$ |

The increasing-marginal schedule and comfort valuation are study settings. The nine combinations use 0.5×, 1× and 2× the default β and γ; the linear comparison sets β to zero. See [economic_parameters.json](config/economic_parameters.json) and [compensation_reference.csv](results/tables/compensation_reference.csv).

## 8. Derived inputs and numerical conventions

Continuous 2R2C matrices are built from each household's R/C values. Exact zero-order-hold discretization uses the augmented matrix exponential at **0.25 h**, producing 180 sets of $A_d$, $B_d$ and $E_d$, followed by the controller-coefficient calculation.

| Quantity | File |
|---|---|
| Household parameters and bus assignment | [houses_180.csv](data/processed/heterogeneous/houses_180.csv) |
| Continuous and discrete RC matrices | [building_matrices.json](data/processed/heterogeneous/building_matrices.json) |
| COP, capacity, gains and controller coefficients | [hp_performance.csv](data/processed/heterogeneous/hp_performance.csv) |
| Baseline commands, powers, air/mass temperatures and backgrounds | [baseline.npz](data/processed/heterogeneous/baseline.npz) |
| Time, bounds, bases and scenario settings | [scenarios.json](config/scenarios.json) |
| Economic calibration and sensitivity multipliers | [economic_parameters.json](config/economic_parameters.json) |

Calculations use Celsius and SI units. Fahrenheit display follows $T_F=1.8T_C+32$; differences scale by 1.8, squared-temperature comfort by 3.24, and its weight by $1/3.24$. States are indexed 0–24 and intervals 0–23. The comfort objective evaluates states 1–24.

The environment is pinned in [requirements.txt](requirements.txt). The active solver is CLARABEL with absolute/relative gap and feasibility tolerances of $10^{-8}$ and a 200-iteration limit.

## 9. Winter emergency compensation

The local customer platform uses [emergency_parameters.json](config/emergency_parameters.json). The original V2 economic configuration and saved results remain available for comparison.

| Input | Adopted value | Basis |
|---|---:|---|
| Fixed participation reward, F | $1 per enrolled household per event | Selected event reward; 27% of total payment at 1.2 kWh |
| Initial marginal rate, c0 | $1.50/kWh | Selected scarcity-event rate between the existing $1 residential and $2 non-residential ELRP reference levels |
| Increasing marginal coefficient, beta | $1.25/kWh² | Selected escalation; marginal payment reaches $3/kWh at 1.2 kWh |
| Comfort weight, gamma | $1.3480869982463206/(°C²h) | Variable reward at the unchanged 1.1987243265 kWh reference divided by 2 °C²h |
| Retail electricity price | $0.305/kWh | User-selected Massachusetts residential all-in energy-price assumption |

**Compensation reference:** [CPUC ELRP](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/demand-response-dr/emergency-load-reduction-program), reviewed November 17, 2026, lists $1/kWh for the residential 2022–2025 group and $2/kWh for non-residential participation. These reference levels motivate the selected event schedule. F, c0, beta and the increasing-marginal functional form are study choices.

Payment is F + c0*r + beta*r²/2, where r is positive household net event reduction. Fixed rewards apply to the fixed set of 180 participants. The $180 participation total is reported separately from variable compensation. The solver minimizes variable compensation plus weighted discomfort. Retail savings and participation rewards are absent from that objective.

| Positive event reduction | Fixed reward | Variable reward | Total DR reward | Marginal rate |
|---|---:|---:|---:|---:|
| 0 kWh | $1.00 | $0.00 | $1.00 | $1.50/kWh |
| 0.5 kWh | $1.00 | $0.90625 | $1.90625 | $2.125/kWh |
| 1.2 kWh | $1.00 | $2.70 | $3.70 | $3.00/kWh |
| 2.0 kWh | $1.00 | $5.50 | $6.50 | $4.00/kWh |

Comfort calibration uses only the variable reward: gamma = (1.5*r_ref + 0.625*r_ref²)/2. The reference remains fixed across customer experiments, so changes in a customer's baseline do not silently change the payment schedule or the comfort weight.

### Retail bill savings

No retail price was present in the executable V2 economic configuration or the archived midterm configuration. The adopted $0.305/kWh is the user's specified uniform simulation price. Benchmark context is [EIA Electric Power Annual, Table 2.10](https://www.eia.gov/electricity/annual/table.php?t=epa_02_10.html), which reports a 2025 Massachusetts residential average of 30.41 cents/kWh. The model uses the chosen flat energy price to value changes in purchased electricity; fixed utility charges stay constant.

Bill savings = 0.305 * signed household net energy reduction. Total customer benefit = fixed reward + variable reward + bill savings. A household with increased net consumption therefore has negative bill savings. All financial totals are calculated in Python from the solved trajectories.

## 10. Personalized household inputs

The customer record is H001 from the fixed [180-household realization](data/processed/heterogeneous/houses_180.csv). Profile retrieval returns the same physical record on each request. Customer inputs supply preferred temperature and minimum/maximum indoor air temperatures. The default display is Fahrenheit; conversion to Celsius occurs before model preparation.

The selected household keeps its archetype, bus, R/C parameters and heat pump curves. Its normal preference, initial air/mass temperatures and feedforward coefficients are updated through the existing preparation code. Indoor comfort bounds are household-specific; thermostat commands retain the separate 18–22.5°C equipment limits. The other 179 households retain their values.

The existing baseline simulator regenerates the selected home's normal trajectory, portfolio baseline and nodal background subtraction. The reduction task is always 5% of that updated portfolio baseline. Every customer run uses all 180 homes, all 24 intervals and the complete network-constrained CLARABEL formulation. Terminal air recovery remains ±5/9°C relative to the updated individual baseline.

Source inputs and original V2 results stay in place. New input snapshots, job logs and results are saved in platform/work/runs/ on the project drive. Customer exports include the solved trajectories, actual configuration, fixed household realization and regenerated baseline.
