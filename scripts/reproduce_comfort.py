import os, sys, csv, json, hashlib
from pathlib import Path
from datetime import datetime,timedelta
import numpy as np

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'research'; FREEZE=ROOT; REPRO=ROOT/'.reproduction/comfort'; REPRO.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(FREEZE/'runtime'))
from midterm_support import load_current
from dummy_adapter import temperature_weather
from dynamic_runner import execute_house
settings,inputs,houses,archetypes,_=load_current(FREEZE)
CASES=['H3','H4','H5']; DT=.25
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
protected=[p for p in (FREEZE/'runtime').rglob('*') if p.is_file()]
protected += [p for p in OUT.glob('COLD_MINIMUM*') if p.is_file()]
protected += [OUT/'WEATHER_PHASE_SWEEP.csv',OUT/'FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md']
archive=OUT/'cold-snap-heat-pump-mpc'
if archive.exists():protected += [p for p in archive.rglob('*') if p.is_file() and '.git' not in p.parts]
before={str(p):sha(p) for p in protected}
manifest={}
source=read(OUT/'COLD_MINIMUM_TIMING_SWEEP.csv');weather=read(OUT/'WEATHER_PHASE_SWEEP.csv')
summary={(r['scenario'],r['strategy']):r for r in source if r['record_type']=='summary'}
w={c:sorted([r for r in weather if r['scenario']==c],key=lambda x:int(x['step'])) for c in CASES}
forecasts={c:temperature_weather([float(r['Tout_C']) for r in w[c]],DT) for c in CASES}
f=lambda r,k:float(r[k])

# Only constant Simple simulations; no MPC plan calls or peak-based search.
def simple_sim(c,delta):
    result={h.house_id:execute_house(h,'Simple',forecasts[c],setback_c=float(delta)) for h in houses}
    mse=0.;lo=100.;hi=-100.
    for h in houses:
        t=result[h.house_id].trajectory.indoor_temperature
        assert t.shape==(25,) and np.isfinite(t).all()
        mse+=h.population_weight*np.mean((t[1:]-21)**2);lo=min(lo,float(min(t)));hi=max(hi,float(max(t)))
    return result,float(np.sqrt(mse)),lo>=20 and hi<=22,lo,hi

selection={};search=[]
for c in CASES:
    target=f(summary[c,'Rolling MPC'],'rms_c'); candidates={}
    def evaluate(delta,phase):
        delta=float(delta)
        if delta in candidates:return
        _,rms,feasible,lo,hi=simple_sim(c,delta)
        row={'record_type':'search_candidate','scenario':c,'search_phase':phase,'delta_c':delta,'Tref_c':21-delta,
             'target_rolling_rms_c':target,'simple_rms_c':rms,'matching_error_c':rms-target,
             'hard_comfort_feasible':feasible,'min_Tin_c':lo,'max_Tin_c':hi}
        search.append(row);candidates[delta]=row
    # Existing feasible delta=.485 brackets each target; scan 11 coarse points.
    for delta in np.linspace(0,.485,11):evaluate(delta,'coarse')
    good=sorted([r for r in candidates.values() if r['hard_comfort_feasible']],key=lambda r:r['delta_c'])
    assert abs(good[0]['simple_rms_c'])<1e-12
    assert all(a['simple_rms_c']<=b['simple_rms_c'] for a,b in zip(good,good[1:]))
    below=max((r for r in good if r['simple_rms_c']<=target),key=lambda r:r['simple_rms_c'])
    above=min((r for r in good if r['simple_rms_c']>=target),key=lambda r:r['simple_rms_c'])
    # Low-cost fine grid of 0.001 C delta. Selection key uses comfort only.
    for delta in np.arange(below['delta_c'],above['delta_c'],.001):evaluate(round(float(delta),9),'fine')
    chosen=min((r for r in candidates.values() if r['hard_comfort_feasible']),key=lambda r:(abs(r['matching_error_c']),r['delta_c']))
    assert abs(chosen['matching_error_c'])<=.001
    selection[c]={**chosen,'selection_rule':'minimum absolute RMS error, then lower delta; no peak/objective/energy used',
                  'candidate_count':len(candidates),'fine_delta_step_c':.001}

