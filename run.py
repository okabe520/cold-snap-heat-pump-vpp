"""Offline reproducer. All generated files and library caches stay on this project drive."""
from pathlib import Path
import os,sys
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
for key,sub in [('TEMP','tmp'),('TMP','tmp'),('MPLCONFIGDIR','mpl')]:
 (ROOT/'work'/sub).mkdir(parents=True,exist_ok=True);os.environ[key]=str(ROOT/'work'/sub)
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import argparse,json
import numpy as np
import pandas as pd
from src.prepare import load,write_json
from src.baseline import simulate
from src.optimization import VPPProblem
from src.results import validate,save

def run_case(d,b,name,beta,gamma,cap=True,full=False,force=False):
 dest=ROOT/'results/tables'/name
 if (dest/'summary.json').exists() and not force:return json.loads((dest/'summary.json').read_text())
 print('Solving',name,'beta',beta,'gamma',gamma,'full network',full,flush=True)
 model=VPPProblem(d,b,cap=cap,network=full);info,r=model.solve(beta,gamma)
 if r is not None and not full:
  net=r['network'];feasible=net['voltage_pu'].min()>=.9-1e-7 and net['voltage_pu'].max()<=1.05+1e-7 and net['branch_loading_percent'].max()<=100+1e-5
  if feasible:info['solution_method']='network_relaxation_optimum_certified_feasible_in_full_model'
  else:
   relaxed_time=info['wall_time_s'];model=VPPProblem(d,b,cap=cap,network=True);info,r=model.solve(beta,gamma);info['wall_time_s']+=relaxed_time;info['solution_method']='full_network_fallback'
 else:info['solution_method']='full_180_house_network_conic_solve'
 info['scenario']=name
 if r is not None:
  info.update(validate(d,b,r,info['required_kWh']))
  info['aggregate_cap_max_violation_kW']=float(max(0,info['maximum_aggregate_excess_kW'])) if cap else 0.
  if cap and info['aggregate_cap_max_violation_kW']>1e-5:info['validation_pass']=False
  info['objective_reconstruction_abs_USD']=float(abs(info['objective_USD_equivalent']-info['compensation_USD']-info['weighted_comfort_USD_equivalent']))
  save(d,b,name,r,info)
 else:dest.mkdir(parents=True,exist_ok=True);write_json(dest/'summary.json',info)
 print(name,info['solver_status'],'objective',info.get('objective_USD_equivalent'),'seconds',info['wall_time_s'],'validation',info.get('validation_pass'),flush=True)
 return info

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['main','all','report'],default='all');ap.add_argument('--force',action='store_true');args=ap.parse_args()
 d=load(ROOT);b=simulate(d);ref=.05*b['E_base_kWh']/180;beta=.5/ref;gamma=(.5*ref+.5*beta*ref**2)/2
 econ=dict(c0_USD_per_kWh=.5,reference_marginal_USD_per_kWh=1.,reference_reduction_kWh=ref,beta_USD_per_kWh2=beta,gamma_USD_per_C2h=gamma,comfort_reference_C2h=2.,random_seed=20261114,beta_multipliers=[.5,1,2],gamma_multipliers=[.5,1,2])
 write_json(ROOT/'config/economic_parameters.json',econ)
 cfg=d.cfg.copy()
 for key in ['T_ref_C','T_a0_C','T_m0_C','c_DR']:
  if key in cfg:cfg['V1_reference_'+key]=cfg.pop(key)
 cfg.update(version=2,gamma=gamma,beta=beta,c0=.5,normal_temperature_method='household_T_normal_C',initial_state_method='Ta0=Tm0=T_normal_C',aggregate_power_cap=True,random_seed=20261114)
 write_json(ROOT/'config/scenarios.json',cfg)
 pd.DataFrame([dict(reduction_kWh=r,marginal_USD_per_kWh=.5+beta*r,total_USD=.5*r+.5*beta*r*r) for r in [0,.5*ref,ref,2*ref,3*ref]]).to_csv(ROOT/'results/tables/compensation_reference.csv',index=False)
 if args.mode!='report':
  run_case(d,b,'main_5pct',beta,gamma,full=True,force=args.force)
  if args.mode=='all':
   for bm in [.5,1,2]:
    for gm in [.5,1,2]:
     if bm==gm==1:continue
     run_case(d,b,f'grid_b{bm:g}_g{gm:g}',bm*beta,gm*gamma,force=args.force)
   run_case(d,b,'comparison_linear',0,gamma,force=args.force)
   run_case(d,b,'comparison_no_cap',beta,gamma,cap=False,force=args.force)
   dh=load(ROOT,homogeneous=True);bh=simulate(dh);run_case(dh,bh,'comparison_homogeneous',beta,gamma,force=args.force)
 summaries=[json.loads(p.read_text()) for p in sorted((ROOT/'results/tables').glob('*/summary.json'))];pd.DataFrame(summaries).to_csv(ROOT/'results/tables/scenario_summary.csv',index=False)
 if args.mode in ['all','report']:
  from src.reporting import build
  build(ROOT)

if __name__=='__main__':main()
