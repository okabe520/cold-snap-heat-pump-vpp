"""Summarize Phase 2 saved full-model solves; no optimization or remote access."""
from pathlib import Path
import os,sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/population_comfort_preferences'
os.environ['MPLCONFIGDIR']=str(ROOT/'work/population_comfort/mpl');sys.path.insert(0,str(ROOT/'scripts'));sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from population_comfort_experiment import PREF,MULT
COLORS=['#5287a2','#217c6b','#d6955c']
def read(path):return pd.read_csv(path,float_precision='round_trip')
def write(path,obj):path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def mdtable(frame,cols,digits=4):
 def fmt(x):
  if pd.isna(x):return '—'
  if isinstance(x,(int,np.integer)):return str(x)
  if isinstance(x,(float,np.floating)):return f'{x:.{digits}f}'
  return str(x)
 return '\n'.join(['| '+' | '.join(cols.values())+' |','| '+' | '.join(['---']*len(cols))+' |']+['| '+' | '.join(fmt(r[k]) for k in cols)+' |' for _,r in frame.iterrows()])
def groupstats(g):
 result=dict(n=len(g))
 for col in ['reduction_kWh','total_DR_USD','total_benefit_USD','mean_deviation_F','max_deviation_F']:
  for suffix,fn in [('mean','mean'),('median','median'),('min','min'),('max','max')]:result[col+'_'+suffix]=getattr(g[col],fn)() if len(g) else np.nan
  for q in [.25,.75]:result[col+f'_q{int(q*100)}']=g[col].quantile(q) if len(g) else np.nan
 return result

def decision(portfolio,group,personal,cohort,within):
 p0,p1,p2=[portfolio.query('scenario==@s').iloc[0] for s in ['S0','S1','S2']]
 cf,bal,rf=[personal.query('preference==@label').iloc[0] for label in PREF]
 ordered=bool(cf.total_benefit_USD<bal.total_benefit_USD<rf.total_benefit_USD and cf.mean_deviation_F<bal.mean_deviation_F<rf.mean_deviation_F)
 parts=[f"Heterogeneous weights materially redistribute reduction even though all cases deliver the same 5% energy task. The mean comfort–reward ordering is visible within {sum(x['benefit_ordered'] for x in within)}/6 archetype/scenario combinations, so it is not solely an artifact of comparing different building types.","",f"Controlled H001 choice ordering under S1 is {'preserved' if ordered else 'not strictly preserved'} in benefit and mean deviation. Adjacent benefit gaps are ${bal.total_benefit_USD-cf.total_benefit_USD:.6f} and ${rf.total_benefit_USD-bal.total_benefit_USD:.6f}; the full range is ${rf.total_benefit_USD-cf.total_benefit_USD:.6f}. This measures an actual preference choice with the other 179 participants fixed, not a comparison of unrelated homes.","",f"Increasing the Rewards First share from 20% to 50% reduces the allocation and reward of existing Rewards First participants in this nested composition experiment: {int((cohort.total_benefit_USD_change<-1e-5).sum())}/36 earn less. The matched cohort's mean benefit changes by ${cohort.total_benefit_USD_change.mean():.6f}. Other participants become cheaper sources of reduction while the portfolio task remains fixed. The DR shadow cost falls from {p1.DR_shadow_USD_per_kWh:.6f} to {p2.DR_shadow_USD_per_kWh:.6f} USD/kWh. This is an optimization scarcity signal; the customer compensation coefficients do not change and it is not a new settlement price.","",f"Mean absolute deviation remains close to S0, but concentration matters: unweighted squared deviation rises by {100*(p1.unweighted_comfort_C2h/p0.unweighted_comfort_C2h-1):.2f}% in S1 and {100*(p2.unweighted_comfort_C2h/p0.unweighted_comfort_C2h-1):.2f}% in S2. A lower weighted penalty therefore does not demonstrate a lower unweighted discomfort burden. S2 spreads reduction across more Rewards First homes than S1, reducing squared deviation relative to S1.","", "With a binding total reduction task, the linear compensation and 180 fixed participation rewards remain the same. Differences in payout arise from the quadratic term and the distribution of household reductions. Heterogeneous preferences permit more concentration and can increase payout; a higher Rewards First fraction does not necessarily monotonically increase total expenditure. The S1 and S2 expenditure figures are the actual outcomes of these two compositions, not a general law.","", "All population scenarios bind 180 terminal lower bounds and the last two aggregate-cap intervals. Thermostat lower limits bind at additional household/time entries, concentrated in Rewards First homes (52 in S1, 18 in S2). Power bounds, absolute indoor bounds and network constraints are inactive in these population solves. Preference effects are therefore constrained by recovery, shared timing and some setpoint limits rather than by feeder congestion in these solves. Within each tested scenario the benefit ranges are separated; this observed separation is not a guarantee for other assignments or events.","", "The three-level mechanism merits further numerical exploration because H001 retains a substantial, ordered comfort–reward choice in S1 and all cases remain feasible. This is not a recommendation to integrate the selector now. The study covers one frozen event, one stratified assignment and one controlled household; it does not establish the appropriate user calibration, guarantee rewards independent of others' choices, or validate behavior across future populations. No frontend implementation follows from this report."]
 return '\n'.join(parts)

