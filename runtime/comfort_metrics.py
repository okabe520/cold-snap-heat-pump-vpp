"""Population comfort averages squares BEFORE taking RMS; not RMS(mean T)."""
import numpy as np
from system_metrics import system_metrics


def comfort_population_metrics(results,mode='executed'):
    means={};weighted_mean=mad=msd=0.;maximum=0.;minimum=float('inf');highest=float('-inf')
    endpoints={};violations=0
    for r in results:
        sim=getattr(r,mode);t=sim.indoor_temperature;end=t[1:];d=end-21.;w=r.archetype.population_weight
        per={'mean_temperature_c':float(np.mean(end)),'mad_c':float(np.mean(abs(d))),
             'rms_c':float(np.sqrt(np.mean(d*d))),'max_deviation_c':float(max(abs(d))),
             'end_temperature_c':float(t[-1]),'minimum_temperature_c':float(min(t)),
             'maximum_temperature_c':float(max(t))}
        means[r.archetype.archetype_id]=per;endpoints[r.archetype.archetype_id]=float(t[-1])
        weighted_mean+=w*per['mean_temperature_c'];mad+=w*per['mad_c'];msd+=w*float(np.mean(d*d))
        maximum=max(maximum,per['max_deviation_c']);minimum=min(minimum,min(t));highest=max(highest,max(t))
        cfg=r.archetype.config
        violations+=int(np.any(t<cfg.comfort_min_c-cfg.feasibility_tolerance) or np.any(t>cfg.comfort_max_c+cfg.feasibility_tolerance))
    return {'mean_temperature_c':weighted_mean,'mad_c':mad,'rms_c':float(np.sqrt(msd)),
            'max_deviation_c':maximum,'mean_end_temperature_c':sum(r.archetype.population_weight*endpoints[r.archetype.archetype_id] for r in results),
            'minimum_temperature_c':float(minimum),'maximum_temperature_c':float(highest),
            'end_temperature_per_archetype_c':endpoints,'comfort_violations':violations,'per_archetype':means,
            'sampling':'Mean/MAD/RMS/MAX use 24 executed END states, excluding fixed initial state. Min/max temperature and hard violations include all 25 states.',
            'aggregation':'RMS=sqrt(sum_i w_i mean_t (T_i-21)^2); not RMS of average temperature.'}


def case_metrics(system,results):
    m=system_metrics(system)
    m['comfort']=comfort_population_metrics(results)
    m['baseline_comfort']=comfort_population_metrics(results,'baseline')
    m['comfort_violations']=m['comfort']['comfort_violations']+m['baseline_comfort']['comfort_violations']
    prediction=sum(int(np.any(c.plan.simulation.indoor_temperature<20-1e-6) or np.any(c.plan.simulation.indoor_temperature>22+1e-6)) for r in results for c in r.cycles)
    m['prediction_comfort_violations']=prediction
    m['scope']='Residential portfolio per-house equivalent; no regional ISO-NE claim'
    return m
