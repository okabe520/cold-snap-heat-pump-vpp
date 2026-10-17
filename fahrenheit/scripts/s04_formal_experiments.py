"""Step E: formal Fahrenheit-native experiments with the frozen alpha* = 0.4.

alpha* source: selected by the historical selection rule (run by the parallel
executor, reported by the user on 2026-10-17) and consistent with this port's
diagnostic reproduction (min-max over all six sweep points reproduces the
historical 0.4 on the old settings and selects 0.4 on the new settings).
It is frozen BEFORE any formal evaluation below and never revisited.

Experiments (all re-solved here; no archived trajectories are reused):
  1. Timing sweep H0,H3,H4,H5,H7,H8,H9 x {Fixed 70 F, Simple, Rolling MPC}
     - Simple = constant setback matched to Rolling MPC comfort RMS on H0,
       held constant across windows (same design as the archive sweep).
  2. Comfort-matched comparison H3/H4/H5: Simple re-selected per window by
     absolute RMS error only (coarse grid then 0.001 F grid, lower setback on
     ties); Rolling MPC trajectories reused from (1) without retuning.
"""
import sys, json, time, hashlib, subprocess
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'fahrenheit/runtime'))
from config import ExperimentConfig
from inputs_f import case_inputs, SWEEP_CASES
from houses import make_houses
from metrics_f import run_case, summarize
from dynamic_contract import ContractError

ALPHA = 0.4
OUT = ROOT / 'fahrenheit/results/E_formal'; OUT.mkdir(parents=True, exist_ok=True)
cfg_path = ROOT / 'fahrenheit/config/fahrenheit_config.json'
settings = json.loads(cfg_path.read_text())
settings.update(alpha=ALPHA, comfort_weight=1 - ALPHA,
                alpha_status='FROZEN before formal experiments',
                alpha_source=('Historical selection rule (alpha_sweep.py: candidates .2-.8, normalized Comfort RMS and '
                              'portfolio peak reduction, equal-weight distance to ideal point) as run by the parallel executor '
                              'and reported by the user; matches this port\'s diagnostic (min-max over all six sweep points).'))
cfg_path.write_text(json.dumps(settings, indent=2), encoding='utf-8')
cfg = ExperimentConfig()
houses = make_houses(settings['p_ref_kw'], cfg)
MAX_SETBACK = cfg.preferred_f - cfg.comfort_min_f


def arrays_hash(inputs):
    h = hashlib.sha256(np.asarray(inputs['tout_f']).tobytes() + np.asarray(inputs['background'].power).tobytes())
    return h.hexdigest()


def simple_eval(inputs, setback):
    try:
        _, arrays = run_case(houses, 'Simple', inputs, ALPHA, setback_f=float(setback))
    except ContractError as e:
        if 'hard comfort' in str(e):
            return None
        raise
    msd = sum(a['weight'] * np.mean((a['tin'][1:] - cfg.preferred_f) ** 2) for a in arrays.values())
    return float(np.sqrt(msd)), arrays


def match_simple(inputs, target_rms):
    """Selection uses comfort RMS only (no peak, objective or energy)."""
    log = {}
    def ev(d, phase):
        d = round(float(d), 9)
        if d in log: return
        r = simple_eval(inputs, d)
        log[d] = dict(setback_f=d, setpoint_f=cfg.preferred_f - d, phase=phase, feasible=r is not None,
                      rms_f=None if r is None else r[0], error_f=None if r is None else r[0] - target_rms)
    for d in np.linspace(0, MAX_SETBACK, 11): ev(d, 'coarse')
    good = sorted([v for v in log.values() if v['feasible']], key=lambda v: v['setback_f'])
    assert abs(good[0]['rms_f']) < 1e-12
    assert all(a['rms_f'] <= b['rms_f'] + 1e-12 for a, b in zip(good, good[1:])), 'RMS not monotone in setback'
    below = max((v for v in good if v['rms_f'] <= target_rms), key=lambda v: v['rms_f'])
    above = min((v for v in good if v['rms_f'] >= target_rms), key=lambda v: v['rms_f'])
    for d in np.arange(below['setback_f'], above['setback_f'] + 1e-12, .001): ev(d, 'fine')
    chosen = min((v for v in log.values() if v['feasible']), key=lambda v: (abs(v['error_f']), v['setback_f']))
    assert abs(chosen['error_f']) <= .001, chosen
    return chosen, sorted(log.values(), key=lambda v: v['setback_f'])


def record(strategy, case, inputs, arrays, fixed_arrays, extra=None):
    m = summarize(arrays, inputs['background'], cfg, alpha=ALPHA, fixed_arrays=fixed_arrays)
    ts = inputs['timestamps']
    m.update(case=case, strategy=strategy, weather_background_sha256=arrays_hash(inputs),
             portfolio_peak_time_EST=ts[m['portfolio_peak_interval']], heating_peak_time_EST=ts[m['heating_peak_interval']],
             window_start_EST=ts[0], cold_minimum_EST=inputs.get('cold_minimum_EST'),
             trajectories={h: {k: a[k].tolist() for k in ('tin', 'power', 'setpoint')} for h, a in arrays.items()},
             outdoor_f=inputs['tout_f'][:24].tolist(), background_kw_per_house=np.asarray(inputs['background'].power).tolist(),
             timestamps_EST=ts[:24])
    if extra: m.update(extra)
    return m