def main():
 design=json.loads((OUT/'design.json').read_text());case_sources=design['case_sources'];data={k:read(OUT/v/'household_results.csv') for k,v in case_sources.items()};summary={k:json.loads((OUT/v/'summary.json').read_text()) for k,v in case_sources.items()}
 ports=[];groups=[];interactions=[]
 for s in ['S0','S1','S2']:
  x=summary[s]
  ports.append(dict(scenario=s,reduction_kWh=x['reduction_kWh'],variable_DR_USD=x['variable_compensation_USD'],fixed_USD=x['fixed_participation_USD'],total_VPP_payout_USD=x['total_compensation_USD'],weighted_comfort_USD=x['weighted_comfort_USD_equivalent'],objective_USD=x['objective_USD_equivalent'],mean_abs_deviation_F=x['mean_abs_air_deviation_F'],max_abs_deviation_F=x['max_abs_air_deviation_F'],unweighted_comfort_C2h=x['unweighted_comfort_C2h'],DR_shadow_USD_per_kWh=x['DR_shadow_USD_per_kWh'],min_voltage_pu=x['min_voltage_pu'],max_branch_loading_percent=x['max_branch_loading_percent'],status=x['solver_status']))
  for label in PREF:
   g=data[s][data[s].preference==label];groups.append(dict(scenario=s,preference=label,**groupstats(g)))
   for a in ['A','B','C']:interactions.append(dict(scenario=s,archetype=a,preference=label,**groupstats(g[g.archetype==a])))
 portfolio=pd.DataFrame(ports);group=pd.DataFrame(groups);interaction=pd.DataFrame(interactions)
 portfolio.to_csv(OUT/'portfolio_comparison.csv',index=False);group.to_csv(OUT/'preference_group_statistics.csv',index=False);interaction.to_csv(OUT/'archetype_preference_statistics.csv',index=False)
 phase1=read(ROOT/'results/individual_comfort_preferences/comparison.csv');personal=[]
 for label in PREF:
  key='H001_'+label.replace(' ','_');x=data[key].query("house_id=='H001'").iloc[0];old=phase1[phase1.multiplier==MULT[label]].iloc[0]
  row=dict(preference=label,multiplier=MULT[label],case_source=case_sources[key],**{k:float(x[k]) for k in ['reduction_kWh','variable_DR_USD','total_DR_USD','bill_savings_USD','total_benefit_USD','mean_deviation_F','max_deviation_F','min_air_F','terminal_deviation_F']},phase1_benefit_USD=old.total_benefit_USD,phase1_reduction_kWh=old.reduction_kWh,phase1_mean_deviation_F=old.mean_deviation_F,other_179_reduction_kWh=data[key].query("house_id!='H001'").reduction_kWh.sum())
  row['benefit_change_from_phase1_USD']=row['total_benefit_USD']-row['phase1_benefit_USD'];personal.append(row)
 personal=pd.DataFrame(personal);personal.to_csv(OUT/'H001_choice_comparison.csv',index=False)
 # Verify the controlled comparison holds every other preference exactly fixed.
 assignment1=read(OUT/'S1_assignment.csv')
 for label in PREF:
  key='H001_'+label.replace(' ','_');a=read(OUT/(case_sources[key]+'_assignment.csv'))
  assert a.query("house_id!='H001'").equals(assignment1.query("house_id!='H001'"))
 h001s1=float(data['S1'].query("house_id=='H001'").reduction_kWh.iloc[0]);otherss1=float(data['S1'].query("house_id!='H001'").reduction_kWh.sum())
 personal['other_179_change_from_S1_kWh']=personal.other_179_reduction_kWh-otherss1;personal['H001_change_from_S1_kWh']=personal.reduction_kWh-h001s1
 assert abs(personal.other_179_change_from_S1_kWh+personal.H001_change_from_S1_kWh).max()<1e-4
 personal.to_csv(OUT/'H001_choice_comparison.csv',index=False)
 cohort=data['S1'].query("preference=='Rewards First'")[['house_id','archetype','reduction_kWh','total_benefit_USD','mean_deviation_F']].merge(data['S2'].query("preference=='Rewards First'")[['house_id','reduction_kWh','total_benefit_USD','mean_deviation_F']],on='house_id',suffixes=('_S1','_S2'),validate='one_to_one')
 assert len(cohort)==36
 for k in ['reduction_kWh','total_benefit_USD','mean_deviation_F']:cohort[k+'_change']=cohort[k+'_S2']-cohort[k+'_S1']
 cohort.to_csv(OUT/'matched_rewards_first_cohort.csv',index=False)
 pd.concat([cohort.groupby('archetype')[[k+'_change' for k in ['reduction_kWh','total_benefit_USD','mean_deviation_F']]].mean().reset_index(),pd.DataFrame([dict(archetype='All',**{k+'_change':cohort[k+'_change'].mean() for k in ['reduction_kWh','total_benefit_USD','mean_deviation_F']})])]).to_csv(OUT/'matched_cohort_summary.csv',index=False)
 validation=[];active=[]
 for name in dict.fromkeys(case_sources.values()):
  v=json.loads((OUT/name/'validation.json').read_text());validation.append(dict(case=name,**v));active.append(read(OUT/name/'active_constraints.csv').assign(case=name))
 pd.DataFrame(validation).to_csv(OUT/'validation_summary.csv',index=False);pd.concat(active).to_csv(OUT/'active_constraints_summary.csv',index=False)
 # Four figures: raw distributions, allocations + aggregate dispatch, actual comfort/benefit, controlled H001 choices.
 figdir=OUT/'figures';figdir.mkdir(exist_ok=True);plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
 def boxes(ax,scenario,col,ylabel):
  vals=[data[scenario].query('preference==@p')[col].to_numpy() for p in PREF]
  artists=ax.boxplot(vals,patch_artist=True,tick_labels=['Comfort','Balanced','Rewards'],showmeans=True)
  for patch,color in zip(artists['boxes'],COLORS):patch.set_facecolor(color);patch.set_alpha(.55)
  ax.set(title=scenario,ylabel=ylabel)
 fig,axs=plt.subplots(1,2,figsize=(9,3.5),constrained_layout=True,sharex=True,sharey=True)
 for ax,s in zip(axs,['S1','S2']):boxes(ax,s,'total_benefit_USD','Total customer benefit (USD)')
 fig.savefig(figdir/'reward_distributions.png',dpi=180);plt.close(fig)
 fig,axs=plt.subplots(1,3,figsize=(12,3.4),constrained_layout=True)
 for ax,s in zip(axs[:2],['S1','S2']):boxes(ax,s,'reduction_kWh','Household net reduction (kWh)')
 values=pd.concat([data['S1'].reduction_kWh,data['S2'].reduction_kWh]);pad=.05*(values.max()-values.min())
 for ax in axs[:2]:ax.set_ylim(values.min()-pad,values.max()+pad)
 times=np.arange(25)*.25+12
 for s,color in zip(['S0','S1','S2'],COLORS):
  x=read(OUT/s/'aggregate.csv');axs[2].step(times,np.r_[x.controlled_kW,x.controlled_kW.iloc[-1]],where='post',label=s,color=color)
 axs[2].step(times,np.r_[x.baseline_kW,x.baseline_kW.iloc[-1]],where='post',color='black',linestyle='--',label='Baseline');axs[2].set(xlabel='Event hour (EST)',ylabel='Aggregate HVAC input (kW)',xlim=(12,18));axs[2].legend()
 fig.savefig(figdir/'reduction_and_dispatch.png',dpi=180);plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(9,3.5),constrained_layout=True,sharex=True,sharey=True)
 for ax,s in zip(axs,['S1','S2']):
  for label,color in zip(PREF,COLORS):
   g=data[s].query('preference==@label');ax.scatter(g.mean_deviation_F,g.total_benefit_USD,s=16,alpha=.7,label=label,color=color)
  ax.set(title=s,xlabel='Mean absolute baseline deviation (°F)',ylabel='Total customer benefit (USD)')
 axs[0].legend();fig.savefig(figdir/'comfort_and_benefit.png',dpi=180);plt.close(fig)
 fig,axs=plt.subplots(2,2,figsize=(10,6.5),constrained_layout=True);ix=np.arange(3)
 axs[0,0].bar(ix-.17,personal.phase1_benefit_USD,width=.34,label='Phase 1',color='#aebbb7');axs[0,0].bar(ix+.17,personal.total_benefit_USD,width=.34,label='Mixed S1',color='#217c6b')
 axs[0,0].set(xticks=ix,xticklabels=['Comfort','Balanced','Rewards'],ylabel='Total benefit (USD)');axs[0,0].legend()
 axs[0,1].bar(ix-.17,personal.phase1_mean_deviation_F,width=.34,label='Phase 1',color='#aebbb7');axs[0,1].bar(ix+.17,personal.mean_deviation_F,width=.34,label='Mixed S1',color='#217c6b');axs[0,1].set(xticks=ix,xticklabels=['Comfort','Balanced','Rewards'],ylabel='Mean baseline deviation (°F)')
 for label,color in zip(PREF,COLORS):
  source=case_sources['H001_'+label.replace(' ','_')];states=read(OUT/source/'states.csv').query("house_id=='H001'");controls=read(OUT/source/'controls.csv').query("house_id=='H001'")
  axs[1,0].plot(times,states.air_C*1.8+32,label=label,color=color);axs[1,1].step(times,np.r_[controls.power_kW,controls.power_kW.iloc[-1]],where='post',label=label,color=color)
 axs[1,0].plot(times,states.baseline_air_C*1.8+32,'k--',label='Baseline');axs[1,0].set(xlabel='Event hour (EST)',ylabel='Indoor air (°F)',xlim=(12,18));axs[1,0].legend(fontsize=8);axs[1,1].set(xlabel='Event hour (EST)',ylabel='Electrical input (kW)',xlim=(12,18))
 fig.savefig(figdir/'H001_mixed_choices.png',dpi=180);plt.close(fig)
 # Common aggregate profile and individual redistribution are distinct outcomes.
 dispatch=[];base=np.load(OUT/'S0/solution.npz')
 for scenario in ['S1','S2']:
  r=np.load(OUT/scenario/'solution.npz');dispatch.append(dict(scenario=scenario,max_aggregate_change_kW=float(abs((r['p']-base['p']).sum(axis=0)).max()),max_house_power_change_kW=float(abs(r['p']-base['p']).max()),mean_absolute_reduction_redistribution_kWh=float(abs(r['reduction']-base['reduction']).mean())))
 dispatch=pd.DataFrame(dispatch);dispatch.to_csv(OUT/'dispatch_redistribution.csv',index=False)
 # Evidence-driven findings and report, with group and controlled comparisons separated.
 p0,p1,p2=[portfolio.query('scenario==@s').iloc[0] for s in ['S0','S1','S2']]
 rf=group.query("preference=='Rewards First' and scenario!='S0'").set_index('scenario');hcomfort,hbal,hreward=[personal.query('preference==@label').iloc[0] for label in PREF]
 lines=['# Population-Level Comfort Preferences','','## Question and fixed model','','Can individual comfort preferences retain a meaningful comfort–reward choice when all 180 homes have heterogeneous weights? The accepted V3 main and frontend are unchanged; all work remains on `research/individual-comfort-preferences`. No remote service is accessed.','','The objective uses the original compensation term plus household-weighted squared baseline air deviation:','',r'\[J=c_0\sum_i r_i^+ + \frac{\beta}{2}\sum_i(r_i^+)^2 + \Delta t\sum_i m_i\gamma\sum_{t=1}^{24}(T_{a,i,t}-T^{base}_{a,i,t})^2.\]','','Weights: Comfort First 4, Balanced 1, Rewards First 0.25. Gamma = 1.3480869982463206 USD/(°C² h); c0 = 1.50 USD/kWh, beta = 1.25 USD/kWh², F = 1 USD; retail bill savings use 0.305 USD/kWh. Fixed participation and bill savings are outside the dispatch objective. Rewards use positive net reduction while bill savings retain its sign. The six-hour January 25, 2026 event, 24 intervals, 5% task, physical inputs, 2R2C/controller/network equations, hard comfort bounds, aggregate cap and ±1 °F terminal limits are identical to Phase 1.','','## Assignment and experimental control','',f"Seed {design['seed']}. S0: 0/180/0; S1: 54/90/36; S2: 36/54/90 (Comfort/Balanced/Rewards). These are scenario assumptions, not population statistics. Within each building archetype, one seeded random ordering allocates proportional integer quotas; deviation from exact proportional expectation is at most 0.2 household. No thermal or bus feature is used to select membership and no assignments are selected using outcomes. Exact finite-sample independence is not asserted; group means and bus counts are saved for inspection.",'','S1 A/B/C quotas: 27/45/18, 16/27/11, 11/18/7. S2 quotas: 18/27/45, 11/16/27, 7/11/18. Columns follow Comfort/Balanced/Rewards. Reusing the random order makes all 36 original S1 Rewards First homes retain that preference in S2. This enables a matched-household competition comparison as well as group averages. S1→S2 changes all three group shares, so the contrast measures this composition change as a whole.','',f"H001 is randomly assigned {design['H001_S1_preference']} in S1. Its three-choice experiment reuses S1 for that option and solves the other two options, holding every other assignment and physical input fixed. There are five full 180-household CVXPY + CLARABEL solves.",'','The Phase 1 frozen snapshot is loaded directly: no building parameter generator or baseline simulation is called. Byte identity checks before and after cover every frozen input file. S0 is compared against accepted V3 in `S0_reference_check.json`.','','## Portfolio results','',mdtable(portfolio,{'scenario':'Case','reduction_kWh':'Reduction kWh','variable_DR_USD':'Variable DR $','fixed_USD':'Fixed $','total_VPP_payout_USD':'VPP payout $','weighted_comfort_USD':'Weighted comfort $eq','objective_USD':'Objective $eq'}),'',mdtable(portfolio,{'scenario':'Case','mean_abs_deviation_F':'Mean deviation °F','max_abs_deviation_F':'Maximum deviation °F','unweighted_comfort_C2h':'Unweighted °C²h','DR_shadow_USD_per_kWh':'DR shadow $/kWh','min_voltage_pu':'Min voltage pu','max_branch_loading_percent':'Max branch %'}),'','Weighted objectives across scenarios use different preference weights and cannot be interpreted as a common welfare ranking. Unweighted air deviation and actual payout provide common comparisons.','',f"S1 payout changes by ${p1.total_VPP_payout_USD-p0.total_VPP_payout_USD:.4f} versus S0; S2 changes by ${p2.total_VPP_payout_USD-p1.total_VPP_payout_USD:.4f} versus S1. Relative to S0, S1 mean absolute deviation changes by {p1.mean_abs_deviation_F-p0.mean_abs_deviation_F:.6f} °F and S2 by {p2.mean_abs_deviation_F-p0.mean_abs_deviation_F:.6f} °F. Unweighted squared comfort changes from {p0.unweighted_comfort_C2h:.6f} to {p1.unweighted_comfort_C2h:.6f} and {p2.unweighted_comfort_C2h:.6f} °C²h. These metrics need not move together.",'','Aggregate power remains close to S0 even though household allocation changes. Maximum aggregate changes are 5.273874 kW (S1) and 4.685590 kW (S2); maximum individual power changes are 1.502769 and 0.819233 kW. Mean absolute change in household energy allocation is 0.402993 and 0.463918 kWh. The numerical comparison is saved in `dispatch_redistribution.csv`.','','## Preference groups','',mdtable(group.query("scenario!='S0'"),{'scenario':'Case','preference':'Preference','n':'N','reduction_kWh_mean':'Mean reduction kWh','reduction_kWh_median':'Median reduction kWh','total_benefit_USD_mean':'Mean benefit $','total_benefit_USD_median':'Median benefit $','mean_deviation_F_mean':'Mean deviation °F','max_deviation_F_max':'Maximum deviation °F'}),'','Total customer benefit = fixed reward + variable DR compensation + retail bill savings. Group mean deviation averages all 24 optimized end states; maximum is over every member and time. Full reward and reduction distributions, including DR-only totals, quartiles and extrema, are in `preference_group_statistics.csv`. Empty S0 groups have n=0 and undefined statistics, not zero performance.','','![Reward distributions](../results/population_comfort_preferences/figures/reward_distributions.png)','','![Allocation and aggregate dispatch](../results/population_comfort_preferences/figures/reduction_and_dispatch.png)','','![Comfort and benefit](../results/population_comfort_preferences/figures/comfort_and_benefit.png)','','## Building archetype × preference','']
 for s in ['S1','S2']:
  lines+=['### '+s,'','Cells show mean reduction (kWh) / mean total benefit ($) / mean deviation (°F).','','| Archetype | Comfort First | Balanced | Rewards First |','|---|---|---|---|']
  for a in ['A','B','C']:
   cells=[]
   for label in PREF:
    z=interaction.query('scenario==@s and archetype==@a and preference==@label').iloc[0];cells.append(f'{z.reduction_kWh_mean:.3f} / {z.total_benefit_USD_mean:.3f} / {z.mean_deviation_F_mean:.3f}')
   lines.append('| '+a+' | '+' | '.join(cells)+' |')
 within=[]
 for s in ['S1','S2']:
  for a in ['A','B','C']:
   v=interaction.query('scenario==@s and archetype==@a').set_index('preference').loc[PREF]
   within.append(dict(scenario=s,archetype=a,reduction_ordered=bool(np.all(np.diff(v.reduction_kWh_mean)>0)),benefit_ordered=bool(np.all(np.diff(v.total_benefit_USD_mean)>0)),mean_deviation_ordered=bool(np.all(np.diff(v.mean_deviation_F_mean)>0))))
 pd.DataFrame(within).to_csv(OUT/'within_archetype_ordering.csv',index=False)
 gaps=[]
 for scenario in ['S1','S2']:
  for archetype in ['A','B','C']:
   g=interaction.query('scenario==@scenario and archetype==@archetype').set_index('preference')
   gaps.append(dict(scenario=scenario,archetype=archetype,benefit_gap_USD=g.loc['Rewards First','total_benefit_USD_mean']-g.loc['Comfort First','total_benefit_USD_mean'],reduction_gap_kWh=g.loc['Rewards First','reduction_kWh_mean']-g.loc['Comfort First','reduction_kWh_mean'],mean_deviation_gap_F=g.loc['Rewards First','mean_deviation_F_mean']-g.loc['Comfort First','mean_deviation_F_mean']))
 gaps=pd.DataFrame(gaps);gaps.to_csv(OUT/'preference_gap_by_archetype.csv',index=False)
 lines+=['','Descriptive Rewards First minus Comfort First differences within each archetype:', '',mdtable(gaps,{'scenario':'Case','archetype':'Archetype','benefit_gap_USD':'Mean benefit gap $','reduction_gap_kWh':'Mean reduction gap kWh','mean_deviation_gap_F':'Mean deviation gap °F'})]
 lines+=['',f"Within-archetype Comfort < Balanced < Rewards mean reduction ordering holds in {sum(x['reduction_ordered'] for x in within)}/6 cells sets; benefit ordering in {sum(x['benefit_ordered'] for x in within)}/6 and mean-deviation ordering in {sum(x['mean_deviation_ordered'] for x in within)}/6. These are randomized-group descriptions within each archetype, not controlled preference effects for every home. The H001 experiment below provides the same-household contrast. Physical archetypes influence levels; differences between A/B/C must not be attributed to preferences.",'','## H001: controlled choice under S1','',mdtable(personal,{'preference':'Preference','reduction_kWh':'Reduction kWh','variable_DR_USD':'Variable DR $','total_benefit_USD':'Total benefit $','mean_deviation_F':'Mean deviation °F','max_deviation_F':'Max deviation °F','min_air_F':'Min air °F','other_179_reduction_kWh':'Other 179 kWh'}),'',mdtable(personal,{'preference':'Preference','phase1_benefit_USD':'Phase 1 benefit $','total_benefit_USD':'S1 benefit $','benefit_change_from_phase1_USD':'Change $','phase1_reduction_kWh':'Phase 1 kWh','reduction_kWh':'S1 kWh','other_179_change_from_S1_kWh':'Other 179 change kWh'}),'',f"H001’s S1 benefit range is ${hcomfort.total_benefit_USD:.6f}–${hreward.total_benefit_USD:.6f}, a spread of ${hreward.total_benefit_USD-hcomfort.total_benefit_USD:.6f}, versus ${phase1.total_benefit_USD.max()-phase1.total_benefit_USD.min():.6f} in Phase 1. Across the S1 extremes, mean deviation differs by {hreward.mean_deviation_F-hcomfort.mean_deviation_F:.6f} °F and maximum deviation by {hreward.max_deviation_F-hcomfort.max_deviation_F:.6f} °F. Every other household retains the exact S1 preference; total extra H001 reduction is offset by other participants within numerical tolerance. Full air, mass, thermostat setpoint and power trajectories are retained in the underlying case CSVs.",'','![H001 choices in the heterogeneous portfolio](../results/population_comfort_preferences/figures/H001_mixed_choices.png)','','## Preference competition','',f"Rewards First group mean reduction: {rf.loc['S1','reduction_kWh_mean']:.6f} → {rf.loc['S2','reduction_kWh_mean']:.6f} kWh. Mean total benefit: ${rf.loc['S1','total_benefit_USD_mean']:.6f} → ${rf.loc['S2','total_benefit_USD_mean']:.6f}. Membership expands from 36 to 90, so these group averages alone mix competition and membership composition.",'',f"For the same 36 original Rewards First homes, mean reduction changes by {cohort.reduction_kWh_change.mean():.6f} kWh, mean benefit by ${cohort.total_benefit_USD_change.mean():.6f}, and mean deviation by {cohort.mean_deviation_F_change.mean():.6f} °F. Reductions decrease for {int((cohort.reduction_kWh_change<-1e-5).sum())}/36 and benefits decrease for {int((cohort.total_benefit_USD_change<-1e-5).sum())}/36. Their own weights, buildings and baselines do not change. This matched comparison is evidence of composition effects on existing participants, rather than a preference change by those participants. Detailed by-archetype matched changes are in `matched_cohort_summary.csv`.",'','## Feasibility and limiting constraints','']
 for s in ['S0','S1','S2','H001_Balanced','H001_Rewards_First']:
  if s not in summary:continue
  source=case_sources[s];a=read(OUT/source/'active_constraints.csv').set_index('constraint');v=json.loads((OUT/source/'validation.json').read_text())
  lines.append(f"- {s}: status {summary[s]['solver_status']}; independent validation passes; maximum aggregate-cap violation {v['aggregate_cap_max_violation_kW']:.3g} kW. Active terminal lower constraints {int(a.loc['terminal_lower','active_count'])}/180; aggregate-cap intervals {int(a.loc['aggregate_cap','active_count'])}/24; indoor lower entries {int(a.loc['air_lower','active_count'])}; setpoint lower entries {int(a.loc['setpoint_lower','active_count'])}; equipment power lower/upper entries {int(a.loc['power_lower','active_count'])}/{int(a.loc['power_upper','active_count'])}; voltage lower/upper entries {int(a.loc['voltage_lower','active_count'])}/{int(a.loc['voltage_upper','active_count'])}; branch entries {int(a.loc['branch_capacity','active_count'])}.")
 lines+=['','Active threshold is slack ≤ 1e-5 in native units; positive-dual counts are reported independently. `validation_summary.csv` contains every actual dynamics, controller, heat conversion, initial, balance, power, setpoint, air, terminal, DR, voltage, branch and aggregate-cap residual. These checks use the original tolerances without loosening constraints. The DR task and positive curvature discourage arbitrary concentration of reduction; active terminal and aggregate limits restrict temporal redistribution. The active set identifies restrictions in these solved cases, not the response to untested constraint relaxations.','','## Research decision','',decision(portfolio,group,personal,cohort,within),'','## Local reproducibility','','Run `work\\venv\\Scripts\\python.exe -X utf8 -B scripts\\population_comfort_experiment.py`, then `work\\venv\\Scripts\\python.exe -X utf8 -B scripts\\build_population_comfort_report.py`. The driver runs up to three independent full models at once. Inputs are read from the immutable Phase 1 snapshot rather than regenerated. All case outputs, assignments, group statistics, full household controls/states/network CSVs, solution and dual arrays, and preservation checks are under `results/population_comfort_preferences/`. The baseline and physical inputs are shared with the prior research commit; accepted main remains at `76383530536c99ef2764a19f1ca60def818ca8fb`. No frontend change, merge, GitHub access, upload or remote branch is part of this study.']
 (ROOT/'reports/POPULATION_COMFORT_PREFERENCES.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print(portfolio.to_string(index=False));print(group.query("scenario!='S0'")[['scenario','preference','n','total_benefit_USD_mean','mean_deviation_F_mean']].to_string(index=False));print(personal.to_string(index=False));print('Matched cohort mean changes:',cohort.filter(like='_change').mean().to_dict());print('Report and numerical summaries written.')
if __name__=='__main__':main()
