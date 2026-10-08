"""Offline reproduction of frozen experiments, with numeric regression gates.

No new scenarios, tuning, weather downloads, or changes to reference outputs.
Generated comparison evidence is isolated in .reproduction/.
"""
from pathlib import Path
import argparse,csv,json,sys,hashlib,subprocess,gzip
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
from midterm_support import load_current
from dummy_adapter import temperature_weather
from dynamic_runner import execute_house
from dynamic_optimizer import optimize_trajectory,ObjectiveConfiguration
from dynamic_rollout import rollout
from dynamic_contract import WeatherForecast
from house_model import DummyState
settings,inputs,houses,_,h0weather=load_current(ROOT)
OUT=ROOT/'.reproduction';OUT.mkdir(exist_ok=True)
TOL=1e-6
evidence={'absolute_tolerance':TOL,'checks':{},'maximum_absolute_difference':0.}
def read(name):
 with (ROOT/'research'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check(actual,expected,label,tol=TOL):
 error=abs(float(actual)-float(expected))
 evidence['maximum_absolute_difference']=max(evidence['maximum_absolute_difference'],error)
 if not np.isfinite(error) or error>tol:raise AssertionError(f'{label}: difference={error:.12g}; frozen={expected}, reproduced={actual}')
def arrays(rows,c,strategy,h):
 records=sorted([r for r in rows if r['record_type']=='executed_interval' and r.get('scenario')==c and r['strategy']==strategy and r['house_id']==h],key=lambda r:int(r['step']))
 return records,np.array([float(records[0]['indoor_start_c'])]+[float(r['indoor_end_c']) for r in records]),np.array([float(r['heating_power_kw']) for r in records]),np.array([float(r['Tref_c']) for r in records])
def metrics(trajectories,bg):
 hp=np.zeros(24);tin=np.zeros(25);mse=0.;peak=0.
 for h in houses:
  t,p,u=trajectories[h.house_id];hp+=h.population_weight*p;tin+=h.population_weight*t
  mse+=h.population_weight*np.mean((t[1:]-21)**2);peak+=.4*h.population_weight*max(p)/h.p_ref_kw
 return dict(portfolio_peak_kw_per_house=max(hp+bg),heating_peak_kw_per_house=max(hp),rms_c=np.sqrt(mse),end_temperature_c=tin[-1],heating_energy_kwh_per_house=sum(hp)*.25,portfolio_energy_kwh_per_house=sum(hp+bg)*.25,peak_component=peak,comfort_component=.6*mse,j_eval=peak+.6*mse)
def timing():
 rows=read('COLD_MINIMUM_TIMING_SWEEP.csv');wx=read('WEATHER_PHASE_SWEEP.csv')
 for c in ['H0','H3','H4','H5','H7','H8','H9']:
  w=sorted([r for r in wx if r['scenario']==c],key=lambda r:int(r['step']));assert len(w)==48
  forecast=temperature_weather([float(r['Tout_C']) for r in w],.25)
  for label,strategy in [('Fixed','Fixed'),('Simple','Simple'),('Rolling MPC','MPC')]:
   print(f'Reproduce {c} / {label}',flush=True);tr={}
   for h in houses:
    ex=execute_house(h,strategy,forecast,alpha=.4,setback_c=.485)
    a=ex.trajectory;tr[h.house_id]=(a.indoor_temperature,a.heating_electric_power,a.controls[:,0])
    records,t,p,u=arrays(rows,c,label,h.house_id)
    assert len(records)==24
    for name,new,old in [('Tin',a.indoor_temperature,t),('power',a.heating_electric_power,p),('control',a.controls[:,0],u)]:
     for k,(v,ref) in enumerate(zip(new,old)):check(v,ref,f'{c}/{label}/{h.house_id}/{name}/{k}')
   saved=next(r for r in rows if r['record_type']=='summary' and r['scenario']==c and r['strategy']==label)
   for k,v in metrics(tr,np.array([float(r['background_kw_per_house']) for r in w[:24]])).items():check(v,saved[k],f'{c}/{label}/{k}')
 evidence['checks']['timing']='PASS: 21 strategies, all 2016 executed intervals and nine summary metrics each'
def fairness():
 audit=read('PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv');assert len(audit)==96
 for h in houses:
  plans=np.load(ROOT/'data/h0_predictions'/h.house_id/'predictions.npz')
  objectives=json.loads((ROOT/'data/h0_predictions'/h.house_id/'objectives.json').read_text())
  for k in range(24):
   row=next(r for r in audit if r['house_id']==h.house_id and int(r['cycle_index'])==k)
   forecast=temperature_weather(plans['weather_c'][k],.25);state=DummyState(float(plans['indoor_c'][k,0]))
   simple=rollout(h.predictive_factory(),state,np.full((24,1),20.515),forecast,h.control_config, (20.,22.))
   mpc=rollout(h.predictive_factory(),state,plans['controls'][k],forecast,h.control_config,(20.,22.))
   for arr,ref in [(mpc.indoor_temperature,plans['indoor_c'][k]),(mpc.heating_electric_power,plans['power_kw'][k])]:
    for v,r in zip(arr,ref):check(v,r,'saved H0 plan replay')
   sj=.4*max(simple.heating_electric_power)/h.p_ref_kw+.6*np.mean((simple.indoor_temperature[1:]-21)**2)
   mj=.4*objectives[k]['peak_bound_kw']/h.p_ref_kw+.6*np.mean((mpc.indoor_temperature[1:]-21)**2)
   for key,v in [('j_simple_candidate',sj),('j_mpc_recomputed',mj),('objective_gap',mj-sj)]:check(v,row[key],f'candidate/{h.house_id}/{k}/{key}')
   assert min(simple.indoor_temperature)>=20-TOL and max(simple.indoor_temperature)<=22+TOL and mj<sj-float(row['objective_tolerance'])
 evidence['checks']['candidate_audit']='PASS: 96/96 feasible candidates and objective dominance; no claim of global optimality'
 rows=read('EVENT_ALIGNED_MPC_COMPARISON.csv');tr={};sweep=read('COLD_MINIMUM_TIMING_SWEEP.csv')
 for h in houses:
  print('Reproduce Event-Aligned / '+h.house_id,flush=True)
  model=h.predictive_factory();state=h.initial_state_provider.provide(model);t=[model.observe(state).indoor_temperature];p=[];u=[]
  for k in range(24):
   short=WeatherForecast(h0weather.intervals[k:24],.25)
   plan=optimize_trajectory(h.config,short,model,state,h.control_config,ObjectiveConfiguration(alpha=.4,p_ref_kw=h.p_ref_kw),rolling=True)
   output=model.step(state,h.control_config.decode(plan.simulation.controls[0]),short.intervals[0]);state=output.next_state
   row=next(r for r in rows if r['record_type']=='cycle' and r['house_id']==h.house_id and int(r['cycle_index'])==k)
   for key,v in [('first_action_c',plan.simulation.controls[0,0]),('indoor_start_c',t[-1]),('indoor_end_c',output.indoor_temperature),('heating_power_kw',output.heating_electric_power),('plan_j_recomputed',plan.objective)]:check(v,row[key],f'event/{h.house_id}/{k}/{key}')
   t.append(output.indoor_temperature);p.append(output.heating_electric_power);u.append(plan.simulation.controls[0,0])
  tr[h.house_id]=(np.array(t),np.array(p),np.array(u))
  _,rt,rp,ru=arrays(sweep,'H0','Rolling MPC',h.house_id)
  for k in [12,16,20,23]:
   probe=optimize_trajectory(h.config,WeatherForecast(h0weather.intervals[k:24],.25),h.predictive_factory(),DummyState(float(rt[k])),h.control_config,ObjectiveConfiguration(alpha=.4,p_ref_kw=h.p_ref_kw),rolling=True)
   row=next(r for r in rows if r['record_type']=='same_state_probe' and r['house_id']==h.house_id and int(r['cycle_index'])==k)
   check(probe.simulation.controls[0,0],row['first_action_c'],'same-state action');check(probe.objective,row['plan_j_recomputed'],'same-state J')
 bg=np.array([float(r['background_kw_per_house']) for r in read('WEATHER_PHASE_SWEEP.csv') if r['scenario']=='H0'][:24])
 saved=next(r for r in rows if r['record_type']=='summary' and r['strategy']=='Event-Aligned MPC')
 fields={'portfolio_peak_kw_per_house':'portfolio_peak_kw','heating_peak_kw_per_house':'heating_peak_kw','rms_c':'comfort_rms_c','end_temperature_c':'mean_end_c'}
 for k,v in metrics(tr,bg).items():
  target=fields.get(k,k)
  if target in saved and saved[target]!='':check(v,saved[target],'event summary/'+k)
 # Historical finite-horizon pure-peak benchmark, same unchanged optimizer options.
 old={}
 for h in houses:
  model=h.predictive_factory();plan=optimize_trajectory(h.config,WeatherForecast(h0weather.intervals[:24],.25),model,h.initial_state_provider.provide(model),h.control_config,ObjectiveConfiguration(alpha=None,p_ref_kw=h.p_ref_kw),rolling=False)
  fixture=np.load(ROOT/'data/old_finite'/('local_'+h.house_id+'.npz'))
  for arr,key in [(plan.simulation.controls,'smart_controls'),(plan.simulation.indoor_temperature,'smart_indoor_c'),(plan.simulation.heating_electric_power,'smart_power_kw')]:
   for v,r in zip(arr.ravel(),fixture[key].ravel()):check(v,r,'Old Finite/'+h.house_id+'/'+key)
  old[h.house_id]=(plan.simulation.indoor_temperature,plan.simulation.heating_electric_power,plan.simulation.controls[:,0])
 saved=next(r for r in rows if r['record_type']=='summary' and r['strategy']=='Old Finite')
 for k,v in metrics(old,bg).items():
  target=fields.get(k,k)
  if target in saved and saved[target]!='':check(v,saved[target],'old finite summary/'+k)
 evidence['checks']['event_aligned']='PASS: 96 shortened-horizon solves, 16 same-state probes, unified summary and Old Finite reference'
def comfort():
 subprocess.run([sys.executable,str(ROOT/'scripts/reproduce_comfort.py')],check=True)
 with (OUT/'comfort/COMFORT_MATCHED_TIMING_VALUE.csv').open(encoding='utf-8-sig',newline='') as f:new=list(csv.DictReader(f))
 old=read('COMFORT_MATCHED_TIMING_VALUE.csv');assert len(new)==len(old)==756
 compared=0
 for i,(a,b) in enumerate(zip(new,old)):
  for key,value in b.items():
   if key=='selection_sha256':continue # provenance JSON serialization changes with portable paths, never a result
   if value=='':assert a.get(key,'')=='',key;continue
   try:v=float(value)
   except ValueError:assert a[key]==value,(i,key,a[key],value)
   else:check(a[key],v,f'comfort/{i}/{key}');compared+=1
 evidence['checks']['comfort_matched']=f'PASS: all 756 records / {compared} numeric fields; selection by RMS only; provenance JSON digest excluded'
def data():
 from datetime import datetime,timedelta,timezone
 source_manifest=json.loads((ROOT/'data/source_cache/source_manifest.json').read_text())
 for name,entry in source_manifest.items():
  path=ROOT/'data/source_cache/raw'/name
  payload=path.read_bytes() if path.exists() else gzip.decompress(Path(str(path)+'.gz').read_bytes())
  assert hashlib.sha256(payload).hexdigest()==entry['sha256'],name
 raw=json.loads((ROOT/'data/source_cache/raw/eia_load.json').read_text(encoding='utf-8'))
 records=raw['response']['data'];assert len(records)==457
 assert all(r['respondent']=='ISNE' and r['respondent-name']=='ISO New England' and r['type']=='D' for r in records)
 scale=(3.7-.8)*1e9/(5.88e6*744);check(scale,.6628995684295225,'RECS scale',1e-12)
 est=timezone(timedelta(hours=-5));lookup={}
 for r in records:
  when=datetime.fromisoformat(r['period']).replace(tzinfo=timezone.utc).astimezone(est)-timedelta(hours=1)
  lookup[when]=float(r['value'])
 day=datetime(2026,1,25,tzinfo=est);mu=np.mean([lookup[day+timedelta(hours=h)] for h in range(24)]);check(mu,18212.125,'ISNE denominator',1e-12)
 weather=read('WEATHER_PHASE_SWEEP.csv')
 for r in weather:
  when=datetime.fromisoformat(r['absolute_timestamp_EST']).replace(minute=0,second=0,microsecond=0);mw=lookup[when]
  check(mw,r['regional_hourly_average_mw'],'raw EIA match',1e-12);check(mw/mu*scale,r['background_kw_per_house'],'background scaling',1e-12)
 fwx=read('FROZEN_WEATHER_TRAJECTORY.csv');assert len(fwx)==48
 for r,v in zip(fwx,inputs['temperature_c']):check(r['Tout_C'],v,'H0 weather',1e-12)
 # Verify cached NOAA source -> frozen final 15min midpoint inputs, without changing inputs.
 # Lossless archive storage adapter only; observations and interpolation are unchanged.
 with gzip.open(ROOT/'data/source_cache/raw/noaa_lcd_2026.csv.gz','rt',encoding='utf-8-sig',newline='') as f:noaa=list(csv.DictReader(f))
 observations=[]
 for r in noaa:
  if r.get('REPORT_TYPE','').strip()!='FM-15' or not r.get('DATE'):continue
  try:val=float(r['HourlyDryBulbTemperature']);tm=datetime.fromisoformat(r['DATE']).replace(tzinfo=est)
  except (ValueError,KeyError):continue
  observations.append((tm.timestamp(),val))
 observations=sorted(set(observations));times=np.array([x[0] for x in observations]);temps=np.array([x[1] for x in observations])
 for r in weather:
  midpoint=datetime.fromisoformat(r['midpoint_EST']).timestamp();check(np.interp(midpoint,times,temps),r['Tout_C'],'NOAA cached midpoint',1e-10)
 evidence['checks']['weather_and_background']='PASS: 48 H0 / 336 weather phases, raw ISNE values, NOAA midpoint interpolation and RECS formula; original timezone semantics remain assumptions'
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('component',choices=['all','data','fairness','timing','comfort']);args=parser.parse_args()
 funcs={'data':data,'fairness':fairness,'timing':timing,'comfort':comfort}
 for name,fn in funcs.items():
  if args.component in ('all',name):fn()
 evidence['all_passed']=True
 (OUT/(args.component+'_verification.json')).write_text(json.dumps(evidence,indent=2),encoding='utf-8')
 print(json.dumps(evidence,indent=2),flush=True)
if __name__=='__main__':main()
