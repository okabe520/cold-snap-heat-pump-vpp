"""Single portable entry: three current strategies, aggregation, evaluation."""
from pathlib import Path
import argparse, json, sys, os

ROOT=Path(__file__).resolve().parent
# Project-scoped font cache: independent of the machine's user cache.
os.environ['MPLCONFIGDIR']=str(ROOT/'.cache/matplotlib')
sys.path.insert(0,str(ROOT/'runtime'))


def run(output=None):
    # Start auditing before importing project modules. Library/environment reads
    # are permitted; reads from any other cold_snap project are not.
    from midterm_support import DependencyAudit
    audit=DependencyAudit(ROOT);audit.install()
    from midterm_support import load_current,summary_rows,verify_results,export_results
    from dynamic_runner import run_population
    from background_load import data_grounded_background
    settings,inputs,houses,archetypes,weather=load_current(ROOT)
    runs={}
    for name,strategy in [('Fixed','Fixed'),('Simple','Simple'),('Rolling MPC','MPC')]:
        print(f'Running {name} (current frozen configuration)...',flush=True)
        runs[name]=run_population(houses,strategy,weather,
            lambda:data_grounded_background(inputs['metadata']),
            alpha=settings['alpha'],setback_c=settings['simple_setback_c'])
    rows=summary_rows(runs,archetypes)
    regression=verify_results(ROOT,runs,rows)
    output=Path(output).resolve() if output else ROOT/'results'
    if output!=ROOT/'results':raise ValueError('Output must be this standalone copy/results')
    export_results(ROOT,output,runs,rows,inputs,regression)
    audit.save(ROOT/'verification/DEPENDENCY_AUDIT.json')
    print('Frozen midterm regression: PASS',flush=True)
    for row in rows:
        print(f"{row['strategy']}: portfolio peak={row['portfolio_peak_kw_per_house']:.9f} kW/house; reduction={row['portfolio_peak_reduction_percent']:.7f}%; comfort RMS={row['rms_c']:.7f} C",flush=True)
    return runs,rows,regression


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
