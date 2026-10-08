"""Read-only plotting of existing accepted results. No model/optimizer imports."""
import os,csv,json,hashlib,shutil
from pathlib import Path
from datetime import datetime
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research';PACK=ROOT/'figures'
MAIN=PACK/'MAIN';BACKUP=PACK/'BACKUP'
MAIN.mkdir(parents=True,exist_ok=True);BACKUP.mkdir(parents=True,exist_ok=True)
os.environ['MPLCONFIGDIR']=str(ROOT/'.cache/matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':15,'axes.labelsize':12,
 'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':200,'svg.fonttype':'none',
 'lines.linewidth':2,'axes.titlelocation':'left','axes.titlepad':15,'figure.facecolor':'white','axes.facecolor':'white'})
COL={'Fixed':'#65717c','Simple':'#c38919','Rolling MPC':'#2467a8'}
LS={'Fixed':':','Simple':'--','Rolling MPC':'-'}
figures=[]
def source_path(name):
 return ROOT/name.replace('MIDTERM_OPTIMIZER_FREEZE/','') if name.startswith('MIDTERM_OPTIMIZER_FREEZE/') else OUT/name
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source_names=['COLD_MINIMUM_TIMING_SWEEP.csv','WEATHER_PHASE_SWEEP.csv','COMFORT_MATCHED_TIMING_VALUE.csv',
 'PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv','EVENT_ALIGNED_MPC_COMPARISON.csv',
 'FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md','FROZEN_WEATHER_TRAJECTORY_AUDIT.md',
 'COLD_MINIMUM_TIMING_SWEEP_REPORT.md','COMFORT_MATCHED_TIMING_VALUE_REPORT.md',
 'COLD_MINIMUM_DELTA_PEAK.png','COMFORT_MATCHED_H5_TIN.png','COMFORT_MATCHED_PORTFOLIO_PEAK.png','WEATHER_TRAJECTORY_12H.png']
