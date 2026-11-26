"""Expose validated research trajectories as local selectable integration snapshots; no solve."""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parent;MODEL=ROOT.parent

def restore_participation_results():
 sys.path.insert(0,str(MODEL))
 from customer import home,prepare_run
 from participation import ParticipationProblem,VERSION
 from live_shadows import kkt
 from src.results import save,validate
 from src.feeder_model import evaluate
 cases=[('priority0001','comfort','results/population_comfort_preferences/S1',None),('priority0002','balanced','results/population_comfort_preferences/H001_Balanced',None),('priority0003','rewards','results/population_comfort_preferences/H001_Rewards_First',None),('priority0004','balanced','results/temperature_preference_sensitivity/D_m1_narrow',69.02409519100915),('priority0005','rewards','results/temperature_preference_sensitivity/D_m0p25_narrow',69.02409519100915)]
 for jid,priority,rel,minimum in cases:
  case='run_'+jid;work=ROOT/'work/runs'/jid;out=work/'results/tables'/case
  if (out/'summary.json').exists():continue
  work.mkdir(parents=True,exist_ok=True);h=home();q={k:h[k] for k in ['house_id','preferred_C','minimum_C','maximum_C']};q['priority']=priority
  if minimum is not None:q['minimum_C']=(minimum-32)/1.8
  d,b,e=prepare_run(work,q);source=MODEL/rel;info=json.loads((source/'summary.json').read_text());raw=dict(np.load(source/'solution.npz'));r={k:raw[k] for k in ['p','ta','tm','setpoint','qth']};r['network']=evaluate(d,r['p'],b['bgP'],b['bgQ']);check=validate(d,b,r,info['required_kWh']);assert check['validation_pass']
  assert np.array_equal(raw['gamma'],d.houses.comfort_weight_USD_per_C2h.to_numpy())
  m=ParticipationProblem(d,b);m.beta.value=info['beta'];m.gamma.value=info['gamma'];m.dp.value=r['p']-b['p'];m.ds.value=r['setpoint']-d.houses.T_normal_C.to_numpy()[:,None];m.da.value=r['ta']-b['ta'];m.dm.value=r['tm']-b['tm'];m.r.value=np.maximum(.25*(b['p']-r['p']).sum(axis=1),0)
  dual=dict(np.load(source/'duals.npz'))
  for name,c in m.constraint_refs.items():
   if name=='branch_capacity':c.save_dual_value(np.column_stack([dual[name+'_0'].ravel(),dual[name+'_1'].T]))
   else:c.save_dual_value(dual[name])
  audit=kkt(m);assert audit['stationarity_max']<1e-4,audit
  info.update(check,scenario=case,source_scenario='customer',customer=q,participation_model=VERSION,participation_counts=d.houses.participation_preference.value_counts().to_dict(),gamma_by_house_USD_per_C2h=raw['gamma'].tolist(),kkt=audit,customer_baseline_check=b['customer_baseline_check'],restored_research_source=rel)
  info.pop('dual_analysis_case',None);save(d,b,case,r,info);np.savez_compressed(out/'duals.npz',**dual)
  (work/'job.json').write_text(json.dumps(dict(id=jid,scenario='customer',state='done',phase='Ready',started_at=0,result_id=case,elapsed_s=0)))
