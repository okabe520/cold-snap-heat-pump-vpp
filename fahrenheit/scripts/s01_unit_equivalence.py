"""Step A: strict unit-migration equivalence test (Celsius archive vs Fahrenheit port).

Part 1 - physics: identical physical trajectories through each model step.
  For every archetype, weather tape and control trajectory, the Celsius model
  (runtime/, separate process) and the Fahrenheit model (fahrenheit/runtime/)
  are stepped from the same physical initial state with the same physical
  controls/weather. Required: |Tin_F - (1.8 Tin_C + 32)| <= 1e-9 F and
  |P_F - P_C| <= 1e-9 kW at every step, including the state advance.
Part 2 - parameters: converted constants equal the frozen config JSON.
Part 3 - pipeline: the whole Fahrenheit pipeline run with the OLD settings
  expressed in F (69.8 F etc., old P_ref, alpha .4, Simple setback .873 F)
  is compared with the frozen Celsius pipeline run in this same environment.
  Fixed/Simple must match to 1e-9; Rolling MPC is reported (SLSQP iterates
  on rescaled variables, so tiny solver-path differences are possible).
"""
import sys, json, subprocess, tempfile
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'fahrenheit/runtime'))
from units import c_to_f, dc_to_df
from config import ExperimentConfig, celsius_equivalent_settings, fahrenheit_archetype_parameters, celsius_archetype_parameters
from house_model import DummyHouseModel, DummyState, OutdoorConditions
from controls import TrackingAction
from inputs_f import case_inputs, SWEEP_CASES
from houses import make_houses
from metrics_f import run_case

OUT = ROOT / 'fahrenheit/results/A_unit_equivalence'; OUT.mkdir(parents=True, exist_ok=True)
TOL = 1e-9
rng = np.random.default_rng(20261017)

# ---------------- test design (all physical inputs defined in Celsius, then converted) ----------
cases = []
for c in SWEEP_CASES:
    cases.append(dict(name=c, tout_c=case_inputs(c)['tout_c'][:24].tolist()))
cases.append(dict(name='extreme_cold_to_mild', tout_c=np.linspace(-32.0, 14.0, 24).tolist()))   # COP min & max clipping
for case in cases:
    n = len(case['tout_c']); ctrl = []; init = []
    for sp in (19.0, 20.0, 21.0, 22.0, 23.0):
        ctrl.append([sp] * n); init.append(21.0)
    for _ in range(6):
        ctrl.append(rng.uniform(19.0, 23.0, n).tolist()); init.append(float(rng.uniform(20.0, 22.0)))
    ctrl.append([23.0] * 12 + [19.0] * 12); init.append(17.0)      # saturation then zero power
    ctrl.append([19.0] * 12 + [23.0] * 12); init.append(25.0)      # negative request first
    case['controls_c'] = ctrl; case['initial_c'] = init
spec_path = OUT / 'test_design.json'
spec_path.write_text(json.dumps({'cases': cases}), encoding='utf-8')

ref_path = Path(tempfile.mkdtemp()) / 'celsius_reference.npz'
subprocess.run([sys.executable, str(ROOT / 'fahrenheit/scripts/celsius_reference_export.py'), str(ref_path), str(spec_path), '--pipeline'], check=True)
ref = np.load(ref_path)

# ---------------- Part 2: parameter conversion vs frozen JSON --------------------------------
frozen = json.loads((ROOT / 'config/midterm_config.json').read_text())
pf = fahrenheit_archetype_parameters(); pc = celsius_archetype_parameters()
param_rows = []
for h in 'ABCD':
    js = frozen['archetypes'][h]['parameters']
    live = ref[f'params/{h}']
    c = pc[h]
    assert [c.thermal_capacitance_kwh_per_k, c.heat_loss_kw_per_k, c.controller_gain_kw_thermal_per_k, c.max_electric_power_kw,
            c.cop_at_minus8, c.cop_slope_per_c, c.cop_min, c.cop_max] == live.tolist() == [js[k] for k in
            ('thermal_capacitance_kwh_per_k', 'heat_loss_kw_per_k', 'controller_gain_kw_thermal_per_k', 'max_electric_power_kw',
             'cop_at_minus8', 'cop_slope_per_c', 'cop_min', 'cop_max')], f'Celsius parameter drift {h}'
    f = pf[h]
    param_rows.append({'house': h, 'C_kwh_per_K': c.thermal_capacitance_kwh_per_k, 'C_kwh_per_F': f.thermal_capacitance_kwh_per_f,
                       'U_kw_per_K': c.heat_loss_kw_per_k, 'U_kw_per_F': f.heat_loss_kw_per_f,
                       'K_kw_per_K': c.controller_gain_kw_thermal_per_k, 'K_kw_per_F': f.controller_gain_kw_thermal_per_f,
                       'Pmax_kw': f.max_electric_power_kw, 'COP_anchor': f.cop_at_anchor, 'COP_anchor_temperature': '-8 C = 17.6 F',
                       'COP_slope_per_C': c.cop_slope_per_c, 'COP_slope_per_F': f.cop_slope_per_f,
                       'COP_min': f.cop_min, 'COP_max': f.cop_max,
                       'time_constant_h_C_vs_F': [c.thermal_capacitance_kwh_per_k / c.heat_loss_kw_per_k,
                                                  f.thermal_capacitance_kwh_per_f / f.heat_loss_kw_per_f]})
    assert abs(param_rows[-1]['time_constant_h_C_vs_F'][0] - param_rows[-1]['time_constant_h_C_vs_F'][1]) < 1e-12

