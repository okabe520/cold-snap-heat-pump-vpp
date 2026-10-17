"""Step G: CSV tables and research figures (deg F) from the saved formal results.

No model calls: everything here is derived from E_formal/formal_results.json.
"""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'fahrenheit/results/E_formal'; G = ROOT / 'fahrenheit/results/G_outputs'; G.mkdir(parents=True, exist_ok=True)
formal = json.loads((E / 'formal_results.json').read_text())
runs = {(r['case'], r['strategy']): r for r in formal['runs']}
matched = formal['comfort_matched']
COL = {'Fixed': '#65717C', 'Simple': '#B27B12', 'Simple (comfort-matched)': '#B27B12', 'Rolling MPC': '#2467A8'}
STY = {'Fixed': ':', 'Simple': '--', 'Simple (comfort-matched)': '--', 'Rolling MPC': '-'}
CASES = ['H0', 'H3', 'H4', 'H5', 'H7', 'H8', 'H9']

# ---------- metrics table ----------
fields = ['case', 'strategy', 'setpoint_rule', 'household_heating_peak_kw_A', 'household_heating_peak_kw_B', 'household_heating_peak_kw_C',
          'household_heating_peak_kw_D', 'population_weighted_heating_peak_kw_per_house', 'heating_peak_time_EST',
          'portfolio_peak_kw_per_house', 'portfolio_peak_time_EST', 'portfolio_peak_reduction_vs_fixed_percent',
          'comfort_rms_deviation_F', 'max_deviation_F', 'heating_electricity_kwh_per_house', 'end_temperature_F',
          'comfort_violations', 'j_eval']
rows = []
def row(case, strat, r, rule):
    return dict(case=case, strategy=strat, setpoint_rule=rule,
                **{f'household_heating_peak_kw_{h}': r['per_house'][h]['household_heating_peak_kw'] for h in 'ABCD'},
                population_weighted_heating_peak_kw_per_house=r['heating_peak_kw_per_house'], heating_peak_time_EST=r['heating_peak_time_EST'],
                portfolio_peak_kw_per_house=r['portfolio_peak_kw_per_house'], portfolio_peak_time_EST=r['portfolio_peak_time_EST'],
                portfolio_peak_reduction_vs_fixed_percent=r.get('portfolio_peak_reduction_percent', 0.0),
                comfort_rms_deviation_F=r['rms_f'], max_deviation_F=r['max_deviation_f'],
                heating_electricity_kwh_per_house=r['heating_energy_kwh_per_house'], end_temperature_F=r['end_temperature_f'],
                comfort_violations=r['comfort_violations'], j_eval=r['j_eval'])
for c in CASES:
    rows.append(row(c, 'Fixed', runs[(c, 'Fixed')], 'constant 70 F'))
    rows.append(row(c, 'Simple', runs[(c, 'Simple')], f"constant {formal['simple_setpoint_f']:.3f} F (H0 comfort-matched)"))
    rows.append(row(c, 'Rolling MPC', runs[(c, 'Rolling MPC')], 'alpha=0.4, 6 h horizon, 15 min'))
    if c in matched:
        rows.append(row(c, 'Simple (comfort-matched)', matched[c]['simple'], f"constant {matched[c]['selection']['setpoint_f']:.3f} F (matched to MPC RMS in {c})"))
with (G / 'FORMAL_METRICS.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

# ---------- comfort-matched table ----------
with (G / 'COMFORT_MATCHED.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['case', 'matched_simple_setpoint_F', 'rolling_rms_F', 'simple_rms_F', 'matching_error_F',
                'rolling_minus_simple_portfolio_peak_kw_per_house', 'rolling_minus_simple_heating_peak_kw_per_house',
                'rolling_minus_simple_heating_energy_kwh_per_house', 'rolling_minus_simple_J', 'search_candidates'])
    for c, m in matched.items():
        w.writerow([c, m['selection']['setpoint_f'], m['target_rolling_rms_f'], m['simple']['rms_f'], m['matching_error_f'],
                    m['delta_portfolio_peak_kw_per_house'], m['delta_heating_peak_kw_per_house'],
                    m['delta_heating_energy_kwh_per_house'], m['delta_j'], len(m['search'])])