protected=[p for p in (ROOT/'runtime').rglob('*') if p.is_file()]+[OUT/n for n in source_names]
archive=OUT/'cold-snap-heat-pump-mpc'
if archive.exists():protected += [p for p in archive.rglob('*') if p.is_file() and '.git' not in p.parts]
before={str(p):sha(p) for p in protected}
def read(name):
 with (OUT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
sweep=read('COLD_MINIMUM_TIMING_SWEEP.csv');wx=read('WEATHER_PHASE_SWEEP.csv');matched=read('COMFORT_MATCHED_TIMING_VALUE.csv')
audit=read('PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv');aligned=read('EVENT_ALIGNED_MPC_COMPARISON.csv')
S={(r['scenario'],r['strategy']):r for r in sweep if r['record_type']=='summary'}
M={r['scenario']:r for r in matched if r['record_type']=='comparison_summary'}
E={r['strategy']:r for r in aligned if r['record_type']=='summary'}
f=lambda r,k:float(r[k])
cfg=json.loads((ROOT/'config/midterm_config.json').read_text(encoding='utf-8'))
expected=json.loads((ROOT/'results/MIDTERM_EXPECTED_RESULTS.json').read_text(encoding='utf-8'))
def trajectories(rows,c,strategy):
 selected=[r for r in rows if r['record_type']=='executed_interval' and r['scenario']==c and r['strategy']==strategy]
 tin=np.zeros(25);hp=np.zeros(24);individual={};mse=0;peakcost=0
 for h in ['A','B','C','D']:
  x=sorted([r for r in selected if r['house_id']==h],key=lambda r:int(r['step']));assert len(x)==24
  weight=f(x[0],'population_weight');t=np.array([f(x[0],'indoor_start_c')]+[f(r,'indoor_end_c') for r in x]);p=np.array([f(r,'heating_power_kw') for r in x])
  tin+=weight*t;hp+=weight*p;individual[h]=t
  mse+=weight*np.mean((t[1:]-21)**2);peakcost+=.4*weight*max(p)/cfg['p_ref_kw'][h]
  assert np.isfinite(t).all() and np.isfinite(p).all()
 return {'tin':tin,'hp':hp,'individual':individual,'rms':np.sqrt(mse),'peak_component':peakcost,'comfort_component':.6*mse}
H0={st:trajectories(sweep,'H0',st) for st in COL}
for st,tr in H0.items():
 assert abs(tr['rms']-f(S['H0',st],'rms_c'))<1e-12
 assert abs(max(tr['hp'])-f(S['H0',st],'heating_peak_kw_per_house'))<1e-12
 for h,t in tr['individual'].items():assert np.max(np.abs(t-np.array(expected['executed'][st][h]['indoor_temperature'])))<1e-12
W={c:sorted([r for r in wx if r['scenario']==c],key=lambda r:int(r['step'])) for c in ['H0','H3','H4','H5','H7','H8','H9']}
bg0=np.array([f(r,'background_kw_per_house') for r in W['H0'][:24]])
for st,tr in H0.items():
 tr['portfolio']=tr['hp']+bg0
 assert abs(max(tr['portfolio'])-f(S['H0',st],'portfolio_peak_kw_per_house'))<1e-12
 assert abs(tr['peak_component']-f(S['H0',st],'peak_component'))<1e-12
 assert abs(tr['comfort_component']-f(S['H0',st],'comfort_component'))<1e-12
H5={st:trajectories(matched,'H5',st) for st in ['SimpleMatched','Rolling MPC']}
bg5=np.array([f(r,'background_kw_per_house') for r in W['H5'][:24]])
for st,tr in H5.items():
 prefix='simple' if st=='SimpleMatched' else 'rolling';tr['portfolio']=tr['hp']+bg5
 assert abs(tr['rms']-f(M['H5'],prefix+'_rms_c'))<1e-12
 assert abs(max(tr['portfolio'])-f(M['H5'],prefix+'_portfolio_peak_kw_per_house'))<1e-12
CORE={'Fixed':trajectories(sweep,'H5','Fixed'),'Simple':H5['SimpleMatched'],'Rolling MPC':H5['Rolling MPC']}
CORE['Fixed']['portfolio']=CORE['Fixed']['hp']+bg5
DISPLAY={'Fixed':'Fixed','Simple':'Comfort-matched Simple','Rolling MPC':'Rolling MPC'}
assert all(abs(f(M[c],'matching_error_c'))<.001 for c in M)
assert len(audit)==96 and all(r['simple_feasible']=='True' and r['mpc_feasible']=='True' and f(r,'objective_gap') < -f(r,'objective_tolerance') for r in audit)

def new(size=(11,6.2)):
 return plt.subplots(figsize=size,layout='constrained')
def save(fig,name,backup=False):
 folder=BACKUP if backup else MAIN
 fig.savefig(folder/(name+'.png'));fig.savefig(folder/(name+'.svg'));plt.close(fig)
 figures.append(('BACKUP' if backup else 'MAIN',name))
def h0_axis(ax,boundary=True):
 ax.set_xlim(0,6);ax.set_xticks(np.arange(7),[f'{h:02d}:00' for h in range(12,19)])
 ax.set_xlabel('Time (EST)');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
def h5_axis(ax):
 ticks=[0,1.25,2.25,3.25,4.25,5.25,6]
 ax.set_xlim(0,6);ax.set_xticks(ticks,['22:45','00:00','01:00','02:00','03:00','04:00','04:45'])
 ax.set_xlabel('Time (EST; Jan 24 evening to Jan 25 morning)');ax.grid(axis='y',alpha=.18)
def top_legend(ax,ncol=3):ax.legend(loc='upper left',bbox_to_anchor=(0,1.11),ncol=ncol,frameon=False,fontsize=11)

# 01-04 share H5 and the final matched Simple; H0 is backup only.
fig,axs=plt.subplots(2,1,figsize=(11,7.2),sharex=True,gridspec_kw={'height_ratios':[1,2]},layout='constrained');x=np.arange(25)*.25
for ax in axs:
 for st,tr in CORE.items():ax.plot(x,tr['tin'],color=COL[st],linestyle=LS[st],label=DISPLAY[st])
 ax.axhline(21,color='#333333',linestyle=':',linewidth=1)
 ax.axvline(5,color='#555555',linestyle='--',linewidth=1)
 h5_axis(ax)
axs[0].axhline(20,color='#888888',linestyle='--',linewidth=1);axs[0].axhline(22,color='#888888',linestyle='--',linewidth=1)
axs[0].text(5.95,22.04,'Comfort bounds: 20-22 C',ha='right',fontsize=10)
axs[0].set_ylim(19.9,22.2);axs[0].set_ylabel('Full bound range (C)');axs[0].set_xlabel('')
axs[0].set_title('H5 | Indoor temperature response');top_legend(axs[0])
axs[1].set_ylim(20.88,21.10);axs[1].set_ylabel('Weighted indoor temperature (C)')
axs[1].set_title('Detail view | Preference 21 C; cold minimum 03:45',fontsize=13)
save(fig,'01_CONTROL_TEMPERATURE_TRAJECTORIES')

fig,ax=new();x=np.arange(24)*.25
for st,tr in CORE.items():
 p=tr['hp'];k=int(np.argmax(p));t=datetime.fromisoformat(W['H5'][k]['absolute_timestamp_EST']).strftime('%H:%M')
 ax.stairs(p,np.arange(25)*.25,baseline=None,color=COL[st],linestyle=LS[st],label=f'{DISPLAY[st]}: {max(p):.3f} at {t}')
 ax.scatter([k*.25],[max(p)],s=55,marker='o',color=COL[st],zorder=5)
h5_axis(ax);ax.set_ylim(2.8,3.9);ax.set_ylabel('Heating electric power (kW/house)');ax.set_title('H5 | Heating power response')
ax.legend(loc='upper right',frameon=False,fontsize=11);save(fig,'02_CONTROL_POWER_TRAJECTORIES')

fig,ax=new();xx=np.arange(3);peak=[CORE[st]['peak_component'] for st in COL];comfort=[CORE[st]['comfort_component'] for st in COL]
ax.bar(xx,peak,width=.55,color=COL['Rolling MPC'],label='Own-house peak component')
ax.bar(xx,comfort,width=.55,bottom=peak,color=COL['Simple'],label='Comfort component')
for i,(p,c) in enumerate(zip(peak,comfort)):
 ax.text(i,p+c+.012,f'J = {p+c:.5f}',ha='center',fontsize=12)
 ax.text(i,p*.5,f'{p:.4f}',color='white',ha='center',va='center')
 if c>.02:ax.text(i,p+c*.5,f'{c:.4f}',ha='center',va='center')
ax.set_xticks(xx,[DISPLAY[st] for st in COL]);ax.set_ylim(0,.55);ax.set_ylabel('Fixed-6 h unified objective');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
ax.set_title('H5 | Peak-comfort objective decomposition');ax.legend(frameon=False,loc='upper left',ncol=2,fontsize=10)
ax.set_xlabel('Own-house peak + comfort; portfolio peak is a separate metric',fontsize=11)
save(fig,'03_OBJECTIVE_DECOMPOSITION')

fig,ax=new();values=[max(CORE[st]['portfolio']) for st in COL]
ax.bar(np.arange(3),values,color=[COL[st] for st in COL],width=.55)
for i,(st,v) in enumerate(zip(COL,values)):
 ax.text(i,v+.10,f'{v:.5f}',ha='center',fontsize=13)
 if st!='Fixed':ax.text(i,v*.5,f"{100*(1-v/values[0]):.2f}% below Fixed",ha='center',color='white',fontsize=11)
ax.set_xticks(np.arange(3),[DISPLAY[st] for st in COL]);ax.set_ylim(0,4.8);ax.set_ylabel('Residential portfolio peak (kW/house)')
ax.set_title('H5 | Residential portfolio peak');ax.set_xlabel('Background load + population-weighted residential heating load',fontsize=11)
ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);save(fig,'04_PORTFOLIO_PEAK_COMPARISON')

