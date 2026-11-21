"""Phase 2: local population preferences; frozen Phase 1 inputs, no baseline simulation."""
from pathlib import Path
from types import SimpleNamespace
import os,sys,json,hashlib,subprocess,argparse,concurrent.futures
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/population_comfort_preferences'
FIX=ROOT/'results/individual_comfort_preferences/fixed_inputs'
TMP=ROOT/'work/population_comfort/tmp';TMP.mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(TMP)
os.environ['MPLCONFIGDIR']=str(ROOT/'work/population_comfort/mpl')
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import cvxpy as cp
from src.optimization import VPPProblem
from src.results import validate
PREF=['Comfort First','Balanced','Rewards First'];MULT=dict(zip(PREF,[4.,1.,.25]));SEED=20261120

def write(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,indent=2,default=lambda v:v.tolist() if isinstance(v,np.ndarray) else v.item() if isinstance(v,np.generic) else str(v)),encoding='utf-8')
def read(p):return pd.read_csv(p,float_precision='round_trip')
def git(*args):return subprocess.check_output(['git','-c','core.excludesFile=.git/info/exclude',*args],cwd=ROOT,text=True).strip()
def hashes():return {str(p.relative_to(FIX)):hashlib.sha256(p.read_bytes()).hexdigest() for p in FIX.rglob('*') if p.is_file()}
def inputs():
 p=FIX/'data/processed/heterogeneous';h=read(p/'houses_180.csv');mat=json.loads((p/'building_matrices.json').read_text());perf=read(p/'hp_performance.csv')
 hp={k:np.stack([perf.loc[perf.house_id==hid].sort_values('time_index')[k].to_numpy() for hid in h.house_id]) for k in perf.columns if k not in ['house_id','archetype','time_index']}
 H=np.zeros((33,180));H[h.bus_id.to_numpy()-1,np.arange(180)]=1
 d=SimpleNamespace(root=OUT,input_dir=p,cfg=json.loads((FIX/'config/scenarios.json').read_text()),houses=h,hp=hp,Ad=np.array([mat[x]['A_d'] for x in h.house_id]),Bd=np.array([mat[x]['B_d'] for x in h.house_id]),Ed=np.array([mat[x]['E_d'] for x in h.house_id]),H=H,weather=read(p/'weather_24.csv'),scaling=read(p/'load_scaling_24.csv'),buses=read(p/'buses.csv'),branches=read(p/'branch_limits.csv'),homogeneous=False)
 b=dict(np.load(p/'baseline.npz'));b['E_base_kWh']=float(b['p'].sum()*.25)
 return d,b,json.loads((FIX/'config/emergency_parameters.json').read_text())

def assignments(d):
 # Rounded proportional quotas with exact scenario totals; one shared random order
 # per archetype makes S1 Rewards First a fixed subset of S2 Rewards First.
 quotas={'S0':{'A':[0,90,0],'B':[0,54,0],'C':[0,36,0]},'S1':{'A':[27,45,18],'B':[16,27,11],'C':[11,18,7]},'S2':{'A':[18,27,45],'B':[11,16,27],'C':[7,11,18]}}
 rng=np.random.default_rng(SEED);orders={a:rng.permutation(d.houses.index[d.houses.archetype==a]) for a in ['A','B','C']};out={}
 for name in quotas:
  x=d.houses.copy();x['preference']='';x['multiplier']=np.nan
  for a,counts in quotas[name].items():
   begin=0
   for label,count in zip(PREF,counts):
    ix=orders[a][begin:begin+count];x.loc[ix,'preference']=label;x.loc[ix,'multiplier']=MULT[label];begin+=count
   assert begin==len(orders[a])
  assert x.preference.ne('').all() and len(x)==180
  x.to_csv(OUT/(name+'_assignment.csv'),index=False);out[name]=x
  for a in ['A','B','C']:
   expected=np.array(quotas[name][a]);actual=x[x.archetype==a].preference.value_counts().reindex(PREF,fill_value=0).to_numpy();assert np.array_equal(expected,actual)
 h001=int(d.houses.index[d.houses.house_id=='H001'][0]);basepref=out['S1'].loc[h001,'preference']
 cases={k:k for k in out}
 for label in PREF:
  if label==basepref:cases['H001_'+label.replace(' ','_')]='S1'
  else:
   name='H001_'+label.replace(' ','_');x=out['S1'].copy();x.loc[h001,['preference','multiplier']]=[label,MULT[label]]
   assert x.drop(h001).equals(out['S1'].drop(h001));x.to_csv(OUT/(name+'_assignment.csv'),index=False);cases[name]=name
 audit=[]
 for name,x in out.items():
  for (a,label),g in x.groupby(['archetype','preference']):
   audit.append(dict(scenario=name,archetype=a,preference=label,n=len(g),mean_Rao=g.R_ao_K_per_kW.mean(),mean_Cm=g.C_m_kWh_per_K.mean(),mean_normal_C=g.T_normal_C.mean(),distinct_buses=g.bus_id.nunique()))
 pd.DataFrame(audit).to_csv(OUT/'assignment_physical_balance.csv',index=False)
 pd.concat([x.groupby(['bus_id','preference']).size().rename('count').reset_index().assign(scenario=k) for k,x in out.items()]).to_csv(OUT/'assignment_bus_counts.csv',index=False)
 write(OUT/'design.json',dict(seed=SEED,quotas=quotas,case_sources=cases,H001_S1_preference=basepref,assignment='Single seeded random order within each archetype; nested preference allocation across S1/S2. No outcome-based reassignment.'))
 return cases

