"""Phase 3 local full-model sensitivity; frozen S1 assignments, unchanged production code."""
from pathlib import Path
import os,sys,json,subprocess,hashlib,argparse,concurrent.futures,copy
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/temperature_preference_sensitivity';P2=ROOT/'results/population_comfort_preferences'
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import population_comfort_experiment as p2
TMP=ROOT/'work/temperature_sensitivity/tmp';TMP.mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(TMP);os.environ['MPLCONFIGDIR']=str(ROOT/'work/temperature_sensitivity/mpl')
import numpy as np
import pandas as pd
from src.baseline import simulate
from src.optimization import VPPProblem
from src.results import validate
BASE_INPUTS=p2.inputs
read=p2.read;write=p2.write;git=p2.git

def f(c):return c*1.8+32
def c(fa):return (fa-32)/1.8

def design():
 d,b,e=BASE_INPUTS();a=read(P2/'S1_assignment.csv');normal=f(d.houses.loc[0,'T_normal_C']);personal=read(P2/'H001_choice_comparison.csv').set_index('preference')
 cfmin=float(personal.loc['Comfort First','min_air_F']);balancedmin=float(personal.loc['Balanced','min_air_F']);grid=[64.4,balancedmin+.1,normal-.3]
 selected={'A':'H001'}
 for typ in ['B','C']:
  ix=a.index[(a.archetype==typ)&(a.preference=='Comfort First')];allh=d.houses[d.houses.archetype==typ];cols=['R_ao_K_per_kW','C_m_kWh_per_K']
  score=(((d.houses.loc[ix,cols]-allh[cols].median())/allh[cols].std())**2).sum(axis=1)
  selected[typ]=str(d.houses.loc[score.idxmin(),'house_id'])
 specs=[]
 def add(name,experiment,house='H001',m=4,low=64.4,high=72.5,pref=None,source=None,level=''):
  j=int(d.houses.index[d.houses.house_id==house][0]);norm=f(d.houses.loc[j,'T_normal_C'])
  assert low<=(norm if pref is None else pref)<=high
  spec=dict(name=name,experiment=experiment,house_id=house,archetype=d.houses.loc[j,'archetype'],multiplier=m,minimum_F=low,maximum_F=high,preferred_F=norm if pref is None else pref,preferred_changed=pref is not None and abs(pref-norm)>1e-10,source=source,level=level)
  specs.append(spec);return spec
 add('reference','reference',source='S1')
 for temp in [67.5,69.3,70.]:add('A_'+str(temp).replace('.','p'),'A',pref=temp)
 for mi in [.25,1,4]:
  source={.25:'H001_Rewards_First',1:'H001_Balanced',4:'S1'}[mi]
  for level,lo in zip(['permissive','moderate','narrow'],grid):
   add('D_m'+str(mi).replace('.','p')+'_'+level,'D',m=mi,low=lo,source=source if level=='permissive' else None,level=level)
 for sign in [-1,1]:add('B_threshold_'+('below' if sign<0 else 'above'),'B',low=cfmin+sign*.1)
 for upper in [normal,70.]:add('C_'+str(round(upper,6)).replace('.','p'),'C',high=upper)
 for typ in ['B','C']:
  hid=selected[typ];j=int(d.houses.index[d.houses.house_id==hid][0]);pref=f(d.houses.loc[j,'T_normal_C'])
  add('ABC_'+typ+'_reference','ABC_reference',house=hid,source='S1')
  add('ABC_'+typ+'_normal_plus1','ABC_A',house=hid,pref=pref+1)
  add('ABC_'+typ+'_rewards_permissive','ABC_D',house=hid,m=.25,level='permissive')
  add('ABC_'+typ+'_rewards_narrow','ABC_D',house=hid,m=.25,low=pref-.3,level='narrow')
 write(OUT/'design.json',dict(specs=specs,representatives=selected,grid_minimum_F=grid,H001_lower_transition_F=cfmin,seed=20261120,assignment_source='results/population_comfort_preferences/S1_assignment.csv',selection='A uses H001; B/C are existing Comfort First homes nearest their archetype median Rao/Cm after standardization. No outcome-based selection.',new_solves=sum(x['source'] is None for x in specs),prior_full_solutions_reused=sum(x['source'] is not None for x in specs)))
 return specs

