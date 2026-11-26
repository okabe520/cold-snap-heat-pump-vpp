"""Run the existing full 180-home/network engine in an isolated local workspace."""
from pathlib import Path
import sys,os,json,argparse,traceback,time
ROOT=Path(__file__).resolve().parent;MODEL=ROOT.parent;sys.dont_write_bytecode=True
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'work/tmp');os.environ['MPLCONFIGDIR']=str(ROOT/'work/mpl')
sys.path.insert(0,str(MODEL))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--job',required=True);ap.add_argument('--case',required=True);args=ap.parse_args()
    work=ROOT/'work/runs'/args.job;work.mkdir(parents=True,exist_ok=True);status=work/'job.json';began=time.time()
    def update(state,phase,**fields):
        obj={'id':args.job,'scenario':args.case,'state':state,'phase':phase,'started_at':began,**fields}
        tmp=work/'job.tmp';tmp.write_text(json.dumps(obj),encoding='utf-8');tmp.replace(status)
    try:
        update('running','Preparing your home')
        request=json.loads((work/'request.json').read_text()) if (work/'request.json').exists() else {}
        archived=None if args.case in ['customer','emergency_main'] else json.loads((MODEL/'results/tables'/args.case/'summary.json').read_text())
        from customer import prepare_run
        from src.optimization import VPPProblem
        from src.results import validate,save
        try:
            d,b,e=prepare_run(work,request.get('customer'),archived)
        except ValueError as ex:
            if request.get('customer'):
                raise ValueError('Adjust your preferred temperature closer to 68°F, then try again.') from ex
            raise
        beta=request.get('beta',e['beta_USD_per_kWh2']) if not archived else archived['beta']
        gamma=request.get('gamma',e['gamma_USD_per_C2h']) if not archived else archived['gamma']
        cap=archived['aggregate_cap'] if archived else True
        update('running','Optimizing savings')
        from participation import ParticipationProblem,save_duals
        engine=VPPProblem if archived else ParticipationProblem
        problem=engine(d,b,cap=cap,network=True);info,r=problem.solve(beta,gamma)
        if r is None:raise ValueError('Widen your temperature limits or adjust your preferred temperature, then try again.')
        update('running','Checking comfort')
        info.update(validate(d,b,r,info['required_kWh']))
        excess=max(0,info['maximum_aggregate_excess_kW']) if cap else 0
        if not info['validation_pass'] or excess>1e-5:raise RuntimeError('The result could not meet all limits. Widen your temperature range and try again.')
        case='run_'+args.job
        info.update(scenario=case,source_scenario=args.case,aggregate_cap_max_violation_kW=excess,solution_method='full_180_house_network_conic_solve',objective_reconstruction_abs_USD=abs(info['objective_USD_equivalent']-info['compensation_USD']-info['weighted_comfort_USD_equivalent']),economic_schedule='V2' if archived else 'Winter emergency')
        if request.get('customer'):
            info.update(customer=request['customer'],customer_baseline_check=b['customer_baseline_check'])
        if not archived:
            from live_shadows import kkt
            info['kkt']=kkt(problem)
        save(d,b,case,r,info)
        if not archived:save_duals(problem,work/'results/tables'/case)
        update('done','Ready',result_id=case,solver_status=info['solver_status'],elapsed_s=time.time()-began)
    except Exception as ex:
        update('failed','Try again',error=str(ex));traceback.print_exc();sys.exit(1)

if __name__=='__main__':main()