def solve(name):
 d,b,e=inputs();assignment=read(OUT/(name+'_assignment.csv'));assert assignment.house_id.equals(d.houses.house_id)
 w=assignment.multiplier.to_numpy()*e['gamma_USD_per_C2h'];m=VPPProblem(d,b,cap=True,network=True)
 m.problem=cp.Problem(cp.Minimize(m.c0*cp.sum(m.r)+.5*m.beta*cp.sum_squares(m.r)+.25*cp.sum(cp.multiply(w[:,None],cp.square(m.da[:,1:])))),m.problem.constraints)
 assert m.problem.is_dcp()
 print('Solving '+name,flush=True);info,r=m.solve(e['beta_USD_per_kWh2'],e['gamma_USD_per_C2h'])
 assert r is not None and info['solver_status']=='optimal',info
 check=validate(d,b,r,info['required_kWh']);check['aggregate_cap_max_violation_kW']=float(max(0,(r['p']-b['p']).sum(axis=0).max()));assert check['validation_pass'] and check['aggregate_cap_max_violation_kW']<1e-5,check
 dev=(r['ta'][:,1:]-b['ta'][:,1:])*1.8;cm=.25*(dev/1.8)**2;red=r['red'];rp=np.maximum(red,0);variable=m.c0*rp+.5*e['beta_USD_per_kWh2']*rp**2;bill=e['retail_USD_per_kWh']*red;fixed=e['fixed_reward_USD'];weighted=float(w@cm.sum(axis=1))
 info.update(weighted_comfort_USD_equivalent=weighted,mean_abs_air_deviation_F=float(abs(dev).mean()),max_abs_air_deviation_F=float(abs(dev).max()),unweighted_comfort_C2h=float(cm.sum()),scenario=name,gamma_by_house_USD_per_C2h=w,mean_total_benefit_USD=float((fixed+variable+bill).mean()),total_bill_savings_USD=float(bill.sum()))
 assert abs(info['objective_USD_equivalent']-variable.sum()-weighted)<1e-5
 case=OUT/name;case.mkdir(exist_ok=True)
 house=assignment[['house_id','archetype','bus_id','preference','multiplier']].copy()
 for key,value in dict(gamma=w,reduction_kWh=red,variable_DR_USD=variable,fixed_USD=np.full(180,fixed),total_DR_USD=fixed+variable,bill_savings_USD=bill,total_benefit_USD=fixed+variable+bill,mean_deviation_F=abs(dev).mean(axis=1),max_deviation_F=abs(dev).max(axis=1),min_air_F=r['ta'][:,1:].min(axis=1)*1.8+32,terminal_deviation_F=dev[:,-1],comfort_C2h=cm.sum(axis=1),weighted_comfort_USD=w*cm.sum(axis=1)).items():house[key]=value
 house.to_csv(case/'household_results.csv',index=False)
 # Complete numerical trajectories in CSV as well as compressed arrays.
 pd.DataFrame(dict(house_id=np.repeat(d.houses.house_id,24),time_index=np.tile(np.arange(24),180),power_kW=r['p'].ravel(),baseline_power_kW=b['p'].ravel(),setpoint_C=r['setpoint'].ravel(),thermal_output_kWth=r['qth'].ravel())).to_csv(case/'controls.csv',index=False)
 pd.DataFrame(dict(house_id=np.repeat(d.houses.house_id,25),state_index=np.tile(np.arange(25),180),air_C=r['ta'].ravel(),mass_C=r['tm'].ravel(),baseline_air_C=b['ta'].ravel(),baseline_mass_C=b['tm'].ravel())).to_csv(case/'states.csv',index=False)
 pd.DataFrame(dict(time_index=range(24),timestamp_local=d.weather.timestamp_local,baseline_kW=b['p'].sum(axis=0),controlled_kW=r['p'].sum(axis=0),reduction_kW=(b['p']-r['p']).sum(axis=0))).to_csv(case/'aggregate.csv',index=False)
 net=r['network'];pd.DataFrame(dict(bus_id=np.repeat(np.arange(1,34),24),time_index=np.tile(np.arange(24),33),voltage_pu=net['voltage_pu'].ravel(),P_kW=net['node_P_kW'].ravel(),Q_kvar=net['node_Q_kvar'].ravel())).to_csv(case/'network_buses.csv',index=False)
 pd.DataFrame(dict(from_bus=np.repeat(d.branches.from_bus,24),to_bus=np.repeat(d.branches.to_bus,24),time_index=np.tile(np.arange(24),32),P_kW=net['branch_P_kW'].ravel(),Q_kvar=net['branch_Q_kvar'].ravel(),loading_percent=net['branch_loading_percent'].ravel())).to_csv(case/'network_branches.csv',index=False)
 np.savez_compressed(case/'solution.npz',p=r['p'],ta=r['ta'],tm=r['tm'],setpoint=r['setpoint'],qth=r['qth'],reduction=red,gamma=w,**{'network_'+k:v for k,v in net.items()})
 active=[];duals={}
 for name2,c in m.constraint_refs.items():
  if isinstance(c,cp.constraints.second_order.SOC):
   dv=c.dual_value;slack=np.asarray(c.args[0].value)-np.linalg.norm(c.args[1].value,axis=0);dual=np.asarray(dv[0]).ravel()
   for k,v in enumerate(dv):duals[name2+'_'+str(k)]=v
  else:
   dual=np.asarray(c.dual_value);duals[name2]=dual
   if isinstance(c,cp.constraints.zero.Equality):continue
   slack=-np.asarray(c.expr.value)
  record=dict(constraint=name2,active_count=int((slack<=1e-5).sum()),positive_dual_count=int((dual>1e-6).sum()),minimum_slack=float(slack.min()),maximum_dual=float(dual.max()))
  if name2 in ['power_lower','power_upper','setpoint_lower','setpoint_upper','air_lower','air_upper','terminal_lower','terminal_upper']:
   for label in PREF:
    keep=assignment.preference.to_numpy()==label;record[label+'_active']=int((slack[keep]<=1e-5).sum())
  active.append(record)
 pd.DataFrame(active).to_csv(case/'active_constraints.csv',index=False);np.savez_compressed(case/'duals.npz',**duals)
 write(case/'validation.json',check);write(case/'summary.json',info)
 if name=='S0':
  accepted=json.loads((ROOT/'results/v3_validation_dual_20261120/tables/default_summary.json').read_text());old=np.load(ROOT/'results/v3_validation_dual_20261120/tables/default_checkpoint.npz')
  audit=dict(objective_difference_USD=info['objective_USD_equivalent']-accepted['objective_USD_equivalent'],power_max_difference_kW=float(abs(r['p']-old['p']).max()),air_max_difference_C=float(abs(r['ta']-old['ta']).max()))
  assert abs(audit['objective_difference_USD'])<1e-4 and audit['power_max_difference_kW']<1e-3 and audit['air_max_difference_C']<1e-4,audit
  write(OUT/'S0_reference_check.json',audit)
 print('Done '+name+' '+json.dumps({k:info[k] for k in ['solver_status','objective_USD_equivalent','compensation_USD','mean_abs_air_deviation_F','wall_time_s']}),flush=True)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--case');args=parser.parse_args()
 assert git('branch','--show-current')=='research/individual-comfort-preferences'
 assert git('rev-parse','main')=='76383530536c99ef2764a19f1ca60def818ca8fb'
 if args.case:return solve(args.case)
 OUT.mkdir(parents=True,exist_ok=True);before=hashes();d,b,e=inputs();cases=assignments(d)
 write(OUT/'input_identity.json',dict(source='Phase 1 frozen input snapshot; loaded without src.prepare.load or src.baseline.simulate',hashes=before,baseline_HVAC_kWh=b['E_base_kWh'],main_commit=git('rev-parse','main'),phase1_commit='479b1e4'))
 # Independent full models in separate processes; at most three run simultaneously.
 def worker(name):
  cmd=[sys.executable,'-X','utf8','-B',str(Path(__file__).resolve()),'--case',name]
  process=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  (OUT/(name+'_execution.log')).write_text(process.stdout+process.stderr,encoding='utf-8');print(process.stdout,flush=True)
  if process.returncode:raise RuntimeError(name+' failed: '+process.stderr)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs={pool.submit(worker,name):name for name in dict.fromkeys(cases.values())}
  for job in concurrent.futures.as_completed(jobs):job.result()
 assert hashes()==before and git('rev-parse','main')=='76383530536c99ef2764a19f1ca60def818ca8fb'
 write(OUT/'preservation.json',dict(inputs_byte_identical=True,main_unchanged=True,frontend_unchanged=not bool(git('diff','main','--','platform')),cases=cases))
 print('All five full solves completed; frozen inputs and main preserved.',flush=True)
if __name__=='__main__':main()
