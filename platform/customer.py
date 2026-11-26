"""Customer preferences and money reporting around the shared VPP engine."""
from pathlib import Path
import csv, json, math, shutil

ROOT=Path(__file__).resolve().parent
MODEL=ROOT.parent

def economics():
    return json.loads((MODEL/'config/emergency_parameters.json').read_text())

def home():
    e=economics()
    with (MODEL/'data/processed/heterogeneous/houses_180.csv').open() as f:
        h=next(x for x in csv.DictReader(f) if x['house_id']==e['profile_house_id'])
    return {'house_id':h['house_id'],'archetype':h['archetype'],
            'preferred_C':float(h['T_normal_C']),'minimum_C':18.,'maximum_C':22.5,
            'area_ft2':{'A':1600,'B':1950,'C':2200}[h['archetype']],
            'heating':'Heat pump','priority':'balanced'}

def preferences(obj):
    if obj.get('house_id')!=home()['house_id']:
        raise ValueError('Find your home before continuing.')
    try:
        vals=[float(obj[k]) for k in ['minimum_C','preferred_C','maximum_C']]
    except (KeyError,ValueError,TypeError):
        raise ValueError('Enter all three temperatures.')
    if not all(math.isfinite(x) for x in vals):
        raise ValueError('Enter valid temperatures.')
    lo,pref,hi=vals
    if not lo<=pref<=hi:
        raise ValueError('Keep your preferred temperature between your minimum and maximum.')
    if not 18<=pref<=22.5:
        raise ValueError('Choose a preferred temperature from 64.4°F to 72.5°F.')
    if lo<5 or hi>35:
        raise ValueError('Choose comfort limits from 41°F to 95°F.')
    priority=obj.get('priority','balanced')
    if priority not in ['comfort','balanced','rewards']:raise ValueError('Choose a participation priority.')
    return dict(house_id=obj['house_id'],minimum_C=lo,preferred_C=pref,maximum_C=hi,priority=priority)

def prepare_run(work, customer=None, archived=None):
    """Copy only required fixed inputs, then let src.prepare rebuild derived data."""
    if not archived:
        from participation import prepare_inputs
        return prepare_inputs(work,preferences(customer) if customer else None,economics())
    import pandas as pd
    from src.prepare import load
    from src.baseline import simulate
    shutil.copytree(MODEL/'config',work/'config',dirs_exist_ok=True)
    shutil.copytree(MODEL/'data/v1_reference',work/'data/v1_reference',dirs_exist_ok=True)
    kind='homogeneous' if archived and archived['homogeneous'] else 'heterogeneous'
    dest=work/'data/processed'/kind;dest.mkdir(parents=True,exist_ok=True)
    h=pd.read_csv(MODEL/'data/processed'/kind/'houses_180.csv')
    original=h.copy(deep=True)
    if customer:
        customer=preferences(customer);idx=h.index[h.house_id==customer['house_id']][0]
        h['comfort_min_C']=18.;h['comfort_max_C']=22.5
        h.loc[idx,['T_normal_C','comfort_min_C','comfort_max_C']]=[customer['preferred_C'],customer['minimum_C'],customer['maximum_C']]
        physical=[x for x in original.columns if x not in ['T_normal_C','T_a0_C','T_m0_C']]
        assert h[physical].equals(original[physical])
        assert h.loc[h.index!=idx,original.columns].equals(original.loc[original.index!=idx])
    assert len(h)==180
    h.to_csv(dest/'houses_180.csv',index=False)
    e=economics();cfg=json.loads((work/'config/scenarios.json').read_text())
    if not archived:
        cfg.update(c0=e['c0_USD_per_kWh'],beta=e['beta_USD_per_kWh2'],gamma=e['gamma_USD_per_C2h'],fixed_reward_USD=e['fixed_reward_USD'],retail_USD_per_kWh=e['retail_USD_per_kWh'])
        (work/'config/economic_parameters.json').write_text(json.dumps(e,indent=2))
    (work/'config/scenarios.json').write_text(json.dumps(cfg,indent=2))
    d=load(work,homogeneous=kind=='homogeneous');b=simulate(d)
    if customer:
        import numpy as np
        old=np.load(MODEL/'data/processed/heterogeneous/baseline.npz')
        idx=d.houses.index[d.houses.house_id==customer['house_id']][0]
        keep=np.arange(180)!=idx
        assert np.max(np.abs(b['p'][keep]-old['p'][keep]))<1e-10
        identity=float(old['p'].sum()*.25-old['p'][idx].sum()*.25+b['p'][idx].sum()*.25)
        assert abs(identity-b['E_base_kWh'])<1e-9
        b['customer_baseline_check']={'portfolio_identity_error_kWh':abs(identity-b['E_base_kWh']),'other_179_power_max_change_kW':float(np.max(np.abs(b['p'][keep]-old['p'][keep]))),'households':180,'physical_parameters_unchanged':True}
        (work/'customer.json').write_text(json.dumps(customer,indent=2))
    return d,b,e