# 05 match statement added; old Simple=.485 is not the comparator.
fig,ax=new();cases=['H3','H4','H5'];y=np.arange(3)
simple=[f(M[c],'simple_portfolio_peak_kw_per_house') for c in cases];rolling=[f(M[c],'rolling_portfolio_peak_kw_per_house') for c in cases]
ax.barh(y-.17,simple,height=.3,color=COL['Simple'],label='Comfort-matched Simple')
ax.barh(y+.17,rolling,height=.3,color=COL['Rolling MPC'],label='Rolling MPC')
for i,(a,b) in enumerate(zip(simple,rolling)):
 ax.text(a+.025,i-.17,f'{a:.5f}',va='center');ax.text(b+.025,i+.17,f'{b:.5f}',va='center')
 ax.text(.12,i+.17,f'Rolling - Simple: {b-a:+.5f}',color='white',va='center',weight='bold')
ax.set_yticks(y,cases);ax.invert_yaxis();ax.set_xlim(0,4.7);ax.set_xlabel('Residential portfolio peak (kW/house)');ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
ax.set_title('Same comfort budget, different timing');ax.legend(loc='upper left',bbox_to_anchor=(0,-.12),ncol=2,frameon=False)
fig.supxlabel('Population RMS match error < 0.001 C in all three scenarios',fontsize=11)
save(fig,'05_COMFORT_MATCHED_TIMING_VALUE')

fig,axs=plt.subplots(2,2,figsize=(11,7.2),sharex=True,sharey=True,layout='constrained')
for ax,h in zip(axs.flat,['A','B','C','D']):
 for st in ['SimpleMatched','Rolling MPC']:
  t=H5[st]['individual'][h];color=COL['Simple'] if st=='SimpleMatched' else COL[st]
  ax.plot(np.arange(25)*.25,t,color=color,linestyle='--' if st=='SimpleMatched' else '-',label='Comfort-matched Simple' if st=='SimpleMatched' else 'Rolling MPC')
  if st=='Rolling MPC':ax.fill_between(np.arange(25)*.25,21.05,t,where=t>21.05,color=color,alpha=.15,interpolate=True,label='Mild preheat: Tin > 21.05 C')
 ax.axhline(21,color='#333333',linewidth=1,linestyle=':',label='Preference: 21 C')
 ax.axvline(5,color='#555555',linewidth=1,linestyle='--',label='Cold minimum: 03:45 EST')
 ax.set_title('H5 | Archetype '+h,fontsize=13);ax.set_xlim(0,6);ax.set_ylim(20.88,21.12)
 ax.set_xticks([0,2,4,6],['22:45','00:45','02:45','04:45']);ax.grid(axis='y',alpha=.15)
handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='outside upper center',ncol=3,fontsize=10,frameon=False)
fig.supxlabel('Time (EST; Jan 24 evening to Jan 25 morning)');fig.supylabel('Indoor temperature (C)')
save(fig,'06_MATCHED_COMFORT_TEMPERATURE_TIMING')

fig,ax=new();tout=np.array([f(r,'Tout_C') for r in W['H0']])
frozen_inputs=json.loads((ROOT/'data/frozen_inputs.json').read_text(encoding='utf-8'))
assert np.array_equal(tout,np.array(frozen_inputs['temperature_c']))
ax.axvspan(0,6,color=COL['Rolling MPC'],alpha=.07);ax.axvspan(6,12,color=COL['Simple'],alpha=.07)
ax.stairs(tout,np.arange(49)*.25,baseline=None,color=COL['Rolling MPC'])
ax.axvline(6,color='#333333',linestyle='--',linewidth=1.3);ax.scatter([0],[tout[0]],color=COL['Rolling MPC'],s=55,zorder=3)
ax.text(.3,-13.9,f'Window minimum: {tout[0]:.2f} C',fontsize=11)
ax.text(3,-.8,'Evaluation',ha='center');ax.text(9,-.8,'Forecast-only extension',ha='center')
ax.set_xlim(0,12);ax.set_ylim(-15,0);ax.set_xticks([0,2,4,6,8,10,12],['12:00','14:00','16:00','18:00','20:00','22:00','24:00'])
ax.set_xlabel('Time (EST; Jan 25, 2026)');ax.set_ylabel('Outdoor temperature (C)');ax.set_title('H0 | Coldest at the window start, then warming');ax.grid(axis='y',alpha=.18)
save(fig,'07_H0_WEATHER_CONTEXT',True)

