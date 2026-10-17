"""Runs ONLY the frozen Celsius archive (runtime/) and exports reference arrays.

Executed in its own process so Celsius and Fahrenheit modules never share a
namespace. Nothing in runtime/ is modified.
usage: python celsius_reference_export.py <out.npz> <cases.json> [--pipeline]
"""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime'))
from config import ExperimentConfig, DummyParameters
from population_models import default_archetypes
from house_model import DummyHouseModel, DummyState, OutdoorConditions
from controls import TrackingAction

out, spec = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
pipeline = '--pipeline' in sys.argv
arrays = {}
cfg = ExperimentConfig()
for a in default_archetypes():
    model = DummyHouseModel(a.config, a.parameters)
    p = a.parameters
    arrays[f'params/{a.archetype_id}'] = np.array([p.thermal_capacitance_kwh_per_k, p.heat_loss_kw_per_k,
        p.controller_gain_kw_thermal_per_k, p.max_electric_power_kw, p.cop_at_minus8, p.cop_slope_per_c, p.cop_min, p.cop_max])
    for case in spec['cases']:
        tout = np.array(case['tout_c']); n = len(tout)
        for k, (u, t0) in enumerate(zip(case['controls_c'], case['initial_c'])):
            u = np.asarray(u); assert len(u) == n
            state = DummyState(float(t0)); tin = [t0]; pw = []; flags = []
            for uk, tk in zip(u, tout):
                r = model.step(state, TrackingAction(float(uk)), OutdoorConditions(float(tk)))
                # branch coverage flags (diagnostic only)
                cop_raw = p.cop_at_minus8 + p.cop_slope_per_c * (tk + 8)
                req = p.heat_loss_kw_per_k * (uk - tk) + p.controller_gain_kw_thermal_per_k * (uk - state.temperature_c)
                flags.append([cop_raw < p.cop_min, cop_raw > p.cop_max, req <= 0, r.heat_pump_power >= p.max_electric_power_kw])
                state = r.next_state
                assert state.temperature_c == r.indoor_temperature
                tin.append(r.indoor_temperature); pw.append(r.heat_pump_power)
            key = f"{a.archetype_id}/{case['name']}/{k}"
            arrays['tin/' + key] = np.array(tin); arrays['power/' + key] = np.array(pw); arrays['flags/' + key] = np.array(flags)

if pipeline:
    # Full frozen Celsius pipeline in THIS environment (Fixed / Simple / Rolling MPC on H0).
    from midterm_support import load_current
    from dynamic_runner import run_population
    from background_load import data_grounded_background
    settings, inputs, houses, archetypes, weather = load_current(ROOT)
    for name, strategy in [('Fixed', 'Fixed'), ('Simple', 'Simple'), ('MPC', 'MPC')]:
        run = run_population(houses, strategy, weather, lambda: data_grounded_background(inputs['metadata']),
                             alpha=settings['alpha'], setback_c=settings['simple_setback_c'])
        for ex in run['local']:
            t = ex.trajectory; hid = ex.house.house_id
            arrays[f'pipeline/{name}/{hid}/tin'] = t.indoor_temperature
            arrays[f'pipeline/{name}/{hid}/power'] = t.heating_electric_power
            arrays[f'pipeline/{name}/{hid}/setpoint'] = t.controls[:, 0]
        arrays[f'pipeline/{name}/portfolio'] = np.array(run['standard_system'].portfolio_smart)
    arrays['pipeline/p_ref'] = np.array([settings['p_ref_kw'][h] for h in 'ABCD'])
np.savez(out, **arrays)
print('exported', len(arrays), 'arrays')
