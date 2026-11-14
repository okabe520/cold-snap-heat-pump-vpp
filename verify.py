"""Independent checks of saved solutions; no optimization and no data downloads."""
from pathlib import Path
import os,sys,json
ROOT=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'work/tmp');os.environ['MPLCONFIGDIR']=str(ROOT/'work/mpl')
import numpy as np
import pandas as pd
from scipy.linalg import expm
from src.prepare import load,write_json
from src.baseline import simulate
from src.feeder_model import evaluate
from src.results import validate

def main():
 rows=[];cache={}
 for homogeneous in [False,True]:
  d=load(ROOT,homogeneous);b=simulate(d);original=pd.read_csv(ROOT/'data/v1_reference/houses_180.csv')
  assert d.houses[['house_id','archetype','bus_id']].equals(original[['house_id','archetype','bus_id']])
  for col in ['R_am_K_per_kW','C_a_kWh_per_K','P_max_reference_kW']:assert np.max(abs(d.houses[col]-original[col]))<1e-12
  perf=pd.read_csv(ROOT/'data/v1_reference/hp_performance.csv')
  for key in ['COP','P_max_kW','Q_max_kWth','Q_int_kWth','Q_sol_kWth','k_inst_kW_per_K','outdoor_temp_C']:
   expected=np.array([perf[perf.archetype==k].sort_values('time_index')[key].to_numpy() for k in original.archetype]);assert np.max(abs(d.hp[key]-expected))<1e-12,key
  mats=json.loads((d.input_dir/'building_matrices.json').read_text())
  for i,h in d.houses.iterrows():
   mm=mats[h.house_id];ac=np.array(mm['A_c']);bc=np.array(mm['B_c']);ec=np.array(mm['E_c']);aug=np.zeros((6,6));aug[:2,:2]=ac;aug[:2,2:]=np.column_stack([bc,ec]);disc=expm(.25*aug);assert np.max(abs(d.Ad[i]-disc[:2,:2]))<1e-13
  check=validate(d,b,b,0);assert check['validation_pass'],check
  cache[homogeneous]=(d,b)
 for path in sorted((ROOT/'results/tables').glob('*/summary.json')):
  info=json.loads(path.read_text());d,b=cache[info['homogeneous']];a=np.load(path.parent/'solution_arrays.npz');r={k:a[k] for k in a.files};r['network']=evaluate(d,r['p'],b['bgP'],b['bgQ']);val=validate(d,b,r,info['required_kWh'])
  red=.25*(b['p']-r['p']).sum(axis=1);pos=np.maximum(red,0);cost=float((.5*pos+.5*info['beta']*pos**2).sum());comfort=float(.25*np.sum((r['ta'][:,1:]-b['ta'][:,1:])**2));cap=max(0,float((r['p'].sum(axis=0)-b['p'].sum(axis=0)).max())) if info['aggregate_cap'] else 0
  assert info['solver_status']=='optimal',(path,info['solver_status']);assert val['validation_pass'],(path,val);assert cap<1e-5
  assert abs(cost-info['compensation_USD'])<1e-7;assert abs(comfort-info['comfort_metric_C2_h'])<1e-7;assert abs(cost+info['gamma']*comfort-info['objective_USD_equivalent'])<1e-6
  assert r['p'].shape==(180,24) and r['ta'].shape==(180,25)
  assert len(pd.read_csv(path.parent/'household_controls.csv'))==4320
  assert len(pd.read_csv(path.parent/'household_states.csv'))==4500
  assert len(pd.read_csv(path.parent/'node_voltages.csv'))==792
  assert len(pd.read_csv(path.parent/'branch_flows.csv'))==768
  rows.append(dict(scenario=info['scenario'],**val,aggregate_cap_max_violation_kW=cap,cost_reconstruction_abs_USD=abs(cost-info['compensation_USD'])))
 assert len(rows)==12,'Expected nine grid scenarios including main plus three focused comparisons'
 pd.DataFrame(rows).to_csv(ROOT/'results/tables/validation_summary.csv',index=False)
 print(f'PASS: {len(rows)} optimal scenarios, stored controls/states, physical equations, aggregate caps, network and cost checks; fixed V1 mapping/equipment preserved.')

if __name__=='__main__':main()