# 08 remove H0 reference according to the user's updated presentation scope.
fig,ax=new((11,5.5));cases=['H3','H4','H5','H7','H8','H9'];hours=np.array([3,4,5,7,8,9]);dp=[f(S[c,'Rolling MPC'],'rolling_minus_simple_peak_kw') for c in cases]
ax.set_xlim(2.6,9.4);ax.set_xticks(hours);ax.grid(axis='y',alpha=.18);ax.axhline(0,color='#333333',linewidth=1)
ax.plot(hours,dp,color=COL['Rolling MPC'],marker='o',linewidth=2,label='H3-H9: overnight phase sweep')
for h,v in zip(hours,dp):ax.annotate(f'{v:+.4f}',(h,v),xytext=(0,10 if v>=0 else -20),textcoords='offset points',ha='center',fontsize=10)
ax.set_ylim(-.095,.095);ax.set_ylabel('Rolling - Simple portfolio peak (kW/house)');ax.set_xlabel('Cold minimum relative hour | Simple fixed at 20.515 C',fontsize=11)
ax.set_title('Cold-minimum position and peak advantage',fontsize=15)
ax.text(.98,.96,'Above zero: Simple has lower peak\nBelow zero: Rolling has lower peak',transform=ax.transAxes,ha='right',va='top',fontsize=10)
ax.legend(loc='lower left',fontsize=9,frameon=False)
save(fig,'08_COLD_MINIMUM_TIMING_SWEEP')

fig,axs=plt.subplots(2,1,figsize=(11,7.2),sharex=True,layout='constrained')
for st,label,color,ls in [('SimpleMatched','Comfort-matched Simple',COL['Simple'],'--'),('Rolling MPC','Rolling MPC',COL['Rolling MPC'],'-')]:
 axs[0].stairs(H5[st]['hp'],np.arange(25)*.25,baseline=None,color=color,linestyle=ls,label=label)
 axs[1].stairs(H5[st]['portfolio'],np.arange(25)*.25,baseline=None,color=color,linestyle=ls,label=label)
 k=int(np.argmax(H5[st]['portfolio']));axs[1].scatter(k*.25,max(H5[st]['portfolio']),s=50,color=color,zorder=3)
 axs[1].annotate(f'{label}\n{max(H5[st]["portfolio"]):.3f} at '+datetime.fromisoformat(W['H5'][k]['absolute_timestamp_EST']).strftime('%H:%M'),(k*.25,max(H5[st]['portfolio'])),xytext=(-10,-45 if st=='SimpleMatched' else -75),textcoords='offset points',ha='right',fontsize=10,color=color)
axs[0].stairs(bg5,np.arange(25)*.25,baseline=None,color=COL['Fixed'],linestyle=':',label='Shared background load')
axs[0].set_ylim(0,3.9);axs[0].set_ylabel('Heating / background (kW/house)');axs[0].set_title('H5 | Residential load + background load')
axs[0].legend(loc='center left',bbox_to_anchor=(.01,.4),frameon=False,ncol=1,fontsize=10)
axs[1].set_ylim(3.1,4.4);axs[1].set_ylabel('Residential portfolio (kW/house)');axs[1].set_title('Portfolio = residential heating + background',fontsize=13)
for ax in axs:h5_axis(ax)
axs[0].set_xlabel('');save(fig,'09_RESIDENTIAL_PLUS_BACKGROUND_LOAD')

fig,ax=new();gap=-np.array([f(r,'objective_gap') for r in audit]);ax.hist(gap,bins=12,color=COL['Rolling MPC'],edgecolor='white')
ax.set_xlim(0,max(gap)*1.1);ax.set_xlabel('Simple candidate J - MPC plan J (positive favors MPC)');ax.set_ylabel('Number of frozen plans')
ax.set_title('H0 | MPC beats the feasible Simple candidate: 96/96')
ax.text(.98,.95,f'Min gap: {min(gap):.5f}\nMax gap: {max(gap):.5f}\nTolerance: 0.000001',transform=ax.transAxes,ha='right',va='top',fontsize=11)
ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);fig.supxlabel('Candidate dominance is not proof of global optimality',fontsize=11)
save(fig,'B01_MPC_OPTIMALITY_AUDIT',True)

fig,ax=new();starts=[12,12.25,15,17,17.75];yy=np.arange(len(starts))
ax.axvspan(12,18,color=COL['Fixed'],alpha=.08);ax.axvline(18,color='#333333',linestyle='--',linewidth=1.5)
for i,start in enumerate(starts):
 end=start+6;ax.plot([start,min(end,18)],[i,i],color=COL['Rolling MPC'],linewidth=8,solid_capstyle='butt')
 if end>18:ax.plot([18,end],[i,i],color=COL['Simple'],linewidth=8,solid_capstyle='butt')
 ax.scatter(start,i,color=COL['Rolling MPC'],s=45,zorder=3)
 ax.text(end+.08,i,f'{int(end):02d}:{int(round((end%1)*60)):02d}',va='center',fontsize=11)
