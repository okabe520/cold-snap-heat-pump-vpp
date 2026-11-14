"""Invoke the accepted model without editing it. All writes target a separate run."""
from pathlib import Path
import sys,os,json,shutil,argparse,traceback,time
ROOT=Path(__file__).resolve().parent;MODEL=ROOT.parent;sys.dont_write_bytecode=True
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'work/tmp');os.environ['MPLCONFIGDIR']=str(ROOT/'work/mpl')
sys.path.insert(0,str(MODEL))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--job',required=True);ap.add_argument('--case',required=True);args=ap.parse_args();work=ROOT/'work/runs'/args.job;work.mkdir(parents=True,exist_ok=True);status=work/'job.json';began=time.time()
 def update(state,phase,**fields):
  obj={'id':args.job,'scenario':args.case,'state':state,'phase':phase,'started_at':began,**fields};tmp=work/'job.tmp';tmp.write_text(json.dumps(obj),encoding='utf-8');tmp.replace(status)
 try:
  update('running','Preparing inputs')
  profile=json.loads((MODEL/'results/tables'/args.case/'summary.json').read_text());shutil.copytree(MODEL/'config',work/'config',dirs_exist_ok=True);shutil.copytree(MODEL/'data',work/'data',dirs_exist_ok=True)
  from src.prepare import load
  from src.baseline import simulate
  from src.optimization import VPPProblem
  from src.results import validate,save
  d=load(work,homogeneous=profile['homogeneous']);base=simulate(d);update('running','Solving · 180 households')
  problem=VPPProblem(d,base,cap=profile['aggregate_cap'],network=True);info,result=problem.solve(profile['beta'],profile['gamma'])
  if result is None:raise RuntimeError('Solver status: '+info['solver_status'])
  update('running','Checking solution');info.update(validate(d,base,result,info['required_kWh']));excess=max(0,info['maximum_aggregate_excess_kW']) if profile['aggregate_cap'] else 0
  if not info['validation_pass'] or excess>1e-5:raise RuntimeError('Solution validation failed')
  case='run_'+args.job;info.update(scenario=case,source_scenario=args.case,aggregate_cap_max_violation_kW=excess,solution_method='full_180_house_network_conic_solve',objective_reconstruction_abs_USD=abs(info['objective_USD_equivalent']-info['compensation_USD']-info['weighted_comfort_USD_equivalent']))
  save(d,base,case,result,info);update('done','Complete',result_id=case,solver_status=info['solver_status'],elapsed_s=time.time()-began)
 except Exception as e:update('failed','Stopped',error=str(e));traceback.print_exc();sys.exit(1)

if __name__=='__main__':main()