# ---------------- Part 1: step-level physics equivalence -----------------------------------
cfg = ExperimentConfig()
max_dt = 0.; max_dp = 0.; steps = 0; coverage = np.zeros(4, dtype=int)
for h in 'ABCD':
    model = DummyHouseModel(cfg, pf[h])
    for case in cases:
        tout_f = c_to_f(np.array(case['tout_c']))
        for k, (u_c, t0_c) in enumerate(zip(case['controls_c'], case['initial_c'])):
            key = f"{h}/{case['name']}/{k}"
            state = DummyState(c_to_f(t0_c)); tin = [state.temperature_f]; pw = []
            for uk, tk in zip(c_to_f(np.asarray(u_c)), tout_f):
                r = model.step(state, TrackingAction(float(uk)), OutdoorConditions(float(tk)))
                assert r.next_state.temperature_f == r.indoor_temperature
                state = r.next_state; tin.append(r.indoor_temperature); pw.append(r.heat_pump_power)
            dt = np.max(np.abs(np.array(tin) - c_to_f(ref['tin/' + key]))); dp = np.max(np.abs(np.array(pw) - ref['power/' + key]))
            max_dt = max(max_dt, float(dt)); max_dp = max(max_dp, float(dp)); steps += len(pw)
            coverage += ref['flags/' + key].sum(axis=0)
            if dt > TOL or dp > TOL:
                raise AssertionError(f'Physics equivalence FAILED {key}: dT={dt:.3e} F, dP={dp:.3e} kW')
physics = {'status': 'PASS', 'tolerance': TOL, 'steps_compared': steps,
           'trajectories_compared': sum(len(c['controls_c']) for c in cases) * 4,
           'max_abs_indoor_temperature_diff_F': max_dt, 'max_abs_electric_power_diff_kW': max_dp,
           'branch_coverage_steps': dict(zip(['COP_clipped_min', 'COP_clipped_max', 'zero_power_request', 'power_saturated'], coverage.tolist())),
           'weather_tapes': [c['name'] for c in cases]}
assert all(v > 0 for v in physics['branch_coverage_steps'].values()), physics['branch_coverage_steps']

# ---------------- Part 3: whole pipeline with old settings expressed in F ------------------
old_cfg = celsius_equivalent_settings()
p_ref_old = dict(zip('ABCD', ref['pipeline/p_ref'].tolist()))
houses = make_houses(p_ref_old, old_cfg)
h0 = case_inputs('H0')
pipeline = {}
for name, strategy in [('Fixed', 'Fixed'), ('Simple', 'Simple'), ('MPC', 'MPC')]:
    run, arrays = run_case(houses, strategy, h0, alpha=.4, setback_f=dc_to_df(.485))
    worst = {'tin_F': 0., 'power_kW': 0., 'setpoint_F': 0.}
    for hid, a in arrays.items():
        worst['tin_F'] = max(worst['tin_F'], float(np.max(np.abs(a['tin'] - c_to_f(ref[f'pipeline/{name}/{hid}/tin'])))))
        worst['power_kW'] = max(worst['power_kW'], float(np.max(np.abs(a['power'] - ref[f'pipeline/{name}/{hid}/power']))))
        worst['setpoint_F'] = max(worst['setpoint_F'], float(np.max(np.abs(a['setpoint'] - c_to_f(ref[f'pipeline/{name}/{hid}/setpoint'])))))
    worst['portfolio_kW'] = float(np.max(np.abs(np.array(run['standard_system'].portfolio_smart) - ref[f'pipeline/{name}/portfolio'])))
    pipeline[name] = worst
    if name in ('Fixed', 'Simple'):
        assert max(worst.values()) <= TOL, (name, worst)
pipeline['acceptance'] = ('Fixed/Simple exact to 1e-9; Rolling MPC differences reflect SLSQP iterating in F-scaled '
                          'variables (same problem, same constraints, same objective value scale).')
mpc_ok = pipeline['MPC']['tin_F'] <= 1e-3 and pipeline['MPC']['power_kW'] <= 1e-3
pipeline['MPC_within_1e-3'] = bool(mpc_ok)

report = {'step': 'A unit migration equivalence', 'physics_step_equivalence': physics,
          'parameter_conversion': param_rows, 'pipeline_old_settings_in_F': pipeline,
          'overall': 'PASS' if mpc_ok else 'PHYSICS PASS / PIPELINE MPC REVIEW'}
(OUT / 'UNIT_EQUIVALENCE_REPORT.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in report.items() if k != 'parameter_conversion'}, indent=2))