ax.set_yticks(yy,[f'{int(x):02d}:{int(round((x%1)*60)):02d} solve' for x in starts]);ax.invert_yaxis();ax.set_xlim(11.8,24.6)
ax.set_xticks([12,15,18,21,24],['12:00','15:00','18:00','21:00','24:00']);ax.set_xlabel('Time (EST)')
ax.set_title('Rolling forecast; fixed evaluation endpoint')
ax.text(18.15,-.5,'Evaluation ends 18:00',fontsize=11)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([0],[0],color=COL['Rolling MPC'],lw=6,label='Forecast inside evaluation'),Line2D([0],[0],color=COL['Simple'],lw=6,label='Forecast beyond evaluation')],loc='upper left',bbox_to_anchor=(0,-.12),ncol=2,frameon=False)
save(fig,'B02_ROLLING_HORIZON_SCHEMATIC',True)

fig,axs=plt.subplots(1,3,figsize=(12,5),layout='constrained')
for ax,key,label in zip(axs,['j_eval','comfort_rms_c','portfolio_peak_kw'],['Unified J','Comfort RMS (C)','Portfolio peak (kW/house)']):
 vals=[f(E[st],key) for st in ['Rolling MPC','Event-Aligned MPC']]
 ax.bar([0,1],vals,color=[COL['Rolling MPC'],COL['Simple']],width=.55)
 ax.set_xticks([0,1],['Original\nRolling','Event-aligned\nRolling']);ax.set_ylim(0,max(vals)*1.2)
 for i,v in enumerate(vals):ax.text(i,v+max(vals)*.025,f'{v:.5f}',ha='center',fontsize=11)
 ax.set_title(label,fontsize=13);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
fig.suptitle('H0 | Fixed-end alignment changes comfort and J, not peak',fontsize=15)
fig.supxlabel('Previously completed diagnostic counterfactual; no new run',fontsize=11)
save(fig,'B03_EVENT_ALIGNED_COMPARISON',True)

# Durable source map and audience-facing index.
sources={
 '01':('H0 / MIDTERM_OPTIMIZER_FREEZE',['COLD_MINIMUM_TIMING_SWEEP.csv','MIDTERM_OPTIMIZER_FREEZE/results/MIDTERM_EXPECTED_RESULTS.json'],'record_type=executed_interval, scenario=H0; strategy; house_id; step; indoor_start_c; indoor_end_c; population_weight; expected.executed[strategy][house].indoor_temperature','Tin_weighted(k)=sum_i w_i Tin_i(k); boundaries k=0..24. 与冻结 expected arrays 核对。'),
 '02':('H0 / MIDTERM_OPTIMIZER_FREEZE',['COLD_MINIMUM_TIMING_SWEEP.csv','WEATHER_PHASE_SWEEP.csv'],'H0 executed: heating_power_kw, step, population_weight; summary.heating_peak_kw_per_house; weather.absolute_timestamp_EST','P_HP(t)=sum_i w_i P_i(t); argmax/maximum 标注已有 aggregate peak。15min interval-average power 用 stairs，不插值功率。'),
 '03':('H0 / unified fixed-6h fairness evaluator',['COLD_MINIMUM_TIMING_SWEEP.csv','MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json','FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md'],'H0 summary.peak_component, comfort_component, j_eval; executed indoor_end_c, heating_power_kw, population_weight; config.p_ref_kw','Peak=.4 sum_i w_i max_t(P_i)/P_ref_i; Comfort=.6 sum_i w_i mean_24((Tin_i,end-21)/1)^2; J=Peak+Comfort。复算只用于图值核对，Other=0 不绘制。'),
 '04':('H0 / residential portfolio evaluation',['COLD_MINIMUM_TIMING_SWEEP.csv','WEATHER_PHASE_SWEEP.csv'],'H0 executed.heating_power_kw, population_weight; weather.background_kw_per_house; summary.portfolio_peak_kw_per_house, portfolio_peak_reduction_percent','P_port(t)=P_HP(t)+BG(t); peak=max_t P_port(t); reduction=100(1-P_peak_strategy/P_peak_Fixed)。复算核对已有值。'),
 '05':('COMFORT_MATCHED_TIMING_VALUE_REPORT / H3-H5',['COMFORT_MATCHED_TIMING_VALUE.csv','COMFORT_MATCHED_TIMING_VALUE_REPORT.md'],'record_type=comparison_summary; scenario H3,H4,H5; simple_portfolio_peak_kw_per_house; rolling_portfolio_peak_kw_per_house; delta_portfolio_peak_kw_per_house; matching_error_c; Tref_c','直接绘制最终匹配 summary；仅以 Rolling-Simple 差作标签，不搜索或选择 δ。RMS error 全部 <.001 C。'),
 '06':('COMFORT_MATCHED_TIMING_VALUE_REPORT / H5',['COMFORT_MATCHED_TIMING_VALUE.csv','WEATHER_PHASE_SWEEP.csv'],'H5 executed_interval: strategy=SimpleMatched / Rolling MPC; house_id; step; indoor_start_c; indoor_end_c; weather.cold_minimum_interval_EST','各屋 Tin boundaries 0..24 原样画线；preheat 区域 Tin>21.05 C；冷谷 +5h 对应 03:45 EST。没有新模拟。'),
 '07':('FROZEN_WEATHER_TRAJECTORY_AUDIT / H0',['WEATHER_PHASE_SWEEP.csv','MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json','FROZEN_WEATHER_TRAJECTORY_AUDIT.md'],'scenario=H0; Tout_C, step, absolute_timestamp_EST; frozen_inputs.temperature_c','原 48 点数组完全一致；stairs 表示 held 15min input。24:00 是 coverage boundary，不新增第49个观测值。'),
 '08':('COLD_MINIMUM_TIMING_SWEEP_REPORT',['COLD_MINIMUM_DELTA_PEAK.png','COLD_MINIMUM_TIMING_SWEEP.csv','COLD_MINIMUM_TIMING_SWEEP_REPORT.md'],'summary, Rolling MPC, rolling_minus_simple_peak_kw; H3,H4,H5,H7,H8,H9; H0 original reference','PNG 直接复制；SVG 依据相同已有 delta 列重建。ΔPeak=Rolling portfolio maximum-Simple portfolio maximum。Simple 固定20.515 C；不是逐场景 comfort-matched；H0 isolated gray marker。'),
 '09':('COMFORT_MATCHED_TIMING_VALUE_REPORT / H5',['COMFORT_MATCHED_TIMING_VALUE.csv','WEATHER_PHASE_SWEEP.csv'],'H5 executed_interval heating_power_kw, population_weight, step; weather.background_kw_per_house, absolute_timestamp_EST; summary simple/rolling_portfolio_peak_absolute_EST','加权聚合 HP，再加既有 BG；与最终 matched summary 核对。BG 不进 controller。Rolling peak BG=.61251907，Simple peak BG=.60571250 kW/house，前者略高。'),
 'B01':('FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / H0',['PER_CYCLE_SIMPLE_CANDIDATE_AUDIT.csv','FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md'],'objective_gap, j_mpc_recomputed, j_simple_candidate, objective_tolerance, simple_feasible, mpc_feasible; 96 rows','显示 gap=J_Simple-J_MPC=-objective_gap。检查所有96条candidate feasible 且 objective_gap < -tolerance；只是已有审计汇总。'),
 'B02':('H0 frozen rolling-horizon specification',['MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json','MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json','FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md'],'prediction_steps=24, dt_hours=.25, evaluation_steps=24; metadata window start 12:00; 已审计 12:15 起含窗口外未来','纯示意：forecast end=solve time+6h；fixed evaluation end=18:00。只挑5行示意，不是新仿真或 performance data。'),
 'B03':('FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT / existing event-aligned counterfactual',['EVENT_ALIGNED_MPC_COMPARISON.csv','FINAL_MPC_OPTIMALITY_AND_FAIRNESS_AUDIT.md'],'record_type=summary; strategy=Rolling MPC / Event-Aligned MPC; j_eval, comfort_rms_c, portfolio_peak_kw','直接使用已有 summary，未重跑反事实。Same portfolio peak 3.8509962088428873；J .4712997595→.4417156568；RMS .4158097332→.3515549693。')}
