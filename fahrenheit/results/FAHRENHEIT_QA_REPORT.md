# Fahrenheit-Native Optimization Rebuild - QA Report

Branch `fahrenheit-native` (local). The `midterm-final` tag, `runtime/`, `results/`, `research/` and all archived files are unchanged; everything new lives under `fahrenheit/`. Model: **Dummy placeholder physics** (no EnergyPlus surrogate). Results describe this simplified model only, not real houses or the ISO-NE system.

## Frozen settings

| Parameter | Value |
|---|---|
| Preferred indoor temperature | 70 F |
| Hard comfort bounds | 68-72 F |
| Setpoint bounds | 66-74 F |
| Comfort normalization | 2 F |
| Initial indoor temperature | 70 F |
| Horizon / interval | 6 h / 15 min (24 steps) |
| HVAC availability | fixed ON |
| alpha* / comfort weight | 0.4 / 0.6 |
| P_ref (Fixed 70 F, H0, kW) | A 5.1363, B 3.5312, C 2.0866, D 2.7021 |

## A. Unit migration and equivalence

- Physics: 9984 model steps (416 trajectories, 4 houses, H0/H3-H9 + an extreme -32..14 C tape) match to 7.1e-14 F and 5.6e-14 kW (tolerance 1e-9). Covered branches: COP clipped low/high, zero-power request, power saturation ({'COP_clipped_min': 195, 'COP_clipped_max': 156, 'zero_power_request': 624, 'power_saturated': 392}).
- Conversions: C, U, K divided by 1.8 (per F); COP slope divided by 1.8 and anchored at 17.6 F (= -8 C); kW/kWh unchanged; time constants C/U identical. Parameters verified against `config/midterm_config.json`.
- Whole pipeline with the old settings expressed in F: Fixed and Simple identical to the Celsius run (<=1e-14); Rolling MPC within 4.7e-04 F setpoint / 3.8e-04 kW (SLSQP iterates on rescaled variables).

## C/D. Alpha sweep and weight

| alpha | Comfort RMS (F) | Portfolio peak reduction | Heating peak reduction | Heating kWh/house |
|---:|---:|---:|---:|---:|
| 0.0 | 0.0000 | 0.000% | 0.000% | 16.347 |
| 0.2 | 0.5243 | 3.908% | 4.758% | 15.740 |
| 0.4 | 0.8218 | 6.347% | 7.728% | 15.355 |
| 0.6 | 1.1472 | 9.535% | 11.609% | 14.918 |
| 0.8 | 1.5127 | 15.703% | 19.118% | 14.330 |
| 1.0 | 1.6616 | 18.282% | 22.451% | 13.982 |

`alpha_sweep.py` is not in the archive (listed as excluded), so this port could not re-execute the historical normalization. Diagnostic: min-max normalization over all six points reproduces the historical alpha=0.4 on the old settings and selects 0.4 on the new settings; normalizing over the four candidates only would select 0.6. **alpha* = 0.4** was frozen from the historical rule as run by the parallel executor (reported by the user), consistent with that diagnostic, before any formal evaluation.

## E. Formal results (H0 reference window, Jan 25 12:00-18:00 EST)

| Strategy | Setpoint | Portfolio peak (kW/house) | Reduction vs Fixed | Heating peak (kW/house) | Comfort RMS (F) | Heating kWh/house | End T (F) | Violations |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed | 70 F | 4.0957 | 0.000% | 3.3640 | 0.0000 | 16.347 | 70.000 | 0 |
| Simple | 69.046 F (RMS-matched) | 3.8317 | 6.445% | 3.0963 | 0.8219 | 15.209 | 69.052 | 0 |
| Rolling MPC | optimized | 3.8357 | 6.347% | 3.1041 | 0.8218 | 15.355 | 69.278 | 0 |

On H0 the comfort-matched Simple setback still has a slightly lower portfolio peak than Rolling MPC (as in the Celsius archive).

### Comfort-matched comparison (H3/H4/H5)

| Case | Matched Simple | RMS error (F) | Rolling - Simple portfolio peak (kW/house) | Old Celsius archive | Rolling - Simple heating kWh |
|---|---:|---:|---:|---:|---:|
| H3 | 69.809 F | +0.000188 | -0.108923 | -0.103556 | -0.1037 |
| H4 | 69.861 F | +0.000228 | -0.122344 | -0.116438 | -0.0711 |
| H5 | 69.892 F | -0.000139 | -0.129702 | -0.123866 | -0.0309 |