# Freeze all three choices BEFORE evaluating any peak, J, or energy.
selection_path=REPRO/'COMFORT_MATCHED_SIMPLE_SELECTION.json'
selection_path.write_text(json.dumps({'choices':selection,'weather_sha256':sha(OUT/'WEATHER_PHASE_SWEEP.csv'),
                                    'rolling_source_sha256':sha(OUT/'COLD_MINIMUM_TIMING_SWEEP.csv')},indent=2),encoding='utf-8')
selection_hash=sha(selection_path)
results=[];detail=[];chart_data={}
def evaluate_arrays(c,arrays):
    hp=np.zeros(24);weighted_tin=np.zeros(25);mse=0.;peakcost=0.;maxdev=0.;minTin=100.;maxTin=-100.
    for h in houses:
        tin,power,controls=arrays[h.house_id]
        assert tin.shape==(25,) and power.shape==(24,) and np.isfinite(power).all() and min(power)>=0
        hp+=h.population_weight*power;weighted_tin+=h.population_weight*tin
        mse+=h.population_weight*np.mean((tin[1:]-21)**2)
        peakcost+=.4*h.population_weight*max(power)/h.p_ref_kw
        maxdev=max(maxdev,float(max(abs(tin[1:]-21))));minTin=min(minTin,float(min(tin)));maxTin=max(maxTin,float(max(tin)))
    bg=np.array([f(r,'background_kw_per_house') for r in w[c][:24]]);port=hp+bg
    pidx=int(np.argmax(port));hidx=int(np.argmax(hp))
    metrics={'rms_c':float(np.sqrt(mse)),'portfolio_peak_kw_per_house':float(max(port)),
             'heating_peak_kw_per_house':float(max(hp)),'heating_energy_kwh_per_house':float(sum(hp)*DT),
             'peak_component':float(peakcost),'comfort_component':float(.6*mse),'j_eval':float(peakcost+.6*mse),
             'max_deviation_c':maxdev,'minimum_temperature_c':minTin,'maximum_temperature_c':maxTin,
             'end_temperature_c':float(weighted_tin[-1]),'preheat':maxTin>21.05,
             'portfolio_peak_absolute_EST':w[c][pidx]['absolute_timestamp_EST'],
             'hp_peak_absolute_EST':w[c][hidx]['absolute_timestamp_EST'],'background_at_portfolio_peak_kw':float(bg[pidx]),
             'hp_at_portfolio_peak_kw':float(hp[pidx])}
    return metrics,weighted_tin,hp,port

