"""Steps B + C: enable the 70 F settings, recompute P_ref, run the six-point alpha sweep.

B. New frozen comfort assumptions (integer F): preferred 70, hard 68-72,
   setpoint 66-74, comfort scale 2, initial 70. P_ref = each house's own peak
   under Fixed 70 F on the H0 selection window (same definition as the archive).
C. alpha in {0, .2, .4, .6, .8, 1.0}, identical model/weather/initial state/
   constraints/P_ref/optimizer for every candidate, H0 window.

Step D (selection) is NOT performed here: see s03_weight_selection.py.
"""
import sys, json, csv, time, platform
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'fahrenheit/runtime'))
import scipy
from config import ExperimentConfig, celsius_equivalent_settings
from units import c_to_f
from inputs_f import case_inputs
from houses import make_houses
from metrics_f import run_case, summarize

OUT = ROOT / 'fahrenheit/results/C_alpha_sweep'; OUT.mkdir(parents=True, exist_ok=True)
CFG_PATH = ROOT / 'fahrenheit/config/fahrenheit_config.json'
ALPHAS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
h0 = case_inputs('H0')


def sweep(cfg, p_ref, label):
    houses = make_houses(p_ref, cfg)
    _, fixed = run_case(houses, 'Fixed', h0, alpha=.4)
    rows, traj = [], {}
    for a in ALPHAS:
        t0 = time.time()
        run, arrays = run_case(houses, 'MPC', h0, alpha=a)
        m = summarize(arrays, h0['background'], cfg, alpha=a, fixed_arrays=fixed)
        plans = [p for ex in run['local'] for p in ex.plans]
        rows.append(dict(settings=label, alpha=a, comfort_weight=1 - a,
                         comfort_rms_f=m['rms_f'],
                         portfolio_peak_kw_per_house=m['portfolio_peak_kw_per_house'],
                         portfolio_peak_reduction_percent=m['portfolio_peak_reduction_percent'],
                         heating_peak_kw_per_house=m['heating_peak_kw_per_house'],
                         heating_peak_reduction_percent=m['heating_peak_reduction_percent'],
                         heating_energy_kwh_per_house=m['heating_energy_kwh_per_house'],
                         heating_energy_change_percent=m['heating_energy_change_percent'],
                         max_deviation_f=m['max_deviation_f'], min_temperature_f=m['min_temperature_f'],
                         max_temperature_f=m['max_temperature_f'], end_temperature_f=m['end_temperature_f'],
                         comfort_violations=m['comfort_violations'],
                         solves=len(plans), solves_success=sum(p.success for p in plans),
                         min_constraint_slack=min(p.min_constraint_slack for p in plans),
                         max_slsqp_iterations=max(p.iterations for p in plans),
                         runtime_s=round(time.time() - t0, 1)))
        traj[a] = {h: {k: v.tolist() for k, v in arr.items() if k in ('tin', 'power', 'setpoint')} for h, arr in arrays.items()}
        print(f"[{label}] alpha={a:.1f}: RMS={m['rms_f']:.5f} F  portfolio red={m['portfolio_peak_reduction_percent']:.4f}%  "
              f"heating red={m['heating_peak_reduction_percent']:.4f}%  ({rows[-1]['runtime_s']} s)", flush=True)
    fixed_m = summarize(fixed, h0['background'], cfg)
    return rows, traj, fixed_m, fixed


# ---------------- B: new settings + P_ref ----------------
cfg = ExperimentConfig()
assert (cfg.preferred_f, cfg.comfort_min_f, cfg.comfort_max_f, cfg.control_min_f, cfg.control_max_f,
        cfg.comfort_scale_f, cfg.initial_temperature_f, cfg.dt_hours, cfg.steps) == (70., 68., 72., 66., 74., 2., 70., .25, 24)
placeholder = make_houses({h: 1.0 for h in 'ABCD'}, cfg)          # Fixed does not read P_ref
_, fixed70 = run_case(placeholder, 'Fixed', h0, alpha=.4)
p_ref = {h: float(a['power'].max()) for h, a in fixed70.items()}
config_record = {
    'version': 'fahrenheit-native-1', 'model_role': 'Dummy / placeholder; not EnergyPlus or a trained surrogate',
    'units': {'temperature': 'degF', 'power': 'kW', 'energy': 'kWh'},
    'preferred_temperature_f': 70.0, 'hard_comfort_bounds_f': [68.0, 72.0], 'setpoint_bounds_f': [66.0, 74.0],
    'comfort_normalization_f': 2.0, 'initial_temperature_f': 70.0, 'prediction_steps': 24, 'evaluation_steps': 24,
    'dt_hours': 0.25, 'hvac_available': True, 'cooling_setpoint_f': cfg.cooling_setpoint_f,
    'p_ref_kw': p_ref, 'p_ref_definition': 'Each house own heating peak under Fixed 70 F, H0 window (Jan 25 2026 12:00-18:00 EST)',
    'alpha': None, 'alpha_status': 'NOT FROZEN - see C_alpha_sweep/WEIGHT_SELECTION_STATUS.json',
    'solver': {'method': 'SLSQP', 'ftol': cfg.solver_ftol, 'maxiter': cfg.solver_maxiter, 'initial_guess_f': cfg.baseline_reference_f},
}
CFG_PATH.write_text(json.dumps(config_record, indent=2), encoding='utf-8')
print('P_ref (Fixed 70 F, H0):', p_ref, flush=True)

# ---------------- C: six-point sweep, new settings ----------------
rows_new, traj_new, fixed_m, _ = sweep(cfg, p_ref, 'new_70F')

# ---------------- diagnostic: same sweep with the OLD settings expressed in F ----------------
# Used only to test whether candidate normalization rules reproduce the historical alpha=0.4.
old_cfg = celsius_equivalent_settings()
old_p_ref = json.loads((ROOT / 'config/midterm_config.json').read_text())['p_ref_kw']
rows_old, traj_old, _, _ = sweep(old_cfg, old_p_ref, 'old_settings_in_F')

fields = list(rows_new[0])
with (OUT / 'ALPHA_SWEEP.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows_new + rows_old)
(OUT / 'alpha_sweep_trajectories.json').write_text(json.dumps({'new_70F': {str(k): v for k, v in traj_new.items()},
    'fixed_70F': {h: {k: v.tolist() for k, v in a.items() if k in ('tin', 'power', 'setpoint')} for h, a in fixed70.items()},
    'old_settings_in_F': {str(k): v for k, v in traj_old.items()}}), encoding='utf-8')
(OUT / 'alpha_sweep_meta.json').write_text(json.dumps({
    'window': 'H0 selection window, Jan 25 2026 12:00-18:00 EST (forecast tape to 24:00)',
    'fixed_70F_summary': {k: v for k, v in fixed_m.items() if not isinstance(v, (list, dict))},
    'p_ref_kw': p_ref, 'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
    'weather_source_sha256': h0['source_sha256']}, indent=2), encoding='utf-8')
print('saved', OUT)