purpose={
 '01':('不同策略如何使用温度自由度？','Slide 1 / Control behavior','Fixed保持21，Simple持续setback，Rolling先较暖、中段更深、后段恢复。','Population-weighted Tin 不是 comfort RMS；不能掩盖逐屋最大偏离。','原图四panel/Placeholder标签较密，主讲改为加权一条线，补清晰 bound 标签。'),
 '02':('温度行为怎样改变供暖功率？','Slide 2 / Power consequence','同一H0时间轴显示供暖功率与已有各策略峰值。','是加权住宅供暖电功率，不是 delivered thermal 或全ISO负荷。','原功率图重做 peak/time 标记与统一策略线型。'),
 '03':('总J差异来自peak还是comfort？','Slide 3 / Objective trade-off','H0 Rolling J略低于Simple，但两者J都高于Fixed。','这里是已执行轨迹的common fixed6h scorer；不同于每cycle future local planner评分，也不同于portfolio peak。','没有合适的既有stacked decomposition，基于已审计分项绘制。'),
 '04':('最终portfolio peak怎样变化？','Slide 4 / Portfolio outcome','H0 Simple portfolio peak略低于Rolling，二者均低于Fixed。','Residential portfolio proxy kW/house；绝不是whole ISO-NE system peak。','原总负荷轨迹转换为更直观的三策略peak对比。'),
 '05':('相同comfort预算下是否还有timing value？','Slide 5 / Fair comparison','H3/H4/H5在matched RMS下Rolling均降低portfolio peak。','Dummy / preliminary；同人口RMS并非同逐屋服务、max deviation或endpoint；非forecast独立因果消融。','原paired peak图可读，但缺少图内<.001C matching声明，补充标注并统一字体。'),
 '06':('相同RMS为何可以产生不同功率结果？','Slide 6 / Timing mechanism','H5逐屋显示冷谷前mild preheat和随后偏离，与constant轻微setback不同。','预热定义Tin>21.05；population RMS匹配不要求每屋RMS一致；只提供机制相容证据。','原图缺少明确mild-preheat区域，增加阈值区域和冷谷标注。'),
 '07':('原H0为什么有利于constant setback？','Supplement / Weather context','H0从所选片段最冷点开始，随后回暖。','片段最低不等于真实整夜最低；插值controller inputs，不是15min原始观测。','原图较多source metadata，主讲精简，来源放SOURCE_MAP。'),
 '08':('峰值收益是否随cold-minimum位置单调？','Supplement / Prediction timing sensitivity','H3-H5 Rolling peak更低，H7-H9 Simple更低：非单调。','原Simple=20.515 C，六新场景comfort不匹配；H0不能与六新场景连成同基线。','既有PNG数据/标记/参考隔离均合格，直接复用；补可编辑SVG对应图。'),
 '09':('住宅和background怎样共同形成peak？','Supplement / Portfolio composition','H5住宅侧峰值改善，即使Rolling peak时刻background略高。','controller不知背景；不能说新峰移到更低背景时段。','两panel分开住宅负荷与portfolio，加显示shared BG避免六条线挤同panel。'),
 'B01':('本例solver是否击败指定可行candidate？','Q&A / Solver check','96/96 frozen plans击败可行constant-Simple candidate。','不是全局最优证明，不能推导拼接executed event最优。','将96条CSV已有gap汇总为histogram，不画96根柱。'),
 'B02':('rolling forecast和固定评价窗有何差别？','Q&A / Horizon semantics','12:15起forecast包含18:00之后，evaluation始终止于18:00。','纯示意，不能证明窗口外收益已兑现。','新建presentation schematic；无模拟数据。'),
 'B03':('固定forecast终点改变了什么？','Q&A / Fairness diagnostic','已有event-aligned反事实改善RMS/J，但portfolio peak不变。','已完成的诊断counterfactual，不是新的正式controller或替代freeze结果。','原反事实只有report/CSV，整理为三个简洁指标panel。')}
