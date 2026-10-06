"""Packaging, result presentation and acceptance; no optimizer/physics changes."""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timedelta
import csv,json,sys,os
import numpy as np


class DependencyAudit:
    def __init__(self,root):
        self.root=root;self.reads=set();self.forbidden=[];self.active=True;self.environment_reads=set();self.unknown_reads=set()
        self.environment_roots=[Path(sys.base_prefix).resolve()]+[Path(p).resolve() for p in sys.path if p and not Path(p).resolve().is_relative_to(root)]
        self.environment_roots.append(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts')
    def install(self):sys.addaudithook(self.hook)
    def hook(self,event,args):
        if not self.active or event!='open' or not args or not isinstance(args[0],(str,bytes)):return
        mode=args[1] if len(args)>1 else 'r'
        if isinstance(mode,str) and any(x in mode for x in 'wax'):return
        path=Path(args[0]).resolve()
        if path.is_relative_to(self.root):self.reads.add(path.relative_to(self.root).as_posix())
        elif any('cold_snap_' in part.lower() for part in path.parts):
            self.forbidden.append(str(path));raise RuntimeError('Runtime referenced an external development project')
        elif any(path.is_relative_to(base) for base in self.environment_roots):self.environment_reads.add(str(path))
        else:self.unknown_reads.add(str(path))
    def save(self,path):
        modules=sorted({Path(m.__file__).resolve().relative_to(self.root).as_posix() for m in tuple(sys.modules.values())
                        if getattr(m,'__file__',None) and Path(m.__file__).resolve().is_relative_to(self.root)})
        self.active=False
        unknown=sorted(p for p in self.unknown_reads if Path(p).is_file())
        if unknown:raise RuntimeError('Unclassified external file dependency: '+str(unknown))
        existing=sorted(p for p in self.reads if (self.root/p).is_file() and '__pycache__' not in p and '.matplotlib_cache' not in p and not p.startswith('.cache/'))
        probes=sorted(p for p in self.reads if '__pycache__' in p or '.matplotlib_cache' in p or p.startswith('.cache/'))
        path.write_text(json.dumps({'external_project_reads':self.forbidden,'unclassified_external_reads':unknown,'local_loaded_modules':modules,'local_read_files':existing,
             'optional_cache_probes_not_required_archive_inputs':probes,'environment_resource_read_count':len(self.environment_reads),
             'environment_dependencies':'Installed Python standard library, NumPy, SciPy, Matplotlib and their font/package resources.',
             'algorithm_path':'dynamic_runner -> dynamic_optimizer -> dynamic_rollout -> Dummy Adapter',
             'future_contract_only_module':'surrogate_contract.py (not instantiated by current demo)'},indent=2),encoding='utf-8')


def load_current(root):
    from interface_current_config import current_dummy_houses
    from dummy_adapter import temperature_weather
    settings=json.loads((root/'config/midterm_config.json').read_text(encoding='utf-8'))
    inputs=json.loads((root/'data/frozen_inputs.json').read_text(encoding='utf-8'))
    houses,archetypes=current_dummy_houses(settings['p_ref_kw'],settings['initial_temperature_c'])
    # Frozen values must not silently diverge from the copied verified runtime.
    for a in archetypes:
        record=settings['archetypes'][a.archetype_id]
        actual={'experiment':asdict(a.config),'parameters':asdict(a.parameters),'weight':a.population_weight,'adoption':a.smart_control_adoption_rate}
        if json.loads(json.dumps(actual))!=record:raise ValueError('Frozen archetype configuration drift')
    if (settings['alpha'],settings['simple_setback_c'],settings['dt_hours'],settings['evaluation_steps'],settings['prediction_steps'],settings['hvac_available'],settings['cooling_setpoint_c'])!=(.4,.485,.25,24,24,True,26.):raise ValueError('Midterm settings must remain frozen')
    return settings,inputs,houses,archetypes,temperature_weather(inputs['temperature_c'],settings['dt_hours'])


def summary_rows(runs,archetypes):
    from interface_compatibility import legacy_case_metrics
    from benchmark_metrics import comparison_row
    rows=[]
    for name,run in runs.items():
        row=comparison_row('Forecast MPC' if name=='Rolling MPC' else name,
                           {'metrics':legacy_case_metrics(run,archetypes)},name=='Fixed')
        row['strategy']=name
        rows.append({key.replace('hp_','heating_'):value for key,value in row.items()})
    return rows


def verify_results(root,runs,rows):
    expected=json.loads((root/'results/MIDTERM_EXPECTED_RESULTS.json').read_text(encoding='utf-8'))
    tol=expected['tolerance_absolute'];errors=[]
    def check(old,now,label):
        if isinstance(old,(int,float)) and not isinstance(old,bool):
            delta=abs(old-now);errors.append(delta)
            if not np.isfinite(delta) or delta>tol:raise AssertionError(f'{label}: {old} != {now}')
        elif old!=now:raise AssertionError(f'{label} metadata changed')
    for before,now in zip(expected['summary'],rows):
        for key,value in before.items():check(value,now[key],before['strategy']+'/'+key)
    comparisons=0
    for name,run in runs.items():
        for house in run['local']:
            saved=expected['executed'][name][house.house.house_id]
            for key,value in [('controls',house.trajectory.controls),('indoor_temperature',house.trajectory.indoor_temperature),('heating_electric_power',house.trajectory.heating_electric_power)]:
                old=np.asarray(saved[key]);assert old.shape==value.shape
                delta=float(np.max(abs(old-value)));errors.append(delta);comparisons+=1
                if delta>tol:raise AssertionError(f'{name}/{house.house.house_id}/{key} drift: {delta}')
        view=run['standard_system']
        for key,value in [('background',run['system'].background),('heating_smart',view.heating_smart),('total_smart',view.portfolio_smart)]:
            delta=float(np.max(abs(np.asarray(expected['portfolio'][name][key])-value)));errors.append(delta);comparisons+=1
            if delta>tol:raise AssertionError(f'{name}/{key} drift: {delta}')
    return {'all_passed':True,'absolute_tolerance':tol,'maximum_absolute_difference':max(errors),'trajectory_arrays_compared':comparisons,'summary_fields_compared':sum(len(r) for r in rows),'parameter_selection':False}


def export_results(root,output,runs,rows,inputs,regression):
    output.mkdir(exist_ok=True)
    (output/'MIDTERM_RESULTS_SUMMARY.json').write_text(json.dumps({'scope':'Simplified-model preliminary comparison','strategies':rows},indent=2),encoding='utf-8')
    with (output/'MIDTERM_RESULTS_SUMMARY.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    initial=datetime.fromisoformat(inputs['metadata']['window_start'])
    executed=[];portfolio=[]
    for name,run in runs.items():
        for house in run['local']:
            t=house.trajectory
            for i,power in enumerate(t.heating_electric_power):
                executed.append({'strategy':name,'house_id':house.house.house_id,'population_weight':house.house.population_weight,
                    'interval_start':(initial+timedelta(minutes=15*i)).isoformat(),'interval_end':(initial+timedelta(minutes=15*(i+1))).isoformat(),
                    'heating_setpoint_c':float(t.controls[i,0]),'hvac_available':True,'cooling_setpoint_c':26.,
                    'outdoor_temperature_c':inputs['temperature_c'][i],'indoor_start_c':float(t.indoor_temperature[i]),
                    'indoor_end_c':float(t.indoor_temperature[i+1]),'heating_electric_power_kw':float(power)})
        view=run['standard_system']
        for i in range(24):
            portfolio.append({'strategy':name,'interval_start':(initial+timedelta(minutes=15*i)).isoformat(),
                'background_kw_per_house':float(run['system'].background[i]),'heating_kw_per_house':float(view.heating_smart[i]),
                'portfolio_total_kw_per_house':float(view.portfolio_smart[i])})
    for name,records in [('executed_trajectories.csv',executed),('portfolio_trajectories.csv',portfolio)]:
        with (output/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    from midterm_figures import make_figures
    make_figures(output,inputs,executed,portfolio)
    table='\n'.join(f"| {r['strategy']} | {r['heating_peak_kw_per_house']:.6f} | {r['portfolio_peak_kw_per_house']:.6f} | {r['portfolio_peak_reduction_percent']:.4f}% | {r['heating_energy_kwh_per_house']:.6f} | {r['portfolio_energy_kwh_per_house']:.6f} | {r['rms_c']:.6f} | {r['max_deviation_c']:.6f} | {r['comfort_violations']} | {r['end_temperature_c']:.6f} |" for r in rows)
    template=(root/'templates/results.md').read_text(encoding='utf-8')
    (output/'MIDTERM_RESULTS.md').write_text(template.replace('{{RESULT_TABLE}}',table),encoding='utf-8')
    (root/'verification/MIDTERM_REGRESSION.json').write_text(json.dumps(regression,indent=2),encoding='utf-8')
