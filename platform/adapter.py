"""Presentation data from each selected solve and its own input snapshot."""
from pathlib import Path
from functools import lru_cache
from datetime import datetime,timedelta
import csv,json,hashlib,re
import numpy as np

ROOT=Path(__file__).resolve().parent;MODEL=ROOT.parent
LABELS={'main_5pct':'V2 · Main','comparison_linear':'Linear compensation','comparison_homogeneous':'Homogeneous households','comparison_no_cap':'Without aggregate cap'}
def read_json(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def numeric(row):
 out={}
 for k,v in row.items():
  try:out[k]=float(v)
  except (ValueError,TypeError):out[k]=v
 return out

def equipment_curve(inputs):
 points=sorted([numeric(x) for x in rows(MODEL/'data/original/hp_source_test_points.csv')],key=lambda x:x['outdoor_temp_C'])
 types=[]
 for a in rows(inputs/'archetypes.csv'):
  scale=float(a['equipment_scale_factor'])
  p=[x['P_max_kW']*scale for x in points];q=[x['Q_max_kWth']*scale for x in points]
  types.append({'archetype':a['archetype'],'P_max_kW':p,'COP':[thermal/power for thermal,power in zip(q,p)]})
 return {'outdoor_C':[x['outdoor_temp_C'] for x in points],'types':types}

def comparison_group(model,info):
 """Match actual physical inputs, comfort limits and non-varied economics."""
 kind='homogeneous' if info['homogeneous'] else 'heterogeneous';inputs=model/'data/processed'/kind
 cfg=read_json(model/'config/scenarios.json');houses=[numeric(h) for h in rows(inputs/'houses_180.csv')]
 keys=['house_id','archetype','bus_id','T_normal_C','R_ao_K_per_kW','R_am_K_per_kW','C_a_kWh_per_K','C_m_kWh_per_K']
 normalized=[{**{k:h[k] for k in keys},'comfort_min_C':h.get('comfort_min_C',cfg['T_a_min_C']),'comfort_max_C':h.get('comfort_max_C',cfg['T_a_max_C']),'comfort_multiplier':h.get('comfort_multiplier',1)} for h in houses]
 physical={k:cfg[k] for k in ['dt_h','T_set_min_C','T_set_max_C','epsilon_a_C','PF','V_min_pu','V_max_pu','alpha']}
 digest=hashlib.sha256(json.dumps([normalized,physical,info['c0'],info.get('fixed_reward_USD',0),info['aggregate_cap'],info.get('network_in_solver',True)],sort_keys=True).encode())
 with np.load(inputs/'baseline.npz') as b:
  for k in sorted(b.files):digest.update(k.encode());digest.update(np.round(b[k],10).tobytes())
 for name in ['hp_performance.csv','branch_limits.csv','bus_loads_24.csv']:digest.update((inputs/name).read_bytes())
 return digest.hexdigest()[:20]

def catalog():
 e=read_json(MODEL/'config/emergency_parameters.json');out=[]
 for p in sorted((ROOT/'work/runs').glob('*/job.json')):
  job=read_json(p)
  if job.get('state')!='done':continue
  result=p.parent/'results/tables'/job['result_id']/'summary.json'
  if not result.exists():continue
  item=read_json(result)
  if item.get('solver_status')!='optimal' or item.get('c0')!=e['c0_USD_per_kWh'] or item.get('fixed_reward_USD',0)!=e['fixed_reward_USD']:continue
  if item.get('participation_model'):
   priority=item.get('customer',{}).get('priority')
   label={'comfort':'Comfort First','balanced':'Balanced','rewards':'Rewards First'}.get(priority,'Mixed preferences')
   customer=item.get('customer',{})
   if customer.get('minimum_C',18)>18+1e-8:label+=f" · {customer['minimum_C']*1.8+32:.1f}°F minimum"
  elif item.get('dual_analysis_case'):label={'default':'Default comfort','lower_preferred':'Lower preference','narrow_comfort':'Narrow comfort'}[item['dual_analysis_case']]
  elif item.get('customer'):label=f"My home · {item['customer']['preferred_C']*1.8+32:.1f}°F"
  elif item['beta']==0:label='Linear compensation'
  elif abs(item['gamma']-2*e['gamma_USD_per_C2h'])<1e-8:label='Comfort ×2'
  else:label='Winter emergency'
  item.update(id=job['result_id'],label=label,origin='local',comparison_group=comparison_group(p.parent,item));out.append(item)
 out.sort(key=lambda x:(not bool(x.get('participation_model')),x['id']!='run_priority0002',x['id']))
 return out

def paths(case):
 if not case.startswith('run_') and (case in LABELS or re.fullmatch(r'grid_[A-Za-z0-9_]+',case)):return MODEL,MODEL/'results/tables'/case
 if case.startswith('run_') and len(case)==16 and case[4:].isalnum():
  root=ROOT/'work/runs'/case[4:];out=root/'results/tables'/case
  if (out/'summary.json').is_file():return root,out
 raise ValueError('Scenario not found')

@lru_cache(maxsize=24)
def detail(case):
 model,out=paths(case);info=read_json(out/'summary.json');kind='homogeneous' if info['homogeneous'] else 'heterogeneous';inputs=model/'data/processed'/kind
 a=np.load(out/'solution_arrays.npz');b=np.load(inputs/'baseline.npz');hs=rows(out/'household_summary.csv');params={h['house_id']:numeric(h) for h in rows(inputs/'houses_180.csv')}
 houses=[{**params[h['house_id']],**numeric(h)} for h in hs];weather=[numeric(w) for w in rows(inputs/'weather_24.csv')];aggregate=[numeric(x) for x in rows(out/'aggregate_timeseries.csv')]
 cfg=read_json(model/'config/scenarios.json')
 for h in houses:
  h.setdefault('comfort_min_C',cfg['T_a_min_C']);h.setdefault('comfort_max_C',cfg['T_a_max_C'])
  h.setdefault('variable_compensation_USD',h['compensation_USD']);h.setdefault('fixed_participation_USD',info.get('fixed_reward_USD',0))
  h.setdefault('total_compensation_USD',h['variable_compensation_USD']+h['fixed_participation_USD'])
  h.setdefault('bill_savings_USD',info.get('retail_USD_per_kWh',0)*h['net_reduction_kWh']);h.setdefault('total_benefit_USD',h['total_compensation_USD']+h['bill_savings_USD'])
 perf=rows(inputs/'hp_performance.csv');perfmap={h['house_id']:[] for h in hs}
 for item in perf:perfmap[item['house_id']].append(numeric(item))
 for h in houses:
  first=perfmap[h['house_id']][0];h['Q_int_kWth']=first['Q_int_kWth'];h['k_inst_kW_per_K']=first['k_inst_kW_per_K']
 cop=[[x['COP'] for x in sorted(perfmap[h['house_id']],key=lambda x:x['time_index'])] for h in hs];pmax=[[x['P_max_kW'] for x in sorted(perfmap[h['house_id']],key=lambda x:x['time_index'])] for h in hs]
 nodes=[];nr=rows(out/'node_voltages.csv')
 for i in range(1,34):
  rr=sorted([numeric(x) for x in nr if int(x['bus_id'])==i],key=lambda x:x['time_index']);nodes.append({'id':i,'house_indices':[k for k,h in enumerate(houses) if int(h['bus_id'])==i],**{key:[x[key] for x in rr] for key in ['V_pu','P_kW','Q_kvar']}})
 limits=rows(inputs/'branch_limits.csv');br=rows(out/'branch_flows.csv');branches=[]
 for limit in limits:
  f,t=int(limit['from_bus']),int(limit['to_bus']);rr=sorted([numeric(x) for x in br if int(x['from_bus'])==f and int(x['to_bus'])==t],key=lambda x:x['time_index']);branches.append({**numeric(limit),'id':f'{f}-{t}',**{key:[x[key] for x in rr] for key in ['P_kW','Q_kvar','S_kVA','loading_percent']}})
 start=datetime.fromisoformat(str(aggregate[0]['timestamp_local']));times=[(start+timedelta(minutes=15*i)).isoformat() for i in range(25)]
 return {'heat_pump_curve':equipment_curve(inputs),'config':cfg,'archetypes':[numeric(x) for x in rows(inputs/'archetypes.csv')],'comparison_group':comparison_group(model,info),'customer':info.get('customer'),'id':case,'summary':info,'houses':houses,'time':{'intervals':times[:24],'states':times,'step_minutes':15},'aggregate':{key:[x[key] for x in aggregate] for key in ['P_base_kW','P_control_kW','interval_reduction_kWh','cumulative_reduction_kWh']},'weather':{'outdoor_C':[w['outdoor_temp_C'] for w in weather],'solar_W_m2':[w['GHI_W_m2'] for w in weather]},'arrays':{'power':a['p'].tolist(),'thermal':a['qth'].tolist(),'command_C':a['setpoint'].tolist(),'air_C':a['ta'].tolist(),'mass_C':a['tm'].tolist(),'baseline_power':b['p'].tolist(),'baseline_air_C':b['ta'].tolist(),'baseline_mass_C':b['tm'].tolist(),'COP':cop,'P_max_kW':pmax},'network':{'nodes':nodes,'branches':branches}}