for fid in ['01','02','03','04']:
 old=sources[fid]
 sources[fid]=('H5 / frozen Fixed + final comfort-matched comparison',
 ['COLD_MINIMUM_TIMING_SWEEP.csv','COMFORT_MATCHED_TIMING_VALUE.csv','WEATHER_PHASE_SWEEP.csv','MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json'],
 'H5 Fixed from timing sweep; H5 SimpleMatched / Rolling MPC from matched CSV. '+old[2].replace('H0','H5').replace('expected.executed[strategy][house].indoor_temperature','matched comparison summary'),old[3].replace('与冻结 expected arrays 核对','与已冻结 H5 comparison summary 核对'))
specific_columns={
 '01':'record_type=executed_interval, scenario=H5; Fixed from sweep / SimpleMatched and Rolling MPC from matched: strategy, house_id, step, indoor_start_c, indoor_end_c, population_weight; weather.absolute_timestamp_EST',
 '02':'同上 H5 execution: heating_power_kw, population_weight, step; matched comparison_summary.simple_heating_peak_kw_per_house / rolling_heating_peak_kw_per_house; sweep Fixed summary.heating_peak_kw_per_house; weather.absolute_timestamp_EST',
 '03':'H5 executed indoor_end_c, heating_power_kw, population_weight; config.p_ref_kw; matched comparison_summary.simple/rolling_peak_component, simple/rolling_comfort_component, simple/rolling_j_eval; sweep H5 Fixed summary对应分项',
 '04':'H5 executed.heating_power_kw, population_weight; weather.background_kw_per_house; matched comparison_summary.simple/rolling_portfolio_peak_kw_per_house; sweep H5 Fixed summary.portfolio_peak_kw_per_house。图示 reduction 由已有峰值相对同场景Fixed复算'}
for fid,columns in specific_columns.items():
 old=sources[fid];sources[fid]=(old[0],old[1],columns,old[3])