### Timing sweep (Simple held at the H0-matched setpoint)

| Case | Simple reduction | MPC reduction | MPC RMS (F) | Fixed peak time | MPC peak time |
|---|---:|---:|---:|---|---|
| H0 | 6.445% | 6.347% | 0.8218 | 01-25T12:00 | 01-25T12:00 |
| H3 | 2.532% | 3.092% | 0.1644 | 01-25T03:45 | 01-25T01:45 |
| H4 | 1.838% | 3.171% | 0.1195 | 01-25T03:45 | 01-25T01:45 |
| H5 | 1.534% | 3.252% | 0.0932 | 01-25T03:45 | 01-25T01:45 |
| H7 | 1.482% | 1.154% | 0.1219 | 01-25T01:45 | 01-25T01:45 |
| H8 | 1.438% | 0.519% | 0.1257 | 01-25T01:30 | 01-25T01:30 |
| H9 | 1.555% | -0.633% | 0.1264 | 01-24T23:45 | 01-25T00:30 |

The uncontrolled-comfort timing sweep changes sign across alignments (H9 MPC is worse than Fixed); the comfort levels differ, so these raw differences are not isolated timing value.

## F. Optimality / fairness audit

- Solver: 672 SLSQP solves, all successful; minimum constraint slack -7.2e-10 F (tolerance 1e-6); max 77 iterations, none at the 600 limit.
- Determinism: H0 Rolling MPC re-executed in the audit reproduces the formal run (max diff 0.0e+00).
- Multi-start: 96 H0 cycles x 6 alternative starts; largest objective improvement found 9.65e-07 (cycles improved by >1e-4: 0, failed starts: 0). Local optima only; no global-optimality claim.
- Constant-candidate dominance: 96/96 H0 plans are no worse than the best of 33 feasible constant setpoints (66-74 F); 96/96 beat the Simple candidate (69.046 F).
- External conditions: identical weather/background hashes, initial 70 F state, P_ref and weights across strategies in every case: True.
- Comfort matching: all |RMS error| <= 0.001 F: True.
- Rolling 6 h vs fixed evaluation window (H0): Event-Aligned counterfactual portfolio peak 3.8357 vs rolling 3.8357 kW/house; RMS 0.7140 vs 0.8218 F. The H0 peak falls in the first interval, so it is unchanged; but the rolling controller spends comfort on predicted load after the 18:00 window end, which the fixed window does not score. The rolling/fixed-window mismatch therefore biases the H0 comfort comparison against Rolling MPC.
- Horizon end effect: no terminal constraint or cost; 0/96 H0 plans end at the 68 F bound. H0 end-of-window stored-heat deficit vs Fixed: MPC 1.616 kWh_th/house, Simple 2.103.
- Units: indoor 68.472-70.250 F, setpoints 68.025-70.283 F, all within bounds: True.
- Provenance: every formal trajectory was re-solved by `s04_formal_experiments.py`; no archived trajectory or result file was read. Overall audit pass: **True**.

## Remaining limitations

- Dummy placeholder physics with identical plant and prediction models (optimistic integration test); not a validated House/HVAC surrogate.
- alpha* comes from the historical rule as run elsewhere; this repository cannot re-execute that script.
- Comfort matching covers population RMS only; three windows do not establish a general causal forecast advantage.
- No terminal cost: savings inside the window are partly borrowed heat (see end-effect deficit).
- Background load and weather proxies and their timestamp assumptions are unchanged from the archive.
- Environment: Python 3.13 / NumPy 2.5.3 / SciPy 1.18.1; the archive used Python 3.12, and its own Rolling MPC regression reproduces here to ~8e-5 C.

## Reproduce

```text
python fahrenheit/scripts/s01_unit_equivalence.py      # A  (~3 min)
python fahrenheit/scripts/s02_alpha_sweep.py           # B+C (~20 min, incl. old-settings diagnostic)
python fahrenheit/scripts/s03_weight_selection.py     # D gate record
python fahrenheit/scripts/s03b_plot_alpha_sweep.py
python fahrenheit/scripts/s04_formal_experiments.py   # E  (~7 min)
python fahrenheit/scripts/s05_audit.py                # F  (~20 min)
python fahrenheit/scripts/s06_outputs.py              # G  tables + figures
python fahrenheit/scripts/s07_report.py
```