t_start = time.time()
results = {}; solver = {}
# ---- H0 first: Fixed, MPC, then comfort-matched Simple ----
inputs = {c: case_inputs(c) for c in SWEEP_CASES}
for case in SWEEP_CASES:
    _, fixed = run_case(houses, 'Fixed', inputs[case], ALPHA)
    run, mpc = run_case(houses, 'MPC', inputs[case], ALPHA)
    plans = [p for ex in run['local'] for p in ex.plans]
    solver[case] = dict(solves=len(plans), success=sum(p.success for p in plans),
                        min_constraint_slack=min(p.min_constraint_slack for p in plans),
                        max_iterations=max(p.iterations for p in plans),
                        hit_maxiter=sum(p.iterations >= cfg.solver_maxiter for p in plans),
                        messages=sorted({p.solver_message for p in plans}),
                        plan_objectives=[p.objective for p in plans])
    results[(case, 'Fixed')] = record('Fixed', case, inputs[case], fixed, fixed)
    results[(case, 'Rolling MPC')] = record('Rolling MPC', case, inputs[case], mpc, fixed)
    results[(case, '_fixed_arrays')] = fixed
    print(f"{case}: MPC RMS={results[(case, 'Rolling MPC')]['rms_f']:.5f} F  ({time.time() - t_start:.0f} s)", flush=True)

h0_target = results[('H0', 'Rolling MPC')]['rms_f']
h0_choice, h0_search = match_simple(inputs['H0'], h0_target)
SIMPLE_SETBACK = h0_choice['setback_f']
print(f"Simple (H0 comfort-matched): setback {SIMPLE_SETBACK:.3f} F -> setpoint {cfg.preferred_f - SIMPLE_SETBACK:.3f} F", flush=True)
for case in SWEEP_CASES:
    r = simple_eval(inputs[case], SIMPLE_SETBACK)
    fixed = results[(case, '_fixed_arrays')]
    results[(case, 'Simple')] = (record('Simple', case, inputs[case], r[1], fixed, {'setback_f': SIMPLE_SETBACK})
                                 if r is not None else {'case': case, 'strategy': 'Simple', 'hard_comfort_feasible': False})

# ---- comfort-matched H3/H4/H5 ----
matched = {}
for case in ('H3', 'H4', 'H5'):
    target = results[(case, 'Rolling MPC')]['rms_f']
    choice, search = match_simple(inputs[case], target)
    _, arrays = simple_eval(inputs[case], choice['setback_f'])
    fixed = results[(case, '_fixed_arrays')]
    sm = record('Simple (comfort-matched)', case, inputs[case], arrays, fixed, {'setback_f': choice['setback_f']})
    rm = results[(case, 'Rolling MPC')]
    matched[case] = dict(case=case, selection=choice, search=search, simple=sm,
                         target_rolling_rms_f=target, matching_error_f=sm['rms_f'] - target,
                         delta_portfolio_peak_kw_per_house=rm['portfolio_peak_kw_per_house'] - sm['portfolio_peak_kw_per_house'],
                         delta_heating_peak_kw_per_house=rm['heating_peak_kw_per_house'] - sm['heating_peak_kw_per_house'],
                         delta_heating_energy_kwh_per_house=rm['heating_energy_kwh_per_house'] - sm['heating_energy_kwh_per_house'],
                         delta_j=rm['j_eval'] - sm['j_eval'])
    print(f"{case} matched Simple setpoint {choice['setpoint_f']:.3f} F; Rolling-Simple portfolio peak "
          f"{matched[case]['delta_portfolio_peak_kw_per_house']:+.6f} kW/house", flush=True)

commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
payload = {'alpha': ALPHA, 'simple_setback_f': SIMPLE_SETBACK, 'simple_setpoint_f': cfg.preferred_f - SIMPLE_SETBACK,
           'h0_simple_selection': h0_choice, 'h0_simple_search': h0_search,
           'runs': [v for k, v in results.items() if k[1] != '_fixed_arrays'],
           'comfort_matched': matched, 'solver': solver,
           'provenance': {'generated_by': 'fahrenheit/scripts/s04_formal_experiments.py', 'code_commit_at_run': commit,
                          'run_started_unix': t_start, 'runtime_s': round(time.time() - t_start, 1),
                          'reused_archived_trajectories': False}}
(OUT / 'formal_results.json').write_text(json.dumps(payload, indent=1), encoding='utf-8')
print(f'done in {time.time() - t_start:.0f} s', flush=True)
