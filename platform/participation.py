"""S1 participation weights around the unchanged full VPP constraint engine."""
from pathlib import Path
from types import SimpleNamespace
import json,shutil,sys,hashlib
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent;MODEL=ROOT.parent
FIXED=MODEL/'results/individual_comfort_preferences/fixed_inputs'
ASSIGNMENT=MODEL/'results/population_comfort_preferences/S1_assignment.csv'
PRIORITIES={'comfort':('Comfort First',4.),'balanced':('Balanced',1.),'rewards':('Rewards First',.25)}
VERSION='S1-participation-v1'

def read(path):return pd.read_csv(path,float_precision='round_trip')
def population():
 a=read(ASSIGNMENT)
 assert len(a)==180 and a.house_id.is_unique
 assert a.preference.value_counts().to_dict()=={'Balanced':90,'Comfort First':54,'Rewards First':36}
 for key,(label,m) in PRIORITIES.items():
  assert np.all(a.loc[a.preference==label,'multiplier']==m)
 return a

def prepare_inputs(work,customer,e):
 """Use frozen baseline for bounds/weight changes; original baseline equations for normal changes."""
 from src.baseline import simulate
 dest=work/'data/processed/heterogeneous';dest.mkdir(parents=True,exist_ok=True)
 shutil.copytree(FIXED/'config',work/'config',dirs_exist_ok=True)
 shutil.copytree(FIXED/'data/v1_reference',work/'data/v1_reference',dirs_exist_ok=True)
 shutil.copytree(FIXED/'data/processed/heterogeneous',dest,dirs_exist_ok=True)
 h=read(dest/'houses_180.csv');original=h.copy(deep=True);a=population();assert a.house_id.equals(h.house_id)
 cfg=json.loads((work/'config/scenarios.json').read_text());cfg.update(c0=e['c0_USD_per_kWh'],beta=e['beta_USD_per_kWh2'],gamma=e['gamma_USD_per_C2h'],fixed_reward_USD=e['fixed_reward_USD'],retail_USD_per_kWh=e['retail_USD_per_kWh'],participation_model=VERSION)
 (work/'config/scenarios.json').write_text(json.dumps(cfg,indent=2));(work/'config/economic_parameters.json').write_text(json.dumps(e,indent=2))
 customer=customer or {};selected=customer.get('house_id',e['profile_house_id']);j=int(h.index[h.house_id==selected][0])
 if customer:
  h.loc[j,['T_normal_C','T_a0_C','T_m0_C']]=customer['preferred_C']
  h.loc[j,['comfort_min_C','comfort_max_C']]=[customer['minimum_C'],customer['maximum_C']]
  label,m=PRIORITIES[customer.get('priority','balanced')];a.loc[j,['preference','multiplier']]=[label,m]
 # No override when preparing the initialization snapshot without a customer.
 h['participation_preference']=a.preference;h['comfort_multiplier']=a.multiplier
 h['comfort_weight_USD_per_C2h']=a.multiplier*e['gamma_USD_per_C2h']
 h.to_csv(dest/'houses_180.csv',index=False)
 mat=json.loads((dest/'building_matrices.json').read_text());perf=read(dest/'hp_performance.csv');ids=h.house_id
 hp={k:np.stack([perf.loc[perf.house_id==hid].sort_values('time_index')[k].to_numpy() for hid in ids]) for k in perf if k not in ['house_id','archetype','time_index']}
 H=np.zeros((33,180));H[h.bus_id.to_numpy()-1,np.arange(180)]=1
 d=SimpleNamespace(root=work,input_dir=dest,cfg=cfg,houses=h,archetypes=read(dest/'archetypes.csv'),weather=read(dest/'weather_24.csv'),scaling=read(dest/'load_scaling_24.csv'),branches=read(dest/'branch_limits.csv'),buses=read(dest/'buses.csv'),hp=hp,Ad=np.array([mat[x]['A_d'] for x in ids]),Bd=np.array([mat[x]['B_d'] for x in ids]),Ed=np.array([mat[x]['E_d'] for x in ids]),H=H,homogeneous=False,zoh_residual=json.loads((dest/'baseline_summary.json').read_text())['zoh_identity_residual'])
 old=dict(np.load(dest/'baseline.npz'));recomputed=False;cached=False;changed=bool(h.loc[j,'T_normal_C']!=original.loc[j,'T_normal_C'])
 if changed:
  ra=float(h.loc[j,'R_ao_K_per_kW']);target=float(h.loc[j,'T_normal_C']);bias=((target-hp['outdoor_temp_C'][j])/ra-hp['Q_int_kWth'][j]-hp['Q_sol_kWth'][j])/hp['COP'][j];den=1+.5*hp['k_inst_kW_per_K'][j]*d.Bd[j,0]*hp['COP'][j]
  hp['P_bias_kW'][j]=bias;hp['P_bias_eff_kW'][j]=bias/den
  for k,v in hp.items():perf.loc[perf.house_id==selected,k]=v[j]
  perf.to_csv(dest/'hp_performance.csv',index=False)
  digest=hashlib.sha256(json.dumps([selected,target],sort_keys=True).encode())
  for name in ['houses_180.csv','baseline.npz','hp_performance.csv','building_matrices.json','buses.csv','load_scaling_24.csv']:
   digest.update((FIXED/'data/processed/heterogeneous'/name).read_bytes())
  cache=ROOT/'work/baselines'/digest.hexdigest()
  if (cache/'baseline.npz').exists():
   for name in ['baseline.npz','baseline_summary.json','bus_loads_24.csv']:shutil.copy2(cache/name,dest/name)
   b=dict(np.load(dest/'baseline.npz'));b['E_base_kWh']=float(.25*b['p'].sum());cached=True
  else:
   b=simulate(d);recomputed=True;cache.mkdir(parents=True,exist_ok=True)
   for name in ['baseline_summary.json','bus_loads_24.csv','baseline.npz']:shutil.copy2(dest/name,cache/name)
 else:
  b=old;b['E_base_kWh']=float(.25*b['p'].sum())
 keep=np.arange(180)!=j
 assert np.array_equal(b['p'][keep],old['p'][keep])
 identity=.25*(old['p'].sum()-old['p'][j].sum()+b['p'][j].sum())
 check={'portfolio_identity_error_kWh':abs(identity-b['E_base_kWh']),'other_179_power_max_change_kW':float(abs(b['p'][keep]-old['p'][keep]).max()),'households':180,'physical_parameters_unchanged':True,'baseline_recomputed':recomputed,'baseline_cache_reused':cached,'baseline_source':'frozen_phase1' if not changed else 'normal_preference_cached' if cached else 'normal_preference_recomputed'}
 assert check['portfolio_identity_error_kWh']<1e-9
 b['customer_baseline_check']=check
 a[['house_id','archetype','bus_id','preference','multiplier']].to_csv(dest/'participation_preferences.csv',index=False)
 if customer:(work/'customer.json').write_text(json.dumps(customer,indent=2))
 return d,b,e

