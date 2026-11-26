"""Read published primal/dual snapshots; never run or alter the optimization."""
from pathlib import Path
from functools import lru_cache
from types import SimpleNamespace
import sys,json,re
import numpy as np
import pandas as pd

MODEL=Path(__file__).resolve().parent.parent
STUDY=MODEL/'results/v3_validation_dual_20261120'
CASES={'default':'Default comfort','lower_preferred':'Lower preference','narrow_comfort':'Narrow comfort'}

def read(path):return json.loads(path.read_text(encoding='utf-8'))

def selected_analysis(case):
    from adapter import paths,catalog
    available=[dict(id=c['id'],label=c['label']) for c in catalog() if c.get('dual_analysis_case')]
    model,out=paths(case);info=read(out/'summary.json');study=info.get('dual_analysis_case')
    if info.get('participation_model') and (out/'duals.npz').exists():
        from live_shadows import analysis as live
        return dict(live(model,out,case),available=True,selected_id=case,available_cases=available)
    # Only the exact restored published runs own these dual-variable datasets.
    expected={f'run_published{i:03d}':name for i,name in enumerate(CASES,1)}
    if expected.get(case)!=study or study not in CASES:
        return dict(available=False,selected_id=case,available_cases=available)
    data=analysis(study)
    keys=['beta','gamma','c0','fixed_reward_USD','required_kWh','baseline_HVAC_kWh','objective_USD_equivalent','customer','aggregate_cap','network_in_solver']
    if any(info.get(k)!=data['summary'].get(k) for k in keys):
        return dict(available=False,selected_id=case,available_cases=available)
    return dict(data,available=True,selected_id=case,available_cases=available)

@lru_cache(maxsize=3)
def analysis(case='default'):
    if case not in CASES:raise ValueError('Unknown shadow-price case')
    summary=read(STUDY/'tables'/f'{case}_summary.json')
    duals=read(STUDY/'tables'/f'{case}_duals.json')
    inputs=STUDY/'cases'/case/'data/processed/heterogeneous'
    houses=pd.read_csv(inputs/'houses_180.csv')
    with np.load(inputs/'baseline.npz') as f:b={k:f[k].copy() for k in f.files}
    with np.load(STUDY/'cases'/case/'results/tables'/case/'solution_arrays.npz') as f:a={k:f[k].copy() for k in f.files}
    cfg=read(MODEL/'config/scenarios.json')
    sys.path.insert(0,str(MODEL)) if str(MODEL) not in sys.path else None
    from src.feeder_model import evaluate
    H=np.zeros((33,len(houses)));H[houses.bus_id.to_numpy()-1,np.arange(len(houses))]=1
    branches=pd.read_csv(MODEL/'data/v1_reference/branch_limits.csv')
    net=evaluate(SimpleNamespace(cfg=cfg,H=H,branches=branches),a['p'],b['bgP'],b['bgQ'])
    cap_slack=(b['p']-a['p']).sum(axis=0)
    cap=[dict(time_index=t,slack_kW=float(cap_slack[t]),dual_USD_per_kW=float(duals['aggregate_cap'][t])) for t in range(24)]
    terminal=[]
    for i,h in houses.iterrows():
        low=float(h.get('comfort_min_C',cfg['T_a_min_C']));high=float(h.get('comfort_max_C',cfg['T_a_max_C']))
        terminal.append(dict(house_id=h.house_id,archetype=h.archetype,bus_id=int(h.bus_id),
            preferred_C=float(h.T_normal_C),minimum_C=low,maximum_C=high,
            lower_slack_C=float(a['ta'][i,-1]-b['ta'][i,-1]+cfg['epsilon_a_C']),
            upper_slack_C=float(cfg['epsilon_a_C']-a['ta'][i,-1]+b['ta'][i,-1]),
            lower_dual_USD_per_C=float(duals['terminal_lower'][i]),upper_dual_USD_per_C=float(duals['terminal_upper'][i]),
            air_C=a['ta'][i,1:].tolist(),baseline_air_C=b['ta'][i,1:].tolist(),
            air_lower_dual_USD_per_C=duals['air_lower'][i],air_upper_dual_USD_per_C=duals['air_upper'][i]))
    vlow=net['v_pu2']-cfg['V_min_pu']**2;vhigh=cfg['V_max_pu']**2-net['v_pu2']
    nu=np.array(duals['branch_capacity'][0]).reshape(32,24)
    slack=branches.assigned_Smax_kVA.to_numpy()[:,None]-np.hypot(net['branch_P_kW'],net['branch_Q_kvar'])
    network=[]
    for name,values,margin,unit,slackunit in [
        ('Voltage lower',np.array(duals['voltage_lower']),vlow,'USD/pu²','pu²'),
        ('Voltage upper',np.array(duals['voltage_upper']),vhigh,'USD/pu²','pu²'),
        ('Branch capacity',nu/10000,slack,'USD/kVA','kVA')]:
        network.append(dict(name=name,max_dual=float(values.max()),min_slack=float(margin.min()),
                            active=int(np.sum(values>1e-6)),count=int(values.size),unit=unit,slack_unit=slackunit))
    sensitivity=read(STUDY/'tables/sensitivity_summary.json') if case=='default' else None
    decomposition=None
    if sensitivity:
        plus=read(STUDY/'tables/dr_plus_summary.json');minus=read(STUDY/'tables/dr_minus_summary.json')
        step=plus['required_kWh']-minus['required_kWh']
        decomposition=dict(variable=(plus['compensation_USD']-minus['compensation_USD'])/step,
                           comfort=(plus['weighted_comfort_USD_equivalent']-minus['weighted_comfort_USD_equivalent'])/step,
                           step_kWh=step/2)
    report=(MODEL/'reports/V3_DUAL_SENSITIVITY_ANALYSIS.md').read_text(encoding='utf-8')
    blocks=re.findall(r'\$\$(.*?)\$\$',report,re.S)
    lagrangian=next(x.strip() for x in blocks if r'\mathcal L={}' in x)
    constraints=next(x.strip() for x in blocks if r'g^{cap}' in x)
    cone=next(x.strip() for x in blocks if r's_{\ell,t}=' in x and r'\mathcal Q_3' in x)
    return dict(case=case,label=CASES[case],summary=summary,
        cap=cap,houses=terminal,network=network,kkt=summary['kkt'],
        sensitivity=sensitivity,decomposition=decomposition,math=dict(lagrangian=lagrangian,constraints=constraints,cone=cone),
        provenance=dict(summary=f'{case}_summary.json',duals=f'{case}_duals.json',active_dual_threshold=1e-6))
