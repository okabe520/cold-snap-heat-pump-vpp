"""Population metrics in deg F (same definitions as the Celsius archive).

Comfort RMS = sqrt(sum_i w_i mean_t (T_i,t - T_pref)^2) over the 24 executed end states.
Heating peak = max_t sum_i w_i P_i,t (kW/house). Portfolio = heating + background.
"""
import numpy as np
from dynamic_runner import run_population


def population_arrays(run):
    out = {}
    for ex in run['local']:
        t = ex.trajectory
        out[ex.house.house_id] = dict(tin=np.array(t.indoor_temperature), power=np.array(t.heating_electric_power),
                                      setpoint=np.array(t.controls[:, 0]), weight=ex.house.population_weight,
                                      p_ref=ex.house.p_ref_kw)
    return out


def summarize(arrays, background, cfg, alpha=None, fixed_arrays=None, dt=.25):
    hp = np.zeros(24); tin_w = np.zeros(25); msd = 0.; maxdev = 0.; lo = np.inf; hi = -np.inf
    peak_component = 0.; per_house = {}; violations = 0
    for hid, a in arrays.items():
        w = a['weight']; d = a['tin'][1:] - cfg.preferred_f
        hp += w * a['power']; tin_w += w * a['tin']; msd += w * float(np.mean(d * d))
        maxdev = max(maxdev, float(np.max(np.abs(d)))); lo = min(lo, float(a['tin'].min())); hi = max(hi, float(a['tin'].max()))
        peak_component += w * float(a['power'].max()) / a['p_ref']
        violations += int(np.any(a['tin'] < cfg.comfort_min_f - cfg.feasibility_tolerance) or np.any(a['tin'] > cfg.comfort_max_f + cfg.feasibility_tolerance))
        per_house[hid] = dict(household_heating_peak_kw=float(a['power'].max()),
                              household_peak_interval=int(np.argmax(a['power'])),
                              rms_f=float(np.sqrt(np.mean(d * d))), end_temperature_f=float(a['tin'][-1]),
                              heating_energy_kwh=float(a['power'].sum() * dt))
    bg = np.asarray(background.power); port = hp + bg
    m = dict(heating_peak_kw_per_house=float(hp.max()), heating_peak_interval=int(np.argmax(hp)),
             portfolio_peak_kw_per_house=float(port.max()), portfolio_peak_interval=int(np.argmax(port)),
             heating_energy_kwh_per_house=float(hp.sum() * dt), portfolio_energy_kwh_per_house=float(port.sum() * dt),
             rms_f=float(np.sqrt(msd)), max_deviation_f=maxdev, min_temperature_f=lo, max_temperature_f=hi,
             end_temperature_f=float(tin_w[-1]), comfort_violations=violations,
             mean_comfort_cost=float(msd / cfg.comfort_scale_f ** 2),
             mean_normalized_peak=float(peak_component), per_house=per_house,
             heating_kw_per_house=hp.tolist(), portfolio_kw_per_house=port.tolist())
    if alpha is not None:
        m['j_eval'] = float(alpha * peak_component + (1 - alpha) * msd / cfg.comfort_scale_f ** 2)
    if fixed_arrays is not None:
        f = summarize(fixed_arrays, background, cfg)
        for key in ('heating', 'portfolio'):
            b = f[key + '_peak_kw_per_house']; s = m[key + '_peak_kw_per_house']
            m[key + '_peak_reduction_kw_per_house'] = b - s
            m[key + '_peak_reduction_percent'] = 100 * (b - s) / b
        m['heating_energy_change_percent'] = 100 * (m['heating_energy_kwh_per_house'] / f['heating_energy_kwh_per_house'] - 1)
    return m


def run_case(houses, strategy, inputs, alpha, setback_f=None):
    from dummy_adapter import temperature_weather
    weather = temperature_weather(inputs['tout_f'], .25)
    run = run_population(houses, strategy, weather, lambda: inputs['background'], alpha=alpha, setback_f=setback_f)
    return run, population_arrays(run)