# This is the research objective substitution, reusing every original constraint.
from src.optimization import VPPProblem
import cvxpy as cp
class ParticipationProblem(VPPProblem):
 def __init__(self,d,b,**kwargs):
  super().__init__(d,b,**kwargs)
  self.multipliers=d.houses.comfort_multiplier.to_numpy()
  self.problem=cp.Problem(cp.Minimize(self.c0*cp.sum(self.r)+.5*self.beta*cp.sum_squares(self.r)+self.gamma*.25*cp.sum(cp.multiply(self.multipliers[:,None],cp.square(self.da[:,1:])))),self.problem.constraints)
  assert self.problem.is_dcp()
 def solve(self,beta,gamma):
  self.d.houses["comfort_weight_USD_per_C2h"]=gamma*self.multipliers
  info,r=super().solve(beta,gamma)
  info.update(participation_model=VERSION,gamma_by_house_USD_per_C2h=(gamma*self.multipliers).tolist(),participation_counts=self.d.houses.participation_preference.value_counts().to_dict())
  if r is not None:info['weighted_comfort_USD_equivalent']=float(.25*np.sum((gamma*self.multipliers)[:,None]*(r['ta'][:,1:]-self.b['ta'][:,1:])**2))
  return info,r

def save_duals(problem,out):
 values={}
 for name,c in problem.constraint_refs.items():
  if isinstance(c.dual_value,list):
   for j,x in enumerate(c.dual_value):values[name+'_'+str(j)]=x
  else:values[name]=np.asarray(c.dual_value)
 np.savez_compressed(out/'duals.npz',**values)
