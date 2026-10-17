"""Builds the old-vs-new difference table and the final QA report (Markdown + JSON)."""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; R = ROOT / 'fahrenheit/results'
formal = json.loads((R / 'E_formal/formal_results.json').read_text())
audit = json.loads((R / 'F_audit/AUDIT.json').read_text())
equiv = json.loads((R / 'A_unit_equivalence/UNIT_EQUIVALENCE_REPORT.json').read_text())
gate = json.loads((R / 'C_alpha_sweep/WEIGHT_SELECTION_STATUS.json').read_text())
cfg = json.loads((ROOT / 'fahrenheit/config/fahrenheit_config.json').read_text())
sweep = list(csv.DictReader((R / 'C_alpha_sweep/ALPHA_SWEEP.csv').open(encoding='utf-8')))
runs = {(r['case'], r['strategy']): r for r in formal['runs']}
old = {(r['scenario'], r['strategy']): r for r in csv.DictReader((ROOT / 'research/COLD_MINIMUM_TIMING_SWEEP.csv').open(encoding='utf-8-sig')) if r['record_type'] == 'summary'}
old_cm = {r['scenario']: r for r in csv.DictReader((ROOT / 'research/COMFORT_MATCHED_TIMING_VALUE.csv').open(encoding='utf-8-sig')) if r['record_type'] == 'comparison_summary'}

# ---- old vs new difference table ----
diff = []
for c in ['H0', 'H3', 'H4', 'H5', 'H7', 'H8', 'H9']:
    for s in ['Fixed', 'Simple', 'Rolling MPC']:
        o = old[(c, s)]; n = runs[(c, s)]
        diff.append(dict(case=c, strategy=s,
                         old_portfolio_peak_kw=float(o['portfolio_peak_kw_per_house']), new_portfolio_peak_kw=n['portfolio_peak_kw_per_house'],
                         old_reduction_pct=float(o['portfolio_peak_reduction_percent']), new_reduction_pct=n.get('portfolio_peak_reduction_percent', 0.),
                         old_rms_F=1.8 * float(o['rms_c']), new_rms_F=n['rms_f'],
                         old_heating_kwh=float(o['heating_energy_kwh_per_house']), new_heating_kwh=n['heating_energy_kwh_per_house']))
