"""Focused local V3 validation and RHS sensitivity through the existing VPP engine."""
from pathlib import Path
import os,sys,json,argparse,time,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/v3_validation_dual_20261120'
TMP=ROOT/'work/v3_dual_20261120/tmp';TMP.mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(TMP)
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'platform')]
import numpy as np
import pandas as pd
import cvxpy as cp
from customer import prepare_run,home,economics
from src.optimization import VPPProblem
from src.results import validate,save

def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(obj,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')

def duals(m):
 return {name:([np.asarray(v) for v in c.dual_value] if isinstance(c,cp.constraints.second_order.SOC) else np.asarray(c.dual_value)) for name,c in m.constraint_refs.items()}

def kkt(m):
 variables=[m.dp,m.ds,m.da,m.dm,m.r]
 grad={v.id:np.zeros(v.size) for v in variables}
 def add(expr,weights,scale=1):
  w=np.asarray(weights).reshape(-1,order='F')
  for v,g in expr.grad.items():
   if g is not None:grad[v.id]+=scale*np.asarray(g@w).ravel()
 # CVXPY 1.5.3's matrix-slice quad_over_lin gradient uses an inconsistent
 # vector order. The canonicalized objective is correct; audit it analytically.
 grad[m.r.id]=m.c0+float(m.beta.value)*np.asarray(m.r.value)
 objective_air=np.zeros(m.da.shape)
 objective_air[:,1:]=2*float(m.gamma.value)*.25*np.asarray(m.da.value)[:,1:]
 grad[m.da.id]=objective_air.reshape(-1,order='F')
 ineq_primal=0.;eq_primal=0.;complement=0.;dual_min=0.;soc_feas=0.;soc_comp=0.
 for name,c in m.constraint_refs.items():
  if isinstance(c,cp.constraints.second_order.SOC):
   nu=np.asarray(c.dual_value[0]).ravel();eta=np.asarray(c.dual_value[1]);t=np.asarray(c.args[0].value).ravel();x=np.asarray(c.args[1].value)
   add(c.args[0],nu,-1);add(c.args[1],eta,-1)
   soc_feas=max(0.,float(np.max(np.linalg.norm(eta,axis=0)-nu)))
   ineq_primal=max(ineq_primal,float(np.max(np.linalg.norm(x,axis=0)-t)))
   soc_comp=float(np.max(np.abs(nu*t+np.sum(eta*x,axis=0))))
  else:
   val=np.asarray(c.expr.value);dv=np.asarray(c.dual_value);add(c.expr,dv)
   if isinstance(c,cp.constraints.zero.Equality):eq_primal=max(eq_primal,float(np.max(np.abs(val))))
   else:
    ineq_primal=max(ineq_primal,float(np.max(val)));dual_min=min(dual_min,float(dv.min()));complement=max(complement,float(np.max(np.abs(val*dv))))
 # r >= 0 is a CVXPY variable-domain bound. Recover its nonnegative multiplier.
 r=np.asarray(m.r.value);raw=grad[m.r.id];alpha=np.where(r<1e-7,np.maximum(raw,0),0.)
 grad[m.r.id]-=alpha
 return {'equality_primal_max':eq_primal,'inequality_primal_max':max(0,ineq_primal),'inequality_dual_min':dual_min,'soc_dual_feasibility_max':soc_feas,'scalar_complementarity_max_USD':complement,'soc_complementarity_max_USD':soc_comp,'domain_complementarity_max_USD':float(np.max(np.abs(alpha*r))),'stationarity_max':float(max(np.max(np.abs(g)) for g in grad.values())),'stationarity_by_variable':{name:float(np.max(np.abs(grad[v.id]))) for name,v in zip(['delta_power','delta_setpoint','delta_air','delta_mass','positive_reduction'],variables)}}

def checked_solve(m,d,b,e,name):
 print('Solving',name,flush=True)
 info,r=m.solve(e['beta_USD_per_kWh2'],e['gamma_USD_per_C2h'])
 if r is None:
  write(OUT/'tables'/f'{name}_infeasible.json',info)
  raise RuntimeError(f'{name}: {info["solver_status"]}; constraints were not weakened')
 checks=validate(d,b,r,info['required_kWh'])
 lo=-5/9-np.asarray(m.terminal_lower_relaxation.value)
 checks['terminal_air_max_violation_C']=float(max(0,np.max(lo-(r['ta'][:,-1]-b['ta'][:,-1])),np.max((r['ta'][:,-1]-b['ta'][:,-1])-5/9)))
 checks['aggregate_cap_max_violation_kW']=float(max(0,np.max((r['p']-b['p']).sum(axis=0)-m.cap_relaxation.value)))
 failures=[k for k,v in checks.items() if isinstance(v,(int,float)) and not isinstance(v,bool) and v>(1e-4 if k=='DR_shortfall_kWh' else 1e-3 if k=='branch_max_violation_kVA' else 1e-5)]
 checks.update(validation_pass=not failures,failed_checks=','.join(failures));info.update(checks)
 info.update(case=name,is_dcp=m.problem.is_dcp(),is_dpp=m.problem.is_dpp(),customer=getattr(d,'customer_request',None),kkt=kkt(m))
 write(OUT/'tables'/f'{name}_summary.json',info)
 np.savez_compressed(OUT/'tables'/f'{name}_checkpoint.npz',p=r['p'],ta=r['ta'],tm=r['tm'],setpoint=r['setpoint'],r_proxy=m.r.value)
 write(OUT/'tables'/f'{name}_duals.json',duals(m))
 assert info['validation_pass'],(name,checks)
 assert info['kkt']['stationarity_max']<1e-4,(name,info['kkt'])
 assert max(info['kkt']['scalar_complementarity_max_USD'],info['kkt']['soc_complementarity_max_USD'])<1e-4
 info['objective_reconstruction_abs_USD']=abs(info['objective_USD_equivalent']-info['variable_compensation_USD']-info['weighted_comfort_USD_equivalent'])
 assert info['objective_reconstruction_abs_USD']<1e-5
 write(OUT/'tables'/f'{name}_summary.json',info)
 print('Done',name,info['solver_status'],'objective',info['objective_USD_equivalent'],'lambda',info['DR_shadow_USD_per_kWh'],'KKT',info['kkt']['stationarity_max'],flush=True)
 return info,r

def objective_gradient_audit(m,path):
 """Check the analytic air-state gradient without changing the solved point."""
 original=m.da.value.copy();exact=np.zeros(original.shape)
 exact[:,1:]=2*float(m.gamma.value)*.25*original[:,1:]
 automatic=np.asarray(m.problem.objective.expr.grad[m.da].todense()).ravel().reshape(original.shape,order='F')
 rows=[];eps=1e-5
 try:
  for i,k in [(0,2),(1,1),(179,24)]:
   x=original.copy();x[i,k]+=eps;m.da.value=x;plus=float(m.problem.objective.expr.value)
   x=original.copy();x[i,k]-=eps;m.da.value=x;minus=float(m.problem.objective.expr.value)
   finite=(plus-minus)/(2*eps)
   rows.append({'house_index':i,'state_index':k,'analytic':exact[i,k],'expression_grad':automatic[i,k],'central_difference':finite,'analytic_difference_abs':abs(finite-exact[i,k])})
 finally:m.da.value=original
 assert max(x['analytic_difference_abs'] for x in rows)<1e-7
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(path,index=False)
 return rows

def case_input(name):
 h=home();p=h['preferred_C'];req={k:h[k] for k in ['house_id','preferred_C','minimum_C','maximum_C']}
 if name=='lower_preferred':req['preferred_C']=p-1.
 if name=='narrow_comfort':req.update(minimum_C=p-.25,maximum_C=p+.25)
 return req

def prepare_case(name):
 dest=OUT/'cases'/name;dest.mkdir(parents=True,exist_ok=True)
 req=case_input(name);d,b,e=prepare_run(dest,req);d.customer_request=req
 # Independent preservation and background identities against frozen source data.
 original=pd.read_csv(ROOT/'data/processed/heterogeneous/houses_180.csv');j=int(d.houses.index[d.houses.house_id==req['house_id']][0]);keep=np.arange(180)!=j
 physical=[c for c in original if c not in ['T_normal_C','T_a0_C','T_m0_C']]
 assert np.allclose(d.houses[physical].select_dtypes('number'),original[physical].select_dtypes('number'),atol=0,rtol=0)
 assert d.houses[['house_id','archetype','bus_id']].equals(original[['house_id','archetype','bus_id']])
 assert np.allclose(d.houses.loc[keep,'T_normal_C'],original.loc[keep,'T_normal_C'],atol=0,rtol=0)
 assert np.all(d.houses.loc[keep,'comfort_min_C']==18) and np.all(d.houses.loc[keep,'comfort_max_C']==22.5)
 assert d.houses.loc[j,'comfort_min_C']==req['minimum_C'] and d.houses.loc[j,'comfort_max_C']==req['maximum_C']
 old=np.load(ROOT/'data/processed/heterogeneous/baseline.npz');lam=d.scaling.normalized_lambda.to_numpy()
 rp=d.buses.base_P_kW.to_numpy()[:,None]*lam;rq=d.buses.base_Q_kvar.to_numpy()[:,None]*lam
 audit={**b['customer_baseline_check'],'background_P_identity_max_kW':float(np.max(np.abs(b['bgP']+d.H@b['p']-rp))),'background_Q_identity_max_kvar':float(np.max(np.abs(b['bgQ']+np.tan(np.arccos(.98))*d.H@b['p']-rq))),'updated_initial_air_mass_error_C':float(max(np.max(np.abs(b['ta'][:,0]-d.houses.T_normal_C)),np.max(np.abs(b['tm'][:,0]-d.houses.T_normal_C)))),'baseline_change_outside_selected_bus_kW':float(np.max(np.abs((b['bgP']-old['bgP'])[np.arange(33)!=d.houses.loc[j,'bus_id']-1])))}
 assert max(audit['background_P_identity_max_kW'],audit['background_Q_identity_max_kvar'],audit['updated_initial_air_mass_error_C'],audit['baseline_change_outside_selected_bus_kW'])<1e-9
 write(dest/'baseline_audit.json',audit)
 return d,b,e,j,audit

def save_personal(name,d,b,e,j,audit,m,info,r):
 save(d,b,name,r,info)
 h=pd.read_csv(d.root/'results/tables'/name/'household_summary.csv').iloc[j]
 red=float(.25*np.sum(b['p'][j]-r['p'][j]));variable=e['c0_USD_per_kWh']*max(red,0)+.5*e['beta_USD_per_kWh2']*max(red,0)**2
 assert abs(h.total_compensation_USD-e['fixed_reward_USD']-variable)<1e-9
 assert abs(h.total_benefit_USD-h.total_compensation_USD-e['retail_USD_per_kWh']*red)<1e-9
 write(OUT/'tables'/f'{name}_customer.json',h.to_dict())
 write(OUT/'tables'/f'{name}_duals.json',duals(m))

def export_dual_tables(d,b,r,m):
 dv=duals(m);out=OUT/'tables';out.mkdir(parents=True,exist_ok=True)
 times=d.weather.timestamp_local.to_numpy();cap=m.cap_relaxation.value-(r['p']-b['p']).sum(axis=0)
 pd.DataFrame({'time_index':range(24),'timestamp_local':times,'slack_kW':cap,'dual_USD_per_kW':dv['aggregate_cap'],'active_slack_lt_1e_minus5_kW':cap<1e-5,'dual_gt_1e_minus6_USD_per_kW':dv['aggregate_cap']>1e-6}).to_csv(out/'aggregate_cap_duals.csv',index=False)
 td=pd.DataFrame({'house_id':d.houses.house_id,'archetype':d.houses.archetype,'bus_id':d.houses.bus_id,'lower_slack_C':r['ta'][:,-1]-b['ta'][:,-1]+5/9,'upper_slack_C':5/9-(r['ta'][:,-1]-b['ta'][:,-1]),'lower_dual_USD_per_C':dv['terminal_lower'],'upper_dual_USD_per_C':dv['terminal_upper']})
 td.to_csv(out/'terminal_temperature_duals.csv',index=False)
 air=[]
 for i in range(180):
  for t in range(24):air.append({'house_id':d.houses.house_id.iloc[i],'state_index':t+1,'lower_slack_C':r['ta'][i,t+1]-m.air_min[i,0],'upper_slack_C':m.air_max[i,0]-r['ta'][i,t+1],'lower_dual_USD_per_C':dv['air_lower'][i,t],'upper_dual_USD_per_C':dv['air_upper'][i,t]})
 pd.DataFrame(air).to_csv(out/'indoor_temperature_duals.csv',index=False)
 nu=np.asarray(dv['branch_capacity'][0]).ravel().reshape(32,24);eta=np.asarray(dv['branch_capacity'][1]).reshape(2,32,24);net=r['network'];network=[]
 for i in range(33):
  for t in range(24):network.append({'group':'voltage','element':i+1,'time_index':t,'lower_dual_USD_per_pu2':dv['voltage_lower'][i,t],'upper_dual_USD_per_pu2':dv['voltage_upper'][i,t],'lower_slack_pu2':net['v_pu2'][i,t]-.9**2,'upper_slack_pu2':1.05**2-net['v_pu2'][i,t]})
 pd.DataFrame(network).to_csv(out/'voltage_duals.csv',index=False)
 branch=[]
 for i,br in enumerate(d.branches.itertuples()):
  for t in range(24):branch.append({'from_bus':br.from_bus,'to_bus':br.to_bus,'time_index':t,'capacity_slack_kVA':br.assigned_Smax_kVA-np.hypot(net['branch_P_kW'][i,t],net['branch_Q_kvar'][i,t]),'cone_scalar_USD_per_pu_power':nu[i,t],'capacity_dual_USD_per_kVA':nu[i,t]/10000,'cone_P_component':eta[0,i,t],'cone_Q_component':eta[1,i,t]})
 pd.DataFrame(branch).to_csv(out/'branch_cone_duals.csv',index=False)
 stats={}
 for col in ['lower_dual_USD_per_C','upper_dual_USD_per_C']:
  x=td[col];stats[col]={'min':x.min(),'max':x.max(),'median':x.median(),'mean':x.mean(),'nonzero_above_1e_minus6':int((x>1e-6).sum())}
 write(out/'terminal_statistics.json',stats)
 return dv,td

def finite_differences(d,b,e,j,m,baseinfo,r):
 dv,td=export_dual_tables(d,b,r,m);J=baseinfo['objective_USD_equivalent'];required=float(m.required_reduction.value)
 active=np.flatnonzero((dv['aggregate_cap']>1e-6)&(np.abs((r['p']-b['p']).sum(axis=0))<1e-5));t=int(active[-1])
 candidates=td.index[(td.lower_slack_C<1e-5)&(td.lower_dual_USD_per_C>1e-6)].to_numpy();idx=int(candidates[np.argsort(td.loc[candidates,'lower_dual_USD_per_C'].to_numpy())[len(candidates)//2]])
 checks=[]
 for name,eps in [('dr_plus',.1),('dr_minus',-.1),('cap_relax',.1),('terminal_relax',.005)]:
  m.required_reduction.value=required;m.cap_relaxation.value=np.zeros(24);m.terminal_lower_relaxation.value=np.zeros(180)
  if name.startswith('dr_'):m.required_reduction.value=required+eps;prediction=float(dv['dr']);unit='USD/kWh';target='portfolio required reduction'
  elif name=='cap_relax':
   x=np.zeros(24);x[t]=eps;m.cap_relaxation.value=x;prediction=-float(dv['aggregate_cap'][t]);unit='USD/kW';target=f'interval {t}'
  else:
   x=np.zeros(180);x[idx]=eps;m.terminal_lower_relaxation.value=x;prediction=-float(dv['terminal_lower'][idx]);unit='USD/degC';target=str(d.houses.house_id.iloc[idx])
  info,rr=checked_solve(m,d,b,e,name);delta=info['objective_USD_equivalent']-J;slope=delta/eps
  checks.append(dict(test=name,target=target,step=eps,units=unit,base_objective_USD=J,perturbed_objective_USD=info['objective_USD_equivalent'],objective_change_USD=delta,dual_predicted_derivative=prediction,finite_difference_derivative=slope,relative_error=abs(slope-prediction)/max(abs(prediction),1e-12),validation_pass=info['validation_pass']))
  pd.DataFrame(checks).to_csv(OUT/'tables/finite_differences.csv',index=False)
 plus,minus=checks[:2];central=(plus['perturbed_objective_USD']-minus['perturbed_objective_USD'])/.2
 write(OUT/'tables/sensitivity_summary.json',{'DR_shadow_USD_per_kWh':float(dv['dr']),'DR_central_difference_USD_per_kWh':central,'DR_central_relative_error':abs(central-float(dv['dr']))/float(dv['dr']),'cap_interval':t,'terminal_house_id':str(d.houses.house_id.iloc[idx]),'finite_difference_tests':checks})
 assert all(x['relative_error']<.02 for x in checks),checks

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--case',choices=['default','lower_preferred','narrow_comfort','all'],default='all');args=ap.parse_args()
 manifest=ROOT/'work/v3_dual_20261120/preservation_before.json'
 if not manifest.exists():
  import subprocess
  files=subprocess.check_output(['git','ls-files','data','results','platform/web','platform/customer.py','src/results.py','src/optimization.py','config'],cwd=ROOT,text=True).splitlines()
  write(manifest,{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files if not p.startswith('results/v3_validation_dual_20261120/')})
 names=['default','lower_preferred','narrow_comfort'] if args.case=='all' else [args.case]
 main_model=None
 for name in names:
  d,b,e,j,audit=prepare_case(name);m=VPPProblem(d,b,cap=True,network=True);info,r=checked_solve(m,d,b,e,name);save_personal(name,d,b,e,j,audit,m,info,r)
  if name=='default':
   reference=json.loads((ROOT/'reports/customer_review_results.json').read_text())['economic_checks']['main']
   assert abs(info['objective_USD_equivalent']-reference['objective_USD_equivalent'])<1e-4
   objective_gradient_audit(m,OUT/'tables/objective_gradient_audit.csv')
   export_dual_tables(d,b,r,m)
   main_model=(d,b,e,j,m,info,r)
 if main_model is not None:finite_differences(*main_model)
 before=json.loads((ROOT/'work/v3_dual_20261120/preservation_before.json').read_text())
 changes=[p for p,h in before.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
 assert set(changes).issubset({'src/optimization.py'}),changes
 write(OUT/'tables/preservation_check.json',{'changed_in_instrumentation_manifest':changes,'frontend_and_accepted_inputs_results_unchanged':True})
 print('COMPLETE',OUT,flush=True)

if __name__=='__main__':main()