def prepare(spec,folder):
 d,b,e=BASE_INPUTS();original=copy.deepcopy(b);houses=d.houses.copy(deep=True);j=int(d.houses.index[d.houses.house_id==spec['house_id']][0]);keep=np.arange(180)!=j
 assignment=read(P2/'S1_assignment.csv');assignment.loc[j,'multiplier']=spec['multiplier'];assignment.loc[j,'preference']=p2.PREF[[4,1,.25].index(spec['multiplier'])]
 assert assignment.drop(j).equals(read(P2/'S1_assignment.csv').drop(j))
 d.houses.loc[j,['comfort_min_C','comfort_max_C']]=[c(spec['minimum_F']),c(spec['maximum_F'])]
 audit={'preferred_changed':spec['preferred_changed'],'baseline_recomputed':False,'other_179_assignment_unchanged':True}
 if spec['preferred_changed']:
  target=c(spec['preferred_F']);d.houses.loc[j,['T_normal_C','T_a0_C','T_m0_C']]=target
  # Exact existing src.prepare feedforward update. Frozen RC matrices and equipment remain untouched.
  ra=float(d.houses.loc[j,'R_ao_K_per_kW']);bias=((target-d.hp['outdoor_temp_C'][j])/ra-d.hp['Q_int_kWth'][j]-d.hp['Q_sol_kWth'][j])/d.hp['COP'][j]
  den=1+.5*d.hp['k_inst_kW_per_K'][j]*d.Bd[j,0]*d.hp['COP'][j]
  d.hp['P_bias_kW'][j]=bias;d.hp['P_bias_eff_kW'][j]=bias/den
  d.input_dir=folder/'baseline_inputs';d.input_dir.mkdir(parents=True,exist_ok=True);d.zoh_residual=json.loads((p2.FIX/'data/processed/heterogeneous/baseline_summary.json').read_text())['zoh_identity_residual']
  b=simulate(d);audit['baseline_recomputed']=True
  audit['other_179_baseline_power_max_change_kW']=float(abs(b['p'][keep]-original['p'][keep]).max());audit['other_179_baseline_state_max_change_C']=float(max(abs(b['ta'][keep]-original['ta'][keep]).max(),abs(b['tm'][keep]-original['tm'][keep]).max()))
  identity=original['E_base_kWh']-.25*original['p'][j].sum()+.25*b['p'][j].sum();audit['portfolio_baseline_identity_error_kWh']=abs(b['E_base_kWh']-identity)
  refP=d.buses.base_P_kW.to_numpy()[:,None]*d.scaling.normalized_lambda.to_numpy();refQ=d.buses.base_Q_kvar.to_numpy()[:,None]*d.scaling.normalized_lambda.to_numpy()
  audit['background_P_identity_error_kW']=float(abs(b['bgP']+d.H@b['p']-refP).max());audit['background_Q_identity_error_kvar']=float(abs(b['bgQ']+np.tan(np.arccos(.98))*d.H@b['p']-refQ).max())
  audit['background_change_outside_selected_bus_kW']=float(abs((b['bgP']-original['bgP'])[np.arange(33)!=int(d.houses.loc[j,'bus_id'])-1]).max())
  delta=target-houses.loc[j,'T_normal_C'];audit['baseline_air_translation_max_error_C']=float(abs(b['ta'][j]-original['ta'][j]-delta).max());audit['baseline_power_slope_identity_max_kW']=float(abs(b['p'][j]-original['p'][j]-delta/(ra*d.hp['COP'][j])).max())
  assert max(v for k,v in audit.items() if isinstance(v,float))<1e-9,audit
 else:
  assert all(np.array_equal(b[k],original[k]) for k in ['p','ta','tm','bgP','bgQ','setpoint','qth']);audit['baseline_arrays_exactly_unchanged']=True
 physical=[k for k in houses if k not in ['T_normal_C','T_a0_C','T_m0_C','comfort_min_C','comfort_max_C']]
 assert d.houses[physical].equals(houses[physical]);assert d.houses.loc[keep].equals(houses.loc[keep]);audit['physical_parameters_unchanged']=True
 d.root=OUT
 return d,b,e,assignment,j,audit