# ---------- executed trajectories ----------
with (G / 'EXECUTED_TRAJECTORIES.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['case', 'strategy', 'house_id', 'step', 'interval_start_EST', 'outdoor_F', 'setpoint_F', 'indoor_start_F', 'indoor_end_F',
                'heating_electric_power_kw', 'background_kw_per_house', 'population_weight'])
    for r in list(formal['runs']) + [m['simple'] for m in matched.values()]:
        if 'trajectories' not in r: continue
        for h, t in r['trajectories'].items():
            for k in range(24):
                w.writerow([r['case'], r['strategy'], h, k, r['timestamps_EST'][k], r['outdoor_f'][k], t['setpoint'][k], t['tin'][k], t['tin'][k + 1],
                            t['power'][k], r['background_kw_per_house'][k], .25])

# ---------- figures ----------
def hours(): return np.arange(24) * .25
def plot_case(case, simple_run, simple_label, tag):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), dpi=150)
    for name, r in [('Fixed', runs[(case, 'Fixed')]), (simple_label, simple_run), ('Rolling MPC', runs[(case, 'Rolling MPC')])]:
        axes[0].step(hours(), r['trajectories']['A']['setpoint'], where='post', color=COL[name], ls=STY[name], lw=2, label=name)
        axes[1].plot(hours() + .125, r['heating_kw_per_house'], color=COL[name], ls=STY[name], lw=2, label=name)
    axes[0].set_ylabel('Executed setpoint (deg F)'); axes[0].set_title(f'House A setpoint, {case}')
    axes[1].set_ylabel('Heating power (kW/house)'); axes[1].set_title(f'Population-weighted heating power, {case}')
    for ax in axes: ax.set_xlabel(f"Hours from {runs[(case, 'Fixed')]['timestamps_EST'][0][:16]} EST"); ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(G / f'{tag}.png'); fig.savefig(G / f'{tag}.svg'); plt.close(fig)
plot_case('H5', matched['H5']['simple'], 'Simple (comfort-matched)', 'FIG1_H5_SETPOINT_AND_POWER')
plot_case('H0', runs[('H0', 'Simple')], 'Simple', 'FIG2_H0_SETPOINT_AND_POWER')

fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
cs = list(matched); d = [matched[c]['delta_portfolio_peak_kw_per_house'] for c in cs]
ax.bar(cs, d, color='#2467A8', width=.5); ax.axhline(0, color='k', lw=.8)
for c, v in zip(cs, d): ax.text(c, v - .004, f'{v:+.3f}', ha='center', va='top', fontsize=9)
ax.set_ylabel('Rolling MPC - matched Simple\nportfolio peak (kW/house)'); ax.set_title('Comfort-matched comparison (RMS matched within 0.001 F)')
ax.grid(axis='y', alpha=.3); fig.tight_layout(); fig.savefig(G / 'FIG3_COMFORT_MATCHED.png'); fig.savefig(G / 'FIG3_COMFORT_MATCHED.svg'); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150); x = np.arange(len(CASES))
for i, s in enumerate(['Simple', 'Rolling MPC']):
    ax.bar(x + (i - .5) * .36, [runs[(c, s)]['portfolio_peak_reduction_percent'] for c in CASES], .36, color=COL[s], label=s)
ax.set_xticks(x, CASES); ax.axhline(0, color='k', lw=.8); ax.set_ylabel('Portfolio peak reduction vs Fixed 70 F (%)')
ax.set_title(f"Timing sweep (Simple fixed at {formal['simple_setpoint_f']:.3f} F, not re-matched per window)")
ax.legend(frameon=False); ax.grid(axis='y', alpha=.3); fig.tight_layout()
fig.savefig(G / 'FIG4_TIMING_SWEEP.png'); fig.savefig(G / 'FIG4_TIMING_SWEEP.svg'); plt.close(fig)

# ---------- PPT slide-5 data (H5, House A setpoint + population power) ----------
with (G / 'PPT_SLIDE5_H5_DATA.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['hours_from_start', 'interval_start_EST', 'houseA_setpoint_F_Fixed', 'houseA_setpoint_F_SimpleMatched', 'houseA_setpoint_F_RollingMPC',
                'population_heating_kw_Fixed', 'population_heating_kw_SimpleMatched', 'population_heating_kw_RollingMPC'])
    F, S, M = runs[('H5', 'Fixed')], matched['H5']['simple'], runs[('H5', 'Rolling MPC')]
    for k in range(24):
        w.writerow([k * .25, F['timestamps_EST'][k], F['trajectories']['A']['setpoint'][k], S['trajectories']['A']['setpoint'][k],
                    M['trajectories']['A']['setpoint'][k], F['heating_kw_per_house'][k], S['heating_kw_per_house'][k], M['heating_kw_per_house'][k]])
print('outputs written to', G)
