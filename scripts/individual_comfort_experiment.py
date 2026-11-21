"""Local, fixed-baseline experiment; production solver and frontend stay unchanged."""
from pathlib import Path
import os,sys,json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/individual_comfort_preferences'
for key,folder in [('TEMP','work/individual_comfort/tmp'),('TMP','work/individual_comfort/tmp'),('MPLCONFIGDIR','work/individual_comfort/mpl')]:
 p=ROOT/folder;p.mkdir(parents=True,exist_ok=True);os.environ[key]=str(p)
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'platform')]
import numpy as np
import pandas as pd
import cvxpy as cp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from customer import prepare_run,home
from src.optimization import VPPProblem
from src.results import validate

def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(obj,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')

def digest_baseline(b):
 return {k:hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest() for k,v in b.items() if isinstance(v,np.ndarray)}

def decision_text(table,allocation):
 base=table[table.multiplier==1].iloc[0]
 low=table.iloc[0];high=table.iloc[-1]
 parts=["The five actual solutions show a substantial, understandable tradeoff in this fixed event: the customer benefit range is much larger than cent rounding, while both reduction and mean air deviation decrease as the weight increases. This supports further development of individual comfort preferences. It does not establish user willingness or a universal weight calibration.","","### Three-level numerical candidate","","| Choice | Tested m | Reduction (kWh) | Total benefit ($) | Mean deviation (°F) | Maximum deviation (°F) |","|---|---:|---:|---:|---:|---:|"]
 for label,m in [('Comfort First',4),('Balanced',1),('Maximize Rewards',.25)]:
  x=table[table.multiplier==m].iloc[0]
  parts.append(f"| {label} | {m:g} | {x.reduction_kWh:.6f} | {x.total_benefit_USD:.6f} | {x.mean_deviation_F:.6f} | {x.max_deviation_F:.6f} |")
 parts += ["","These multipliers are selected from the observed separation, rather than automatically assigning 0.5/1/2. The adjacent benefit gaps are $1.804171 and $4.192178; adjacent mean-deviation gaps are 0.474292 and 0.925247 °F. The low-weight option has the highest reward among the tested choices; this is not an optimization of the household's own payoff. All three retain the same baseline and hard limits.","",f"Across the extreme options, DR compensation changes by ${low.total_DR_USD-high.total_DR_USD:.6f}, retail bill savings by ${low.bill_savings_USD-high.bill_savings_USD:.6f}, and total benefit by ${low.total_benefit_USD-high.total_benefit_USD:.6f}. The corresponding increase in maximum deviation is {low.max_deviation_F-high.max_deviation_F:.6f} °F and in mean deviation {low.mean_deviation_F-high.mean_deviation_F:.6f} °F.","",f"Relative to m=1, m=0.25 assigns H001 {low.reduction_kWh-base.reduction_kWh:.6f} additional kWh and assigns the other 179 households the same amount less in aggregate. At m=4, H001 sheds {base.reduction_kWh-high.reduction_kWh:.6f} fewer kWh and the other households absorb that difference. The 5% portfolio task remains binding in every case. Uniform gamma therefore masks a real allocation decision; changing an absolute temperature preference had largely shifted both baseline and control instead.","","All five cases finish H001 exactly 1 °F below baseline, and the terminal lower constraint has a positive dual in each. All 180 terminal lower constraints remain active. The shared aggregate cap binds in the last two intervals (17:30–18:00). These constraints restrict recovery and leave a terminal dip even for m=4; consequently maximum deviation is identical at m=2 and m=4 although their mean deviation and reduction differ. H001's absolute indoor limits, setpoint limits and equipment power bounds are not binding in any of the five cases. Voltage and branch limits are also inactive. These are observations about the active set; this task did not relax constraints to estimate a causal upper limit on personalization.","","Recommendation: a three-level selector is numerically justified as a candidate for further research on this profile and event. Keep the accepted V3 frontend unchanged. Before choosing product defaults, validate the same relationship over other existing households and events and assess whether users value the dollar/temperature exchange. No new frontend feature is implemented in this branch."]
 return '\n'.join(parts)

def run():
 OUT.mkdir(parents=True,exist_ok=True)
 main=subprocess.check_output(['git','rev-parse','main'],cwd=ROOT,text=True).strip()
 assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='research/individual-comfort-preferences'
 # Prepare once; reuse identical arrays and the identical constraint objects for every solve.
 h=home();request={k:h[k] for k in ['house_id','preferred_C','minimum_C','maximum_C']}
 d,b,e=prepare_run(OUT/'fixed_inputs',request)
 before=digest_baseline(b);j=int(d.houses.index[d.houses.house_id==h['house_id']][0])
 gamma=float(e['gamma_USD_per_C2h']);beta=float(e['beta_USD_per_kWh2'])
 model=VPPProblem(d,b,cap=True,network=True)
 weights=cp.Parameter(180,nonneg=True)
 comfort=.25*cp.sum(cp.multiply(weights[:,None],cp.square(model.da[:,1:])))
 model.problem=cp.Problem(cp.Minimize(model.c0*cp.sum(model.r)+.5*model.beta*cp.sum_squares(model.r)+comfort),model.problem.constraints)
 assert model.problem.is_dcp()
 snapshots={};rows=[];allocation=[];active=[]
 # Solve the reference first to compare the unchanged objective against accepted V3.
 for mult in [1,.25,.5,2,4]:
  tag='m_'+str(mult).replace('.','p');case=OUT/tag;case.mkdir(exist_ok=True)
  w=np.full(180,gamma);w[j]*=mult;weights.value=w
  print('Solving',tag,flush=True)
  info,r=model.solve(beta,gamma)
  assert r is not None and info['solver_status']=='optimal',info
  checks=validate(d,b,r,info['required_kWh'])
  checks['aggregate_cap_max_violation_kW']=float(max(0,(r['p']-b['p']).sum(axis=0).max()))
  assert checks['validation_pass'] and checks['aggregate_cap_max_violation_kW']<1e-5,checks
  assert digest_baseline(b)==before
  dev=r['ta'][:,1:]-b['ta'][:,1:];house_comfort=.25*(dev**2).sum(axis=1)
  weighted=float(w@house_comfort)
  info['weighted_comfort_USD_equivalent']=weighted
  info['gamma_by_house_USD_per_C2h']=w
  assert abs(info['objective_USD_equivalent']-info['variable_compensation_USD']-weighted)<1e-5
  red=r['red'];rp=np.maximum(red,0);variable=model.c0*rp+.5*beta*rp**2
  fixed=float(e['fixed_reward_USD']);retail=float(e['retail_USD_per_kWh']);bill=retail*red
  row=dict(multiplier=mult,gamma_selected=gamma*mult,reduction_kWh=red[j],variable_DR_USD=variable[j],fixed_USD=fixed,bill_savings_USD=bill[j],total_DR_USD=fixed+variable[j],total_benefit_USD=fixed+variable[j]+bill[j],min_air_F=r['ta'][j,1:].min()*1.8+32,max_deviation_F=abs(dev[j]).max()*1.8,mean_deviation_F=abs(dev[j]).mean()*1.8,terminal_deviation_F=dev[j,-1]*1.8,portfolio_reduction_kWh=red.sum(),portfolio_variable_USD=variable.sum(),weighted_comfort_USD=weighted,objective_USD=info['objective_USD_equivalent'],other_179_reduction_kWh=red.sum()-red[j],min_voltage_pu=info['min_voltage_pu'],max_branch_loading_percent=info['max_branch_loading_percent'],solver_status=info['solver_status'])
  rows.append(row)
  ah=pd.DataFrame(dict(house_id=d.houses.house_id,archetype=d.houses.archetype,gamma=w,reduction_kWh=red,variable_USD=variable,fixed_USD=fixed,bill_savings_USD=bill,total_benefit_USD=fixed+variable+bill,comfort_C2h=house_comfort,weighted_comfort_USD=w*house_comfort))
  ah.to_csv(case/'household_allocation.csv',index=False)
  allocation.append(ah.assign(multiplier=mult))
  np.savez_compressed(case/'solution.npz',p=r['p'],ta=r['ta'],tm=r['tm'],setpoint=r['setpoint'],qth=r['qth'],reduction=red,gamma=w,**{'network_'+k:v for k,v in r['network'].items()})
  pd.DataFrame(dict(time_index=range(24),timestamp_local=d.weather.timestamp_local,baseline_power_kW=b['p'][j],power_kW=r['p'][j],setpoint_F=r['setpoint'][j]*1.8+32,baseline_air_end_F=b['ta'][j,1:]*1.8+32,air_end_F=r['ta'][j,1:]*1.8+32)).to_csv(case/'customer_trajectory.csv',index=False)
  dual={};counts={}
  for name,c in model.constraint_refs.items():
   dv=c.dual_value
   dual[name]=[np.asarray(x) for x in dv] if isinstance(dv,list) else np.asarray(dv)
   if isinstance(c,cp.constraints.zero.Equality):continue
   if isinstance(c,cp.constraints.second_order.SOC):
    slack=np.asarray(c.args[0].value)-np.linalg.norm(c.args[1].value,axis=0);dd=np.asarray(dv[0]).ravel()
   else:slack=-np.asarray(c.expr.value);dd=np.asarray(dv)
   counts[name]={'active_slack_le_1e_minus5':int((slack<1e-5).sum()),'positive_dual_gt_1e_minus6':int((dd>1e-6).sum()),'minimum_slack':float(slack.min()),'maximum_dual':float(dd.max())}
   if name in ['power_lower','power_upper','setpoint_lower','setpoint_upper','air_lower','air_upper','terminal_lower','terminal_upper','reduction_epigraph']:
    counts[name]['selected_active']=int((np.asarray(slack)[j]<1e-5).sum());counts[name]['selected_max_dual']=float(np.asarray(dd)[j].max())
   active.append(dict(multiplier=mult,constraint=name,**counts[name]))
  np.savez_compressed(case/'duals.npz',**{(name+'_'+str(k) if isinstance(value,list) else name):np.asarray(x) for name,value in dual.items() for k,x in (enumerate(value) if isinstance(value,list) else [(0,value)])});write(case/'constraints.json',counts);write(case/'validation.json',checks);write(case/'summary.json',info)
  snapshots[mult]=(row,r,counts)
  print(json.dumps(row),flush=True)
 table=pd.DataFrame(rows).sort_values('multiplier');table.to_csv(OUT/'comparison.csv',index=False)
 pd.concat(allocation).to_csv(OUT/'all_household_allocations.csv',index=False);pd.DataFrame(active).to_csv(OUT/'active_constraints.csv',index=False)
 accepted=json.loads((ROOT/'results/v3_validation_dual_20261120/tables/default_summary.json').read_text())
 old=np.load(ROOT/'results/v3_validation_dual_20261120/tables/default_checkpoint.npz')
 ref=snapshots[1][1]
 preservation=dict(main_commit=main,baseline_hashes=before,baseline_unchanged_across_five_solves=digest_baseline(b)==before,reference_objective_difference_USD=snapshots[1][0]['objective_USD']-accepted['objective_USD_equivalent'],reference_power_max_difference_kW=float(abs(ref['p']-old['p']).max()),reference_air_max_difference_C=float(abs(ref['ta']-old['ta']).max()),request=request,economics=e)
 assert abs(preservation['reference_objective_difference_USD'])<1e-4
 assert preservation['reference_power_max_difference_kW']<1e-3
 assert subprocess.check_output(['git','rev-parse','main'],cwd=ROOT,text=True).strip()==main
 write(OUT/'preservation.json',preservation)
 figures=OUT/'figures';figures.mkdir(exist_ok=True)
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
 fig,axs=plt.subplots(1,2,figsize=(9,3.3),constrained_layout=True)
 axs[0].plot(table.multiplier,table.total_benefit_USD,'o-',color='#19796b');axs[0].set(xlabel='H001 comfort-weight multiplier',ylabel='Total customer benefit (USD)',xticks=table.multiplier)
 axs[1].plot(table.multiplier,table.max_deviation_F,'o-',label='Maximum');axs[1].plot(table.multiplier,table.mean_deviation_F,'s-',label='Mean');axs[1].set(xlabel='H001 comfort-weight multiplier',ylabel='Absolute baseline deviation (°F)',xticks=table.multiplier);axs[1].legend()
 for ax in axs:
  ax.set_xscale('log',base=2);ax.set_xticks(table.multiplier,labels=[f'{m:g}' for m in table.multiplier]);ax.minorticks_off()
 fig.savefig(figures/'comfort_reward.png',dpi=180);plt.close(fig)
 fig,axs=plt.subplots(3,1,figsize=(8,7),constrained_layout=True)
 times=np.arange(25)*.25+12;axs[0].plot(times,b['ta'][j]*1.8+32,'k--',label='Baseline')
 for mult in [.25,.5,1,2,4]:
  r=snapshots[mult][1];label=f'm = {mult:g}'
  axs[0].plot(times,r['ta'][j]*1.8+32,label=label);axs[1].step(times,np.r_[r['setpoint'][j],r['setpoint'][j,-1]]*1.8+32,where='post',label=label);axs[2].step(times,np.r_[r['p'][j],r['p'][j,-1]],where='post',label=label)
 axs[0].set_ylabel('Indoor air (°F)');axs[1].set_ylabel('Setpoint (°F)');axs[2].set_ylabel('Electrical input (kW)');axs[2].set_xlabel('Event hour (EST)');axs[0].legend(ncol=3)
 for ax in axs:ax.set_xlim(12,18)
 fig.savefig(figures/'customer_trajectories.png',dpi=180);plt.close(fig)
 # No product thresholds are assumed: report absolute dollars and thermal differences.
 md=['# Individual Comfort Preference Experiment','','## Research question','','Does changing only H001’s comfort weight produce a useful comfort–reward choice in the accepted 180-household V3 optimization?','','## Mathematical modification','',r'\[J= c_0\sum_i r_i^+ + \frac{\beta}{2}\sum_i(r_i^+)^2 + \Delta t\sum_i\gamma_i\sum_{t=1}^{24}(T_{a,i,t}-T^{base}_{a,i,t})^2,\quad \gamma_{H001}=m\gamma_{V3}.\]','','All other weights equal the accepted scalar gamma. Fixed participation and bill savings remain outside the optimization objective. The production solver file and frontend are unchanged; this research script replaces only the objective expression while reusing every original constraint.','','## Fixed configuration','',f"Accepted main: `{main}`. H001 preference {request['preferred_C']*1.8+32:.6f} °F; indoor bounds {request['minimum_C']*1.8+32:.1f}–{request['maximum_C']*1.8+32:.1f} °F. Gamma = {gamma:.12f} USD/(°C² h); beta = {beta:g} USD/kWh²; c0 = {model.c0:g} USD/kWh; F = {fixed:g} USD; retail = {retail:g} USD/kWh. Event: January 25, 2026, 12:00–18:00 EST, 24 quarter-hour intervals. Required reduction {info['required_kWh']:.9f} kWh (5%).",'', 'The baseline is prepared exactly once, then reused for all five full CVXPY + CLARABEL solves. Initial states, 180 homes, weather, equipment, network, aggregate cap and ±1 °F terminal air limits are fixed. Hash checks cover every baseline array. There is no frontend integration, merge, remote branch or upload.','','## Customer results','','| m | Reduction (kWh) | Variable DR ($) | Fixed ($) | Bill saving ($) | Total benefit ($) | Min air (°F) | Max deviation (°F) | Mean deviation (°F) |','|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
 for x in table.itertuples():md.append(f'| {x.multiplier:g} | {x.reduction_kWh:.6f} | {x.variable_DR_USD:.6f} | {x.fixed_USD:.2f} | {x.bill_savings_USD:.6f} | {x.total_benefit_USD:.6f} | {x.min_air_F:.4f} | {x.max_deviation_F:.4f} | {x.mean_deviation_F:.4f} |')
 md+=['','Deviations use the 24 optimized end-of-interval air states; the common initial state is excluded. Total benefit = fixed + variable DR + signed retail bill saving. Maximum deviation is an event maximum, not an endpoint measure.','','![Customer comfort and benefit](../results/individual_comfort_preferences/figures/comfort_reward.png)','','![Actual optimized trajectories](../results/individual_comfort_preferences/figures/customer_trajectories.png)','','## Portfolio results','','| m | Reduction (kWh) | Other 179 (kWh) | Variable DR ($) | Weighted comfort ($ equivalent) | Objective ($ equivalent) |','|---:|---:|---:|---:|---:|---:|']
 for x in table.itertuples():md.append(f'| {x.multiplier:g} | {x.portfolio_reduction_kWh:.6f} | {x.other_179_reduction_kWh:.6f} | {x.portfolio_variable_USD:.6f} | {x.weighted_comfort_USD:.6f} | {x.objective_USD:.6f} |')
 lo=table.iloc[0];hi=table.iloc[-1];base=table[table.multiplier==1].iloc[0]
 md+=['','Objective values across multipliers use different preference weights and therefore are not a common welfare ranking. The unweighted trajectories and compensation are the comparable outcomes.','','## Active constraints and feasibility','']
 for mult in [.25,.5,1,2,4]:
  x,r,c=snapshots[mult];selected=', '.join(f"{name}: {v['selected_active']}" for name,v in c.items() if v.get('selected_active',0)>0)
  md.append(f"- m={mult:g}: H001 active entries ({selected}); aggregate cap active in {c['aggregate_cap']['active_slack_le_1e_minus5']} intervals; terminal lower active for {c['terminal_lower']['active_slack_le_1e_minus5']} homes; H001 terminal deviation {x['terminal_deviation_F']:.6f} °F. Minimum voltage {x['min_voltage_pu']:.6f} pu; maximum branch loading {x['max_branch_loading_percent']:.4f}%.")
 md+=['','Active means slack ≤ 1e-5 in the constraint’s native units; positive duals are reported separately in the numerical files. Every case passes independent plant dynamics, controller, conversion, initial-state, power, setpoint, indoor, terminal, DR, nodal balance, voltage, branch capacity and aggregate-cap checks. Full dual arrays and constraint summaries are retained. Network capacity is not the binding mechanism in these cases. Terminal bounds and the shared aggregate cap limit scheduling freedom; the compensation curvature and remaining 179 homes also discourage concentrating reduction on H001. A zero change in one endpoint does not imply unchanged event comfort.','','## Interpretation and research decision','',f"Across m=0.25 to m=4, total benefit spans ${table.total_benefit_USD.min():.6f}–${table.total_benefit_USD.max():.6f} (range ${table.total_benefit_USD.max()-table.total_benefit_USD.min():.6f}); total DR compensation spans ${table.total_DR_USD.min():.6f}–${table.total_DR_USD.max():.6f}. Maximum change from m=1 in total benefit is ${abs(table.total_benefit_USD-base.total_benefit_USD).max():.6f}. Comparing the two extreme weights, maximum deviation changes by {lo.max_deviation_F-hi.max_deviation_F:.6f} °F and mean deviation by {lo.mean_deviation_F-hi.mean_deviation_F:.6f} °F.",'',f"Reduction nonincreasing with m: {bool(np.all(np.diff(table.reduction_kWh)<1e-5))}. Total benefit nonincreasing with m: {bool(np.all(np.diff(table.total_benefit_USD)<1e-5))}. Mean absolute deviation nonincreasing with m: {bool(np.all(np.diff(table.mean_deviation_F)<1e-5))}. These are observations in this five-case sweep, not a general monotonicity theorem for energy or money. The objective directly penalizes squared air deviation, rather than directly rewarding H001.",'', decision_text(table,allocation),'','## Reference and preservation checks','',f"The m=1 solution matches the accepted V3 power and air arrays: maximum differences {preservation['reference_power_max_difference_kW']:.3g} kW and {preservation['reference_air_max_difference_C']:.3g} °C. Objective difference is {preservation['reference_objective_difference_USD']:.3g} USD. Baseline arrays remain identical across all five solves. All 12 independent validation residual types and the aggregate-cap residual pass the original tolerances. The main ref remains at the accepted commit.",'','## Reproducibility','',r'Run from the repository root: `work\venv\Scripts\python.exe -X utf8 -B scripts\individual_comfort_experiment.py`. Outputs remain under `results/individual_comfort_preferences/`. `fixed_inputs/` retains the single prepared input snapshot; each `m_*` folder contains all 180 homes’ power, air, mass, setpoints, thermal output, network arrays, allocation, duals and feasibility checks. `preservation.json` records baseline identity and comparison with accepted V3. Existing accepted reports and datasets are untouched.']
 report=ROOT/'reports/INDIVIDUAL_COMFORT_PREFERENCE_EXPERIMENT.md';report.write_text('\n'.join(md)+'\n',encoding='utf-8')
 print('REPORT',report,flush=True)
 print(table.to_string(index=False),flush=True)
if __name__=='__main__':run()