purpose['01']=('不同策略如何使用温度自由度？','Slide 1 / Control behavior','H5中Fixed保持21，Matched Simple持续轻微setback，Rolling使用升温与后段偏离。','加权平均Tin不等于comfort RMS；上panel展示20–22 hard bounds，下panel明确放大细节。','用户指定H3-H5作核心，选H5同comfort对照；加入full-bounds + detail视图使微小timing差异可见。')
purpose['02']=('温度行为怎样改变供暖功率？','Slide 2 / Power consequence','同一H5与同一matched对照，Rolling住宅侧峰值降低并改变峰值时序。','加权供暖电功率，不是delivered thermal或全ISO负荷。','改用H5并配套Figure01，重做peak位置与大小标记。')
purpose['03']=('总J差异来自peak还是comfort？','Slide 3 / Objective trade-off','H5匹配后，Rolling J优势主要来自peak component，comfort项近似相同。','common fixed6h scorer不是每cycle future local planner评分，也不是portfolio peak。','改用H5 final matched Simple，补同场景Fixed；小comfort项不人为放大。')
purpose['04']=('最终portfolio peak怎样变化？','Slide 4 / Portfolio outcome','H5 Rolling低于Fixed和Matched Simple；核心比较统一同一场景。','Residential portfolio proxy kW/house，绝不是whole ISO-NE system peak。','按用户修正使用H5同comfort结果，三策略bar从0开始。')
purpose['07']=('早期H0天气是什么？','Backup / Early reference weather','原H0从片段最冷点开始回暖，仅供早期reference背景说明。',purpose['07'][3],purpose['07'][4]+' 按用户修正移到BACKUP。')
purpose['08']=(purpose['08'][0],purpose['08'][1],purpose['08'][2],purpose['08'][3].replace('；H0不能与六新场景连成同基线','；不展示H0'), '原PNG本可复用，但按用户修正移除H0灰色reference点后重画，只留六个真实夜间sweep场景。')
sources['08']=('COLD_MINIMUM_TIMING_SWEEP_REPORT',['COLD_MINIMUM_TIMING_SWEEP.csv','COLD_MINIMUM_TIMING_SWEEP_REPORT.md'],'summary, strategy=Rolling MPC, rolling_minus_simple_peak_kw; H3,H4,H5,H7,H8,H9 only','ΔPeak=Rolling portfolio maximum-Simple portfolio maximum。仅画已有delta；Simple固定20.515 C，未逐场景comfort-matched；按用户修正删除H0 reference。')
index=['# MIDTERM OPTIMIZATION FIGURE PACK\n','仅汇总/重画现有结果；无新实验、无模型/controller/参数变更、无MPC运行。按用户修正以H5作核心，H0仅保留backup。所有时间用EST，所有住宅负荷用kW/house。PNG便于PPT插入，SVG可缩放编辑（DejaVu Sans字体；缺字体时需替换）。\n',
 '## 叙事与推荐\n','核心4张：01 → 02 → 03 → 04（同一个H5、同一Comfort-Matched Simple）。完整6张：01 → 02 → 03 → 04 → 05 → 06（05扩展至H3/H4/H5，06回到H5逐屋timing）。08 / 09 为敏感性及portfolio构成补充。07 / B01 / B02 / B03仅供backup或Q&A。\n',
 'Figure01/02/03/04/06/09使用H5 Matched Simple=20.9455°C；Figure05使用已冻结各场景matched常量。Figure08原始Simple恒定20.515°C，不是同comfort对照。不要在不同场景/服务水平间直接比较绝对峰值。07 H0只作早期reference，不放主讲。\n',
 '## 不建议放入主讲六图\n','- 08：未逐场景comfort-match，容易被误读为纯预测净价值；补充敏感性时必须说明这一点。\n- B01：candidate-dominance审计不是global-optimality证明。\n- B02：时间示意，不是实验收益图。\n- B03：counterfactual diagnostic，不是新的正式控制策略。\n- 旧版debug/原报告图不与本套并列使用，避免色彩、措辞和服务水平重复混用。\n']
mapping=['# SOURCE MAP\n','全部图片仅读取现有文件；plotting script无model/optimizer导入。输入hash附于文末；展示值复算只做已有结果核对。无新研究指标、无重插值或模拟。H0 expected JSON仅用于已有参考轨迹核对与backup天气校验，不作为核心H5曲线来源。\n',f'绘图脚本：[build_midterm_figure_pack.py]({'../scripts/build_midterm_figure_pack.py'})；运行时使用现有本地 Python + NumPy + Matplotlib，无下载、无模型运行。\n']
def link(name):return f'[{name}]({os.path.relpath(source_path(name),PACK).replace(chr(92),chr(47))})'
for folder,name in figures:
 fid=name.split('_')[0];p,slide,message,caveat,reason=purpose[fid];experiment,files,columns,formulas=sources[fid]
 png=folder+'/'+name+'.png';svg=folder+'/'+name+'.svg'
 reuse='New schematic (no experiment)' if fid=='B02' else 'Redrawn from existing data'
 index.append(f'\n## Figure {fid}\n\nFilename: [{name}.png]({png}) · [SVG]({svg})\n\nPurpose: {p}\n\nRecommended slide: {slide}\n\nSource experiment: {experiment}\n\nSource data file: '+', '.join(link(n) for n in files)+f'\n\nWhether reused or redrawn: {reuse}\n\nReason: {reason}\n\nMain message: {message}\n\nCaveat: {caveat}\n\n![Figure {fid}]({png})\n')
 mapping.append(f'\n## Figure {fid} — {name}\n\nSource experiment: {experiment}\n\n读取文件：'+', '.join(link(n) for n in files)+f'\n\n筛选 / columns / arrays：{columns}\n\n复算与公式：{formulas}\n\n解释边界：{caveat}\n')
assert all(sha(Path(p))==v for p,v in before.items())
index.append(f'\n## 保留检查\n\n读取的冻结/历史/本地GitHub archive等 {len(before)} 个原文件执行前后SHA256一致。No missing data。8张MAIN、4张BACKUP，每张PNG+SVG；11张现有数据重绘，B02纯示意。均因用户修正的展示场景/参考范围或具体标注要求重新整理，没有新增实验。STOP: YES。\n')
mapping.append('\n## 输入文件 SHA256\n\n')
for name in source_names+['MIDTERM_OPTIMIZER_FREEZE/config/midterm_config.json','MIDTERM_OPTIMIZER_FREEZE/data/frozen_inputs.json','MIDTERM_OPTIMIZER_FREEZE/results/MIDTERM_EXPECTED_RESULTS.json']:
 mapping.append(f'- {link(name)}: {sha(source_path(name))}\n')
(PACK/'FIGURE_INDEX.md').write_text('\n'.join(index),encoding='utf-8')
(PACK/'SOURCE_MAP.md').write_text('\n'.join(mapping),encoding='utf-8')
for suffix in ['.png','.svg']:
 obsolete=MAIN/('07_H0_WEATHER_CONTEXT'+suffix)
 if obsolete.exists():obsolete.unlink()
print(json.dumps({'pack':str(PACK),'core_case':'H5','main':8,'backup':4,'png':12,'svg':12,'reused_png':[],'protected_files_unchanged':len(before),'audit_min_gap':float(min(gap)),'audit_max_gap':float(max(gap))},ensure_ascii=False))