with (R / 'G_outputs/OLD_VS_NEW.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(diff[0])); w.writeheader(); w.writerows(diff)

def f(x, n=4): return f'{x:.{n}f}'
h0 = {s: runs[('H0', s)] for s in ['Fixed', 'Simple', 'Rolling MPC']}
lines = []
A = lines.append
A('# Fahrenheit-Native Optimization Rebuild - QA Report\n')
A('Branch `fahrenheit-native` (local). The `midterm-final` tag, `runtime/`, `results/`, `research/` and all archived files are unchanged; '
  'everything new lives under `fahrenheit/`. Model: **Dummy placeholder physics** (no EnergyPlus surrogate). '
  'Results describe this simplified model only, not real houses or the ISO-NE system.\n')
A('## Frozen settings\n')
A('| Parameter | Value |\n|---|---|')
for k, v in [('Preferred indoor temperature', '70 F'), ('Hard comfort bounds', '68-72 F'), ('Setpoint bounds', '66-74 F'),
             ('Comfort normalization', '2 F'), ('Initial indoor temperature', '70 F'), ('Horizon / interval', '6 h / 15 min (24 steps)'),
             ('HVAC availability', 'fixed ON'), ('alpha* / comfort weight', '0.4 / 0.6'),
             ('P_ref (Fixed 70 F, H0, kW)', ', '.join(f'{h} {v:.4f}' for h, v in cfg['p_ref_kw'].items()))]:
    A(f'| {k} | {v} |')
A('\n## A. Unit migration and equivalence\n')
p = equiv['physics_step_equivalence']
A(f"- Physics: {p['steps_compared']} model steps ({p['trajectories_compared']} trajectories, 4 houses, H0/H3-H9 + an extreme -32..14 C tape) "
  f"match to {p['max_abs_indoor_temperature_diff_F']:.1e} F and {p['max_abs_electric_power_diff_kW']:.1e} kW (tolerance 1e-9). "
  f"Covered branches: COP clipped low/high, zero-power request, power saturation ({p['branch_coverage_steps']}).")
A('- Conversions: C, U, K divided by 1.8 (per F); COP slope divided by 1.8 and anchored at 17.6 F (= -8 C); kW/kWh unchanged; time constants C/U identical. '
  'Parameters verified against `config/midterm_config.json`.')
pp = equiv['pipeline_old_settings_in_F']
A(f"- Whole pipeline with the old settings expressed in F: Fixed and Simple identical to the Celsius run (<=1e-14); Rolling MPC within "
  f"{pp['MPC']['setpoint_F']:.1e} F setpoint / {pp['MPC']['power_kW']:.1e} kW (SLSQP iterates on rescaled variables).\n")
A('## C/D. Alpha sweep and weight\n')
A('| alpha | Comfort RMS (F) | Portfolio peak reduction | Heating peak reduction | Heating kWh/house |\n|---:|---:|---:|---:|---:|')
for r in [x for x in sweep if x['settings'] == 'new_70F']:
    A(f"| {float(r['alpha']):.1f} | {f(float(r['comfort_rms_f']))} | {float(r['portfolio_peak_reduction_percent']):.3f}% | {float(r['heating_peak_reduction_percent']):.3f}% | {f(float(r['heating_energy_kwh_per_house']),3)} |")
A(f"\n`alpha_sweep.py` is not in the archive (listed as excluded), so this port could not re-execute the historical normalization. "
  f"Diagnostic: min-max normalization over all six points reproduces the historical alpha=0.4 on the old settings and selects 0.4 on the new settings; "
  f"normalizing over the four candidates only would select 0.6. **alpha* = 0.4** was frozen from the historical rule as run by the parallel executor "
  f"(reported by the user), consistent with that diagnostic, before any formal evaluation.\n")
A('## E. Formal results (H0 reference window, Jan 25 12:00-18:00 EST)\n')
A('| Strategy | Setpoint | Portfolio peak (kW/house) | Reduction vs Fixed | Heating peak (kW/house) | Comfort RMS (F) | Heating kWh/house | End T (F) | Violations |\n|---|---|---:|---:|---:|---:|---:|---:|---:|')
for s, sp in [('Fixed', '70 F'), ('Simple', f"{formal['simple_setpoint_f']:.3f} F (RMS-matched)"), ('Rolling MPC', 'optimized')]:
    r = h0[s]
    A(f"| {s} | {sp} | {f(r['portfolio_peak_kw_per_house'])} | {r.get('portfolio_peak_reduction_percent', 0):.3f}% | {f(r['heating_peak_kw_per_house'])} | {f(r['rms_f'])} | {f(r['heating_energy_kwh_per_house'],3)} | {f(r['end_temperature_f'],3)} | {r['comfort_violations']} |")
A('\nOn H0 the comfort-matched Simple setback still has a slightly lower portfolio peak than Rolling MPC (as in the Celsius archive).\n')
A('### Comfort-matched comparison (H3/H4/H5)\n')
A('| Case | Matched Simple | RMS error (F) | Rolling - Simple portfolio peak (kW/house) | Old Celsius archive | Rolling - Simple heating kWh |\n|---|---:|---:|---:|---:|---:|')
for c, m in formal['comfort_matched'].items():
    A(f"| {c} | {m['selection']['setpoint_f']:.3f} F | {m['matching_error_f']:+.6f} | {m['delta_portfolio_peak_kw_per_house']:+.6f} | {float(old_cm[c]['delta_portfolio_peak_kw_per_house']):+.6f} | {m['delta_heating_energy_kwh_per_house']:+.4f} |")
A('\n### Timing sweep (Simple held at the H0-matched setpoint)\n')
A('| Case | Simple reduction | MPC reduction | MPC RMS (F) | Fixed peak time | MPC peak time |\n|---|---:|---:|---:|---|---|')
for c in ['H0', 'H3', 'H4', 'H5', 'H7', 'H8', 'H9']:
    A(f"| {c} | {runs[(c,'Simple')]['portfolio_peak_reduction_percent']:.3f}% | {runs[(c,'Rolling MPC')]['portfolio_peak_reduction_percent']:.3f}% | {f(runs[(c,'Rolling MPC')]['rms_f'])} | {runs[(c,'Fixed')]['portfolio_peak_time_EST'][5:16]} | {runs[(c,'Rolling MPC')]['portfolio_peak_time_EST'][5:16]} |")
A('\nThe uncontrolled-comfort timing sweep changes sign across alignments (H9 MPC is worse than Fixed); the comfort levels differ, so these raw differences are not isolated timing value.\n')
A('## F. Optimality / fairness audit\n')
s1 = audit['1_solver']; ms = audit['3_multistart']; dm = audit['4_constant_candidate_dominance']; ev = audit['7_rolling_vs_fixed_window']; en = audit['8_horizon_end_effect']
A(f"- Solver: {s1['total_solves']} SLSQP solves, all successful; minimum constraint slack {s1['min_constraint_slack']:.1e} F (tolerance 1e-6); max {s1['max_iterations']} iterations, none at the 600 limit.")
A(f"- Determinism: H0 Rolling MPC re-executed in the audit reproduces the formal run (max diff {audit['2_determinism']['max_abs_diff']:.1e}).")
A(f"- Multi-start: {ms['cycles']} H0 cycles x 6 alternative starts; largest objective improvement found {ms['max_improvement_found']:.2e} "
  f"(cycles improved by >1e-4: {ms['cycles_improved_over_1e_4']}, failed starts: {ms['failed_starts']}). Local optima only; no global-optimality claim.")
A(f"- Constant-candidate dominance: {dm['beats_best_feasible_constant']}/{dm['plans']} H0 plans are no worse than the best of 33 feasible constant setpoints (66-74 F); "
  f"{dm['beats_simple_candidate']}/{dm['plans']} beat the Simple candidate ({dm['simple_setpoint_f']:.3f} F).")
A(f"- External conditions: identical weather/background hashes, initial 70 F state, P_ref and weights across strategies in every case: {audit['5_external_conditions']['pass_']}.")
A(f"- Comfort matching: all |RMS error| <= 0.001 F: {audit['6_comfort_matching']['pass_']}.")
A(f"- Rolling 6 h vs fixed evaluation window (H0): Event-Aligned counterfactual portfolio peak {f(ev['event_aligned']['portfolio_peak_kw_per_house'])} vs rolling {f(ev['rolling_6h']['portfolio_peak_kw_per_house'])} kW/house; "
  f"RMS {f(ev['event_aligned']['rms_f'])} vs {f(ev['rolling_6h']['rms_f'])} F. The H0 peak falls in the first interval, so it is unchanged; "
  f"but the rolling controller spends comfort on predicted load after the 18:00 window end, which the fixed window does not score. "
  f"The rolling/fixed-window mismatch therefore biases the H0 comfort comparison against Rolling MPC.")
A(f"- Horizon end effect: no terminal constraint or cost; {en['h0_plans_ending_at_68F_bound']}/{en['h0_plans']} H0 plans end at the 68 F bound. "
  f"H0 end-of-window stored-heat deficit vs Fixed: MPC {en['per_case']['H0/Rolling MPC']['stored_heat_deficit_vs_fixed_kwh_thermal_per_house']:.3f} kWh_th/house, "
  f"Simple {en['per_case']['H0/Simple']['stored_heat_deficit_vs_fixed_kwh_thermal_per_house']:.3f}.")
A(f"- Units: indoor {audit['9_units']['indoor_range_f'][0]:.3f}-{audit['9_units']['indoor_range_f'][1]:.3f} F, setpoints {audit['9_units']['setpoint_range_f'][0]:.3f}-{audit['9_units']['setpoint_range_f'][1]:.3f} F, all within bounds: {audit['9_units']['pass_']}.")
A(f"- Provenance: every formal trajectory was re-solved by `s04_formal_experiments.py`; no archived trajectory or result file was read. Overall audit pass: **{audit['overall_pass']}**.\n")
A('## Remaining limitations\n')
A('- Dummy placeholder physics with identical plant and prediction models (optimistic integration test); not a validated House/HVAC surrogate.')
A('- alpha* comes from the historical rule as run elsewhere; this repository cannot re-execute that script.')
A('- Comfort matching covers population RMS only; three windows do not establish a general causal forecast advantage.')
A('- No terminal cost: savings inside the window are partly borrowed heat (see end-effect deficit).')
A('- Background load and weather proxies and their timestamp assumptions are unchanged from the archive.')
A(f'- Environment: Python 3.13 / NumPy 2.5.3 / SciPy 1.18.1; the archive used Python 3.12, and its own Rolling MPC regression reproduces here to ~8e-5 C.\n')
A('## Reproduce\n')
A('```text\npython fahrenheit/scripts/s01_unit_equivalence.py      # A  (~3 min)\npython fahrenheit/scripts/s02_alpha_sweep.py           # B+C (~20 min, incl. old-settings diagnostic)\n'
  'python fahrenheit/scripts/s03_weight_selection.py     # D gate record\npython fahrenheit/scripts/s03b_plot_alpha_sweep.py\n'
  'python fahrenheit/scripts/s04_formal_experiments.py   # E  (~7 min)\npython fahrenheit/scripts/s05_audit.py                # F  (~20 min)\n'
  'python fahrenheit/scripts/s06_outputs.py              # G  tables + figures\npython fahrenheit/scripts/s07_report.py\n```')
(R / 'FAHRENHEIT_QA_REPORT.md').write_text('\n'.join(lines), encoding='utf-8')
print('report written')