def worker(spec):
 folder=OUT/spec['name'];folder.mkdir(parents=True,exist_ok=True)
 try:d,b,e,assignment,j,audit=prepare(spec,folder)
 except Exception as exc:
  write(folder/'failure.json',dict(stage='baseline_preparation',error=str(exc),constraints_relaxed=False));raise
 assignment[['house_id','archetype','bus_id','preference','multiplier']].to_csv(OUT/(spec['name']+'_assignment.csv'),index=False);d.houses.to_csv(folder/'houses.csv',index=False)
 np.savez_compressed(folder/'baseline.npz',**{k:v for k,v in b.items() if isinstance(v,np.ndarray)})
 write(folder/'baseline_audit.json',audit)
 if spec['source'] is not None:
  write(folder/'source.json',dict(prior_full_solution=str((P2/spec['source']).relative_to(ROOT)),reused=True));return
 captured={}
 class ResearchProblem(VPPProblem):
  def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);captured['model']=self
  def solve(self,*args,**kwargs):
   info,result=super().solve(*args,**kwargs)
   if result is None:write(folder/'summary.json',info)
   return info,result
 p2.OUT=OUT;p2.inputs=lambda:(d,b,e);p2.VPPProblem=ResearchProblem
 try:p2.solve(spec['name'])
 except AssertionError:
  if (folder/'summary.json').exists():
   status=json.loads((folder/'summary.json').read_text()).get('solver_status','')
   if status in ['infeasible','infeasible_inaccurate','unbounded','unbounded_inaccurate']:
    write(folder/'failure.json',dict(stage='optimization',solver_status=status,constraints_relaxed=False));return
  raise
 m=captured['model'];lo=np.asarray(m.constraint_refs['air_lower'].dual_value)[j]/1.8;hi=np.asarray(m.constraint_refs['air_upper'].dual_value)[j]/1.8
 ta=np.load(folder/'solution.npz')['ta'][j,1:]*1.8+32
 pd.DataFrame(dict(time_index=np.arange(24),timestamp_local=d.weather.timestamp_local,lower_slack_F=ta-spec['minimum_F'],upper_slack_F=spec['maximum_F']-ta,lower_dual_USD_per_F=lo,upper_dual_USD_per_F=hi)).to_csv(folder/'selected_bound_duals.csv',index=False)


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--case');args=parser.parse_args()
 assert git('branch','--show-current')=='research/individual-comfort-preferences';assert git('rev-parse','main')=='76383530536c99ef2764a19f1ca60def818ca8fb'
 OUT.mkdir(parents=True,exist_ok=True)
 if args.case:
  spec=next(x for x in json.loads((OUT/'design.json').read_text())['specs'] if x['name']==args.case);return worker(spec)
 before=p2.hashes();assignment_hash=hashlib.sha256((P2/'S1_assignment.csv').read_bytes()).hexdigest();specs=design()
 write(OUT/'input_identity.json',dict(frozen_input_hashes=before,S1_assignment_sha256=assignment_hash,phase2_commit='46fea83',main_commit=git('rev-parse','main')))
 # Reused prior solutions are linked rather than duplicated. Each new solve has its own full model.
 for spec in specs:
  if spec['source'] is not None:worker(spec)
 def launch(spec):
  proc=subprocess.run([sys.executable,'-X','utf8','-B',str(Path(__file__).resolve()),'--case',spec['name']],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  (OUT/(spec['name']+'_execution.log')).write_text(proc.stdout+proc.stderr,encoding='utf-8');print(proc.stdout,flush=True)
  if proc.returncode:raise RuntimeError(spec['name']+': '+proc.stderr)
  print('Completed '+spec['name'],flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  jobs={pool.submit(launch,s):s['name'] for s in specs if s['source'] is None}
  for job in concurrent.futures.as_completed(jobs):job.result()
 assert p2.hashes()==before and hashlib.sha256((P2/'S1_assignment.csv').read_bytes()).hexdigest()==assignment_hash
 assert git('rev-parse','main')=='76383530536c99ef2764a19f1ca60def818ca8fb';assert not git('diff','main','--','src','platform','config','data','README.md')
 write(OUT/'preservation.json',dict(frozen_inputs_unchanged=True,S1_assignment_unchanged=True,main_unchanged=True,production_files_unchanged=True,new_solves=sum(s['source'] is None for s in specs)))
 print('Phase 3 solves complete; no original inputs, frontend or main changes.',flush=True)
if __name__=='__main__':main()
