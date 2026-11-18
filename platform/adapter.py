"""Read-only presentation adapter for the unmodified V2 result files."""
from pathlib import Path
from functools import lru_cache
from datetime import datetime,timedelta
import csv,json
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

def catalog():
 econ=read_json(MODEL/'config/economic_parameters.json');out=[]
 for p in (MODEL/'results/tables').glob('*/summary.json'):
  item=read_json(p);name=p.parent.name;item['id']=name;item['label']=LABELS.get(name,f"β ×{item['beta']/econ['beta_USD_per_kWh2']:g} · γ ×{item['gamma']/econ['gamma_USD_per_C2h']:g}");item['origin']='saved';out.append(item)
 pointer=ROOT/'work/emergency_main.json'
 if pointer.exists():
  case=read_json(pointer)['result_id'];item=read_json(ROOT/'work/runs'/case[4:]/'results/tables'/case/'summary.json');item.update(id=case,label='Winter emergency',origin='local');out.append(item)
 out.sort(key=lambda s:(s['id']!='main_5pct',s['id'].startswith('comparison'),s['beta'],s['gamma']))
 return out

def paths(case):
 if not case.startswith('run_') and case in {x['id'] for x in catalog()}:return MODEL,MODEL/'results/tables'/case
 if case.startswith('run_') and len(case)==16 and case[4:].isalnum():
  root=ROOT/'work/runs'/case[4:];out=root/'results/tables'/case
  if (out/'summary.json').is_file():return root,out
 raise ValueError('Scenario not found')

@lru_cache(maxsize=24)
def detail(case):
 model,out=paths(case);info=read_json(out/'summary.json');kind='homogeneous' if info['homogeneous'] else 'heterogeneous';inputs=model/'data/processed'/kind
 a=np.load(out/'solution_arrays.npz');b=np.load(inputs/'baseline.npz');hs=rows(out/'household_summary.csv');params={h['house_id']:numeric(h) for h in rows(inputs/'houses_180.csv')}
 houses=[{**params[h['house_id']],**numeric(h)} for h in hs];weather=[numeric(w) for w in rows(inputs/'weather_24.csv')];aggregate=[numeric(x) for x in rows(out/'aggregate_timeseries.csv')]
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
 return {'customer':info.get('customer'),'id':case,'summary':info,'houses':houses,'time':{'intervals':times[:24],'states':times,'step_minutes':15},'aggregate':{key:[x[key] for x in aggregate] for key in ['P_base_kW','P_control_kW','interval_reduction_kWh','cumulative_reduction_kWh']},'weather':{'outdoor_C':[w['outdoor_temp_C'] for w in weather],'solar_W_m2':[w['GHI_W_m2'] for w in weather]},'arrays':{'power':a['p'].tolist(),'thermal':a['qth'].tolist(),'command_C':a['setpoint'].tolist(),'air_C':a['ta'].tolist(),'mass_C':a['tm'].tolist(),'baseline_power':b['p'].tolist(),'baseline_air_C':b['ta'].tolist(),'baseline_mass_C':b['tm'].tolist(),'COP':cop,'P_max_kW':pmax},'network':{'nodes':nodes,'branches':branches}}