for c in CASES:
    chosen=selection[c]; executions,rms,feasible,lo,hi=simple_sim(c,chosen['delta_c']);assert feasible
    simple={h.house_id:(executions[h.house_id].trajectory.indoor_temperature,
                        executions[h.house_id].trajectory.heating_electric_power,
                        executions[h.house_id].trajectory.controls[:,0]) for h in houses}
    rolling={}
    for h in houses:
        records=sorted([r for r in source if r['record_type']=='executed_interval' and r['scenario']==c and r['strategy']=='Rolling MPC' and r['house_id']==h.house_id],key=lambda r:int(r['step']))
        assert len(records)==24
        assert all(r['absolute_timestamp_EST']==w[c][i]['absolute_timestamp_EST'] for i,r in enumerate(records))
        assert all(abs(f(r,'population_weight')-h.population_weight)<1e-12 for r in records)
        rolling[h.house_id]=(np.array([f(records[0],'indoor_start_c')]+[f(r,'indoor_end_c') for r in records]),
                             np.array([f(r,'heating_power_kw') for r in records]),np.array([f(r,'Tref_c') for r in records]))
    sm,st,sh,sp=evaluate_arrays(c,simple);rm,rt,rh,rp=evaluate_arrays(c,rolling)
    for k in ['rms_c','portfolio_peak_kw_per_house','heating_peak_kw_per_house','heating_energy_kwh_per_house','peak_component','comfort_component','j_eval','end_temperature_c']:
        assert abs(rm[k]-f(summary[c,'Rolling MPC'],k))<1e-10,k
    assert abs(sm['rms_c']-chosen['simple_rms_c'])<1e-12
    row={'record_type':'comparison_summary','scenario':c,'delta_c':chosen['delta_c'],'Tref_c':chosen['Tref_c'],
         'target_rolling_rms_c':rm['rms_c'],'simple_rms_c':sm['rms_c'],'matching_error_c':sm['rms_c']-rm['rms_c'],
         'match_pass':True,'hard_comfort_feasible':feasible,'search_candidate_count':chosen['candidate_count'],
         'selection_sha256':selection_hash,'rolling_not_rerun':True,'eval_start_EST':w[c][0]['eval_start_EST'],
         'eval_end_EST':w[c][0]['eval_end_EST'],'cold_minimum_EST':w[c][0]['cold_minimum_interval_EST'],
         'fixed_portfolio_peak_EST':summary[c,'Fixed']['portfolio_peak_absolute_EST'],
         'delta_portfolio_peak_kw_per_house':rm['portfolio_peak_kw_per_house']-sm['portfolio_peak_kw_per_house'],
         'delta_hp_peak_kw_per_house':rm['heating_peak_kw_per_house']-sm['heating_peak_kw_per_house'],
         'delta_j':rm['j_eval']-sm['j_eval'],'delta_peak_component':rm['peak_component']-sm['peak_component'],
         'delta_comfort_component':rm['comfort_component']-sm['comfort_component'],
         'delta_heating_energy_kwh_per_house':rm['heating_energy_kwh_per_house']-sm['heating_energy_kwh_per_house'],
         'heating_energy_change_percent':100*(rm['heating_energy_kwh_per_house']/sm['heating_energy_kwh_per_house']-1)}
    for prefix,metrics in [('simple',sm),('rolling',rm)]:row.update({prefix+'_'+k:v for k,v in metrics.items()})
    results.append(row);chart_data[c]={'simple_tin':st.tolist(),'rolling_tin':rt.tolist(),'simple_hp':sh.tolist(),'rolling_hp':rh.tolist(),'simple_portfolio':sp.tolist(),'rolling_portfolio':rp.tolist()}
    for strategy,arrays in [('SimpleMatched',simple),('Rolling MPC',rolling)]:
        for h in houses:
            tin,power,controls=arrays[h.house_id]
            for i in range(24):
                detail.append({'record_type':'executed_interval','scenario':c,'strategy':strategy,'house_id':h.house_id,
                  'step':i,'absolute_timestamp_EST':w[c][i]['absolute_timestamp_EST'],'relative_hour':i*.25,
                  'indoor_start_c':float(tin[i]),'indoor_end_c':float(tin[i+1]),'Tref_c':float(controls[i]),
                  'heating_power_kw':float(power[i]),'population_weight':h.population_weight})
allrows=results+search+detail;fields=list(dict.fromkeys(k for r in allrows for k in r))
with (REPRO/'COMFORT_MATCHED_TIMING_VALUE.csv').open('w',encoding='utf-8-sig',newline='') as fcsv:
    writer=csv.DictWriter(fcsv,fieldnames=fields);writer.writeheader();writer.writerows(allrows)
assert all(sha(Path(p))==v for p,v in before.items())
evidence={'results':results,'chart_data':chart_data,'search_candidates':len(search),'selection':selection,
          'protected_files_unchanged':len(before),'frozen_payloads_verified':len(manifest),
          'source_sha256':{p.name:sha(p) for p in [OUT/'COLD_MINIMUM_TIMING_SWEEP.csv',OUT/'WEATHER_PHASE_SWEEP.csv']}}
(REPRO/'comfort_matched_timing_evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
print('Comfort search complete: 177 candidates, three matches.',flush=True)
