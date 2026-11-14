"""Tables, eight presentation figures, and Chinese technical report from solved arrays."""
import json,platform,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .prepare import write_json

def table(df):
 def fmt(x):
  if isinstance(x,(float,np.floating)):return f'{x:.6g}'
  return str(x)
 return '|'+ '|'.join(map(str,df.columns))+'|\n|'+'|'.join(['---']*len(df.columns))+'|\n'+'\n'.join('|'+ '|'.join(fmt(x) for x in row)+'|' for row in df.itertuples(index=False,name=None))

def build(root):
 root=Path(root);tab=root/'results/tables';fig=root/'results/figures';rep=root/'reports';econ=json.loads((root/'config/economic_parameters.json').read_text());s=pd.read_csv(tab/'scenario_summary.csv')
 m=json.loads((tab/'main_5pct/summary.json').read_text());base=np.load(root/'data/processed/heterogeneous/baseline.npz');a=np.load(tab/'main_5pct/solution_arrays.npz');hh=pd.read_csv(tab/'main_5pct/household_summary.csv');pars=pd.read_csv(root/'data/processed/heterogeneous/houses_180.csv');agg=pd.read_csv(tab/'main_5pct/aggregate_timeseries.csv');nocap=pd.read_csv(tab/'comparison_no_cap/aggregate_timeseries.csv') if (tab/'comparison_no_cap/aggregate_timeseries.csv').exists() else None
 plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':125,'savefig.dpi':170})
 files=[]
 def finish(f,name):
  f.tight_layout();f.savefig(fig/(name+'.png'),bbox_inches='tight');plt.close(f);files.append(name+'.png')
 t=12+np.arange(24)/4;ts=12+np.arange(25)/4
 f,ax=plt.subplots(figsize=(9,4.6));ax.step(ts,np.r_[agg.P_base_kW,agg.P_base_kW.iloc[-1]],where='post',color='black',ls='--',label='Normal baseline / cap');ax.step(ts,np.r_[agg.P_control_kW,agg.P_control_kW.iloc[-1]],where='post',lw=2,label='V2 with aggregate cap')
 if nocap is not None:ax.step(ts,np.r_[nocap.P_control_kW,nocap.P_control_kW.iloc[-1]],where='post',alpha=.8,label='Same V2 without cap')
 ax.set(xlabel='Hour EST, 25 Jan 2026 (interval start)',ylabel='Aggregate heat-pump power (kW)',xlim=(12,18));ax.legend();ax.grid(alpha=.2);finish(f,'01_aggregate_power')
 f,ax=plt.subplots(figsize=(8,4));ax.plot(ts,np.r_[0,agg.cumulative_reduction_kWh],marker='o',ms=3);ax.axhline(m['required_kWh'],color='black',ls='--',label=f"5% task: {m['required_kWh']:.2f} kWh");ax.set(xlabel='Hour EST',ylabel='Cumulative net reduction (kWh)');ax.legend();ax.grid(alpha=.2);finish(f,'02_cumulative_reduction')
 f,axes=plt.subplots(1,2,figsize=(10,4));groups=[hh[hh.archetype==k].net_reduction_kWh for k in 'ABC'];axes[0].boxplot(groups,labels=list('ABC'),showmeans=True);axes[0].set(xlabel='Archetype',ylabel='Household net reduction (kWh)');
 for k,color in zip('ABC',['tab:blue','tab:orange','tab:green']):
  sub=hh[hh.archetype==k];axes[1].scatter(sub.R_ao_K_per_kW,sub.net_reduction_kWh,s=18,label=k,color=color,alpha=.8)
 axes[1].set(xlabel='External thermal resistance (K/kW)',ylabel='Household net reduction (kWh)');axes[1].legend(title='Type');finish(f,'03_household_reduction')
 f,axes=plt.subplots(3,3,figsize=(15,9),sharex=True);representatives=[]
 for row,k in enumerate('ABC'):
  ix=hh.index[hh.archetype==k];i=int((hh.loc[ix,'net_reduction_kWh']-hh.loc[ix,'net_reduction_kWh'].median()).abs().idxmin());representatives.append(dict(archetype=k,house_id=hh.house_id.iloc[i],selection='nearest within-type median reduction',net_reduction_kWh=hh.net_reduction_kWh.iloc[i]));axes[row,0].step(ts,np.r_[a['setpoint'][i],a['setpoint'][i,-1]],where='post',label='Command');axes[row,0].axhline(pars.T_normal_C.iloc[i],ls='--',color='black',label='Normal command');axes[row,0].set(ylabel=f'{k}: {hh.house_id.iloc[i]} (deg C)');axes[row,1].plot(ts,a['ta'][i],label='Controlled air');axes[row,1].plot(ts,base['ta'][i],ls='--',color='black',label='Baseline air');axes[row,0].legend(fontsize=9);axes[row,1].legend(fontsize=9)
  axes[row,2].step(ts,np.r_[a['p'][i],a['p'][i,-1]],where='post',label='Controlled HP');axes[row,2].step(ts,np.r_[base['p'][i],base['p'][i,-1]],where='post',ls='--',color='black',label='Baseline HP');axes[row,2].set_ylabel('Electrical power (kW)');axes[row,2].legend(fontsize=9)
 for ax in axes[-1]:ax.set_xlabel('Hour EST')
 axes[0,0].set_title('Thermostat commands');axes[0,1].set_title('Indoor air temperatures');axes[0,2].set_title('Individual heat-pump power');finish(f,'04_representative_temperatures');pd.DataFrame(representatives).to_csv(tab/'representative_households.csv',index=False)
 rref=econ['reference_reduction_kWh'];beta=econ['beta_USD_per_kWh2'];gamma=econ['gamma_USD_per_C2h'];r=np.linspace(0,3*rref,150)
 f,axes=plt.subplots(1,2,figsize=(10,4));axes[0].plot(r,.5+beta*r);axes[0].scatter([rref],[1.]);axes[0].set(xlabel='Positive household net reduction (kWh)',ylabel='Marginal payment (USD/kWh)');axes[1].plot(r,.5*r+.5*beta*r*r);axes[1].set(xlabel='Positive household net reduction (kWh)',ylabel='Total household compensation (USD)');finish(f,'05_compensation_curve')
 grid=s[s.scenario.str.startswith('grid_') | (s.scenario=='main_5pct')].copy();grid['beta_multiplier']=grid.beta/beta;grid['gamma_multiplier']=grid.gamma/gamma;grid.to_csv(tab/'economic_sensitivity.csv',index=False)
 f,ax=plt.subplots(figsize=(8,5));
 for bm,color in zip([.5,1,2],['tab:blue','tab:orange','tab:green']):
  sub=grid[np.isclose(grid.beta_multiplier,bm)].sort_values('gamma');ax.plot(sub.comfort_metric_C2_h,sub.compensation_USD,'o-',color=color,label=f'beta x{bm:g}')
  for rr in sub.itertuples():ax.annotate(f'g x{rr.gamma_multiplier:g}',(rr.comfort_metric_C2_h,rr.compensation_USD),xytext=(4,5),textcoords='offset points',fontsize=8)
 ax.set(xlabel='Unweighted discomfort (deg C squared h)',ylabel='Actual DR compensation (USD)');ax.legend();ax.grid(alpha=.2);finish(f,'06_economic_comfort_tradeoff')
 f,axes=plt.subplots(1,3,figsize=(12,3.7))
 for ax,col,title in zip(axes,['T_normal_C','R_ao_K_per_kW','C_m_kWh_per_K'],['Normal temperature (deg C)','External resistance (K/kW)','Internal capacitance (kWh/K)']):
  for k in 'ABC':ax.hist(pars.loc[pars.archetype==k,col],bins=12,alpha=.5,label=k)
  ax.set(xlabel=title,ylabel='Households')
 axes[0].legend(title='Type');finish(f,'07_household_parameters')
 nodes=pd.read_csv(tab/'main_5pct/node_voltages.csv');branches=pd.read_csv(tab/'main_5pct/branch_flows.csv');f,axes=plt.subplots(1,2,figsize=(11,4));axes[0].plot(t,nodes.groupby('time_index').V_pu.min(),label='Minimum bus voltage');axes[0].axhline(.9,color='red',ls='--',label='Lower bound');axes[0].axhline(1.05,color='gray',ls='--',label='Upper bound');axes[0].set(xlabel='Hour EST',ylabel='Voltage (pu)');axes[0].legend(fontsize=9);axes[1].plot(t,branches.groupby('time_index').loading_percent.max(),label='Maximum branch loading');axes[1].axhline(100,color='red',ls='--',label='Capacity limit');axes[1].set(xlabel='Hour EST',ylabel='Branch loading (%)');axes[1].legend(fontsize=9);finish(f,'08_network_safety')
 # Transparent association summaries: within-type correlations avoid conflating type differences.
 corr=[]
 for k in 'ABC':
  sub=hh[hh.archetype==k]
  for col in ['T_normal_C','R_ao_K_per_kW','C_m_kWh_per_K']:corr.append(dict(archetype=k,parameter=col,Pearson_correlation=float(sub[col].corr(sub.net_reduction_kWh))))
 corr=pd.DataFrame(corr);corr.to_csv(tab/'within_archetype_correlations.csv',index=False)
 typ=hh.groupby('archetype').agg(count=('house_id','size'),mean_reduction_kWh=('net_reduction_kWh','mean'),std_reduction_kWh=('net_reduction_kWh','std'),min_reduction_kWh=('net_reduction_kWh','min'),max_reduction_kWh=('net_reduction_kWh','max'),mean_baseline_kWh=('baseline_kWh','mean'),compensation_USD=('compensation_USD','sum'),comfort_C2_h=('comfort_C2_h','sum')).reset_index();typ.to_csv(tab/'archetype_summary.csv',index=False)
 dist=pars.groupby('archetype')[['T_normal_C','R_ao_K_per_kW','C_m_kWh_per_K']].agg(['min','mean','max','std']);dist.to_csv(tab/'household_parameter_statistics.csv')
 # Compare allocations at a common tariff; actual tariff costs alone conflate rate and allocation effects.
 comparisons=[]
 for name in ['main_5pct','comparison_linear','comparison_no_cap','comparison_homogeneous']:
  if not (tab/name/'summary.json').exists():continue
  ss=json.loads((tab/name/'summary.json').read_text());hd=pd.read_csv(tab/name/'household_summary.csv');pos=np.maximum(hd.net_reduction_kWh,0);common=float((.5*pos+.5*beta*pos**2).sum());comparisons.append(dict(scenario=name,baseline_kWh=ss['baseline_HVAC_kWh'],task_kWh=ss['required_kWh'],actual_payment_USD=ss['compensation_USD'],comfort_C2_h=ss['comfort_metric_C2_h'],common_nonlinear_payment_USD=common,common_objective_USD=common+gamma*ss['comfort_metric_C2_h'],max_aggregate_excess_kW=ss['maximum_aggregate_excess_kW']))
 comp=pd.DataFrame(comparisons);comp.to_csv(tab/'focused_comparisons.csv',index=False)
 strategy=[]
 for rr in grid.itertuples():
  ar=np.load(tab/rr.scenario/'solution_arrays.npz');strategy.append(dict(scenario=rr.scenario,setpoint_RMS_difference_from_main_C=float(np.sqrt(np.mean((ar['setpoint']-a['setpoint'])**2))),max_setpoint_difference_C=float(abs(ar['setpoint']-a['setpoint']).max()),power_RMS_difference_kW_per_house=float(np.sqrt(np.mean((ar['p']-a['p'])**2)))))
 strategy=pd.DataFrame(strategy);strategy.to_csv(tab/'strategy_changes.csv',index=False)
 gamma_cases=grid[np.isclose(grid.beta_multiplier,1)].sort_values('gamma')
 glo=gamma_cases.iloc[0];ghi=gamma_cases.iloc[-1];alo=np.load(tab/glo.scenario/'solution_arrays.npz');ahi=np.load(tab/ghi.scenario/'solution_arrays.npz');gamma_command_max=float(abs(alo['setpoint']-ahi['setpoint']).max());gamma_command_rms=float(np.sqrt(np.mean((alo['setpoint']-ahi['setpoint'])**2)))
 hetero_comparison=[]
 for name in ['main_5pct','comparison_homogeneous']:
  if not (tab/name/'household_summary.csv').exists():continue
  hs=pd.read_csv(tab/name/'household_summary.csv')
  for k in 'ABC':
   sub=hs[hs.archetype==k];hetero_comparison.append(dict(scenario=name,archetype=k,reduction_mean_kWh=sub.net_reduction_kWh.mean(),within_type_reduction_std_kWh=sub.net_reduction_kWh.std(),normal_temperature_std_C=sub.T_normal_C.std()))
 hetero_comparison=pd.DataFrame(hetero_comparison);hetero_comparison.to_csv(tab/'heterogeneity_comparison.csv',index=False)
 recovery=[]
 for name in ['main_5pct','comparison_no_cap']:
  if not (tab/name/'solution_arrays.npz').exists():continue
  aa=np.load(tab/name/'solution_arrays.npz');deviation=(aa['ta']-base['ta']).mean(axis=0);trough=int(np.argmin(deviation));candidates=np.flatnonzero((np.diff(deviation)>1e-5)&(np.arange(24)>=trough));first=int(candidates[0]) if len(candidates) else None
  recovery.append(dict(scenario=name,mean_air_deficit_trough_state_index=trough,first_recovery_interval_index=first,first_recovery_start_hour_EST=12+first/4 if first is not None else None))
 recovery=pd.DataFrame(recovery);recovery.to_csv(tab/'recovery_timing.csv',index=False)
 active=dict(air_lower_bound_count=int(np.sum(a['ta'][:,1:]-18<1e-5)),air_upper_bound_count=int(np.sum(22.5-a['ta'][:,1:]<1e-5)),command_lower_bound_count=int(np.sum(a['setpoint']-18<1e-5)),command_upper_bound_count=int(np.sum(22.5-a['setpoint']<1e-5)),terminal_lower_bound_count=int(np.sum(a['ta'][:,-1]-base['ta'][:,-1]+5/9<1e-5)),terminal_upper_bound_count=int(np.sum(5/9-a['ta'][:,-1]+base['ta'][:,-1]<1e-5)),aggregate_cap_binding_intervals=m['cap_binding_intervals'])
 write_json(tab/'main_active_constraints.json',active)
 v1=json.loads((root/'data/v1_reference/main_summary.json').read_text());v1table=pd.DataFrame([dict(version='V1',baseline=v1['baseline_HVAC_kWh'],required=v1['required_kWh'],compensation=v1['compensation_USD'],comfort=v1['comfort_metric_C2_h'],min_voltage=v1['min_voltage_pu'],max_loading=v1['max_branch_loading_percent']),dict(version='V2',baseline=m['baseline_HVAC_kWh'],required=m['required_kWh'],compensation=m['compensation_USD'],comfort=m['comfort_metric_C2_h'],min_voltage=m['min_voltage_pu'],max_loading=m['max_branch_loading_percent'])]);v1table.to_csv(tab/'v1_v2_reference.csv',index=False)
 capoff=json.loads((tab/'comparison_no_cap/summary.json').read_text()) if (tab/'comparison_no_cap/summary.json').exists() else m
 # Recovery means the aggregate reduction narrows again after its greatest gap; no individual cap is assumed.
 gap=agg.P_base_kW-agg.P_control_kW;peak=int(gap.idxmax());binding=np.flatnonzero(abs(agg.P_control_kW-agg.P_base_kW)<1e-4)
 figures='\n\n'.join(f'![{name}](../results/figures/{name})' for name in files)
 requiredcols=['scenario','solver_status','objective_USD_equivalent','compensation_USD','comfort_metric_C2_h','weighted_comfort_USD_equivalent','baseline_HVAC_kWh','controlled_HVAC_kWh','reduction_kWh','wall_time_s']
 gridcols=['beta_multiplier','gamma_multiplier','linear_compensation_USD','quadratic_compensation_USD','compensation_USD','comfort_metric_C2_h','max_air_deviation_C','mean_abs_air_deviation_C','reduction_std_kWh','min_marginal_USD_per_kWh','max_marginal_USD_per_kWh']
 validationcols=['scenario','plant_max_abs_C','controller_max_abs_kW','DR_shortfall_kWh','aggregate_cap_max_violation_kW','voltage_max_violation_pu','branch_max_violation_kVA','validation_pass']
 text=f'''# ISO-NE 寒潮住宅热泵 VPP：Version 2 优化结果

生成日期：2026-11-14。事件保持2026-01-25 12:00–18:00 EST；24个15分钟区间；180户；5%累计净削减。

## 1. 执行摘要

完整180户含网络主问题的CLARABEL状态为 **{m['solver_status']}**。异质基线 **{m['baseline_HVAC_kWh']:.6f} kWh**，固定任务 **{m['required_kWh']:.6f} kWh**，实际净削减 **{m['reduction_kWh']:.6f} kWh**。实际补偿 **${m['compensation_USD']:.4f}**，未加权舒适指标 **{m['comfort_metric_C2_h']:.4f} °C²h**，加权舒适罚 **${m['weighted_comfort_USD_equivalent']:.4f}**，总目标 **${m['objective_USD_equivalent']:.4f}**。

聚合功率最大超基线量为 **{m['maximum_aggregate_excess_kW']:.9g} kW**（数值容差1e-5 kW），触帽 **{m['cap_binding_intervals']}** 个区间。最低电压 **{m['min_voltage_pu']:.6f} pu**，最大线路利用率 **{m['max_branch_loading_percent']:.4f}%**。本例仍未触发网络安全边界。所有结果是确定性课程模型计算，不是ISO-NE或公用事业公司的真实调度/零售结算记录。

## 2. 三项修改与保持项

1. 把统一线性补偿替换为事件累计正净削减的递增边际支付：c(r)=c0+βr，C(r)=c0r+βr²/2。
2. 仅Tnormal、Rao、Cm按户变化。原90/54/36户、节点映射、Ram、Ca、设备曲线及容量、k_inst、功率因数、内部及太阳得热方法均保留。初始化Ta0=Tm0=Tnormal，控制与基线完全一致；按户重算精确ZOH、前馈与响应系数。
3. 每个15分钟区间增加ΣPcontrol≤ΣPbase，共24个聚合约束；没有逐户P≤Pbase约束。

六小时窗口、Baran–Wu 33节点MATPOWER拓扑和参数、12.66kV/10MVA基准、LinDistFlow、0.90–1.05pu、主干五条6MVA其余27条2.6MVA均不变。无MPC、预测误差、混合整数、峰值目标、额外异质参数或削减比例扫描。

## 3. 证据与数值参数

Tnormal~截断正态N(20,0.5²)限制19–21°C，δR~U(-.15,.15)，δC~U(-.20,.20)，固定种子20261114，三向量独立。RECS/ResStock支持偏好和围护结构存在分布，但不能验证本三类型的这些区间；热容范围的证据更弱。**以上分布形状、幅度、独立性都是透明研究假设，不是新英格兰统计拟合。**选择20°C群体中心延续V1，而非声称全国平均为20°C。

真实[ConnectedSolutions](https://www.nationalgrid.com/us/ma/electric/home/ways-to-save/energy-saving-programs/connectedsolutions)温控器采用报名/年奖励；历史[CPUC住宅ELRP](https://www.cpuc.ca.gov/industries-and-topics/electrical-energy/electric-costs/demand-response-dr/emergency-load-reduction-program)固定1美元/kWh且于2025年末结束。这些不是递增边际合同。[Gao与Lu 2026研究](https://www.mdpi.com/2227-9717/14/2/241)有线性加二次调整成本，支持模型形式先例；不证明美国部署，也不提供本模型数值。各来源年份、转换和证据强度详见[DATA_SOURCES.md](../DATA_SOURCES.md)。

|参数|准确值|标定|
|---|---|---|
|c0|0.50 USD/kWh|延续V1基础价|
|rref|{rref:.9f} kWh|0.05Ebase/180，先于优化计算|
|cref|1.00 USD/kWh|历史固定能量奖励作为量级锚点；选为边际点是研究设定|
|β|{beta:.9f} USD/kWh²|(1−.5)/rref|
|γ|{gamma:.9f} USD/(°C²h)|C(rref)/(1°C²×2h)|

参考削减是平均任务量，实际每户分配不同；不是预先假定每户均可提供该量。主问题可行性提供联合可行性证据。旧候选β=.10在约1.2kWh处边际只增约.12美元；采用参考点标定增加.50美元。γ不沿用旧.25，也不是居民支付意愿估计。

{table(pd.read_csv(tab/'compensation_reference.csv'))}

## 4. 数学实现

Ered_i=ΔtΣ(Pbase_i,t−P_i,t)，r_i≥Ered_i且r_i≥0；c0>0、β≥0、γ>0使最优r取max(Ered,0)。目标J=Σ[c0r_i+βr_i²/2]+γΔtΣ(Ta_i,t−Ta_base_i,t)²，舒适项包含状态1…24。仅线性补偿对照β=0。

原热泵关系仍是P=P_bias_eff+k_eff(Tset−Tfree_sensed)，Tfree_sensed=(Ta+Tfree_next)/2，P_bias=[(Tnormal−Tout)/Rao−Qint−Qsol]/COP，den=1+0.5k_inst Bd_air COP，P_bias_eff=P_bias/den，k_eff=k_inst/den；控制变量包含显式Tset，不能将P视为脱离温控命令的自由调度。热输出=COP×P；Qelec=tan(acos(.98))P。

连续模型Ta'=[−(1/Rao+1/Ram)Ta+Tm/Ram+Tout/Rao+Qth+Qint+0.5Qsol]/Ca；Tm'=[(Ta−Tm)/Ram+0.5Qsol]/Cm。每户对包含4个输入列的增广矩阵精确expm(0.25M)。新180套矩阵、24时段响应系数、基线全轨迹均已保存。离散恒等式最大残差{json.loads((root/'data/processed/heterogeneous/baseline_summary.json').read_text())['zoh_identity_residual']:.3g}。

保留0≤P≤Pmax，18≤Tset≤22.5°C，状态1…24的18≤Ta≤22.5°C，末端|Ta24−Ta_base24|≤5/9°C，原节点P/Q平衡、LinDistFlow电压和视在功率圆约束。没有增加质量节点末端约束、温控斜率、最小调制或裁剪。聚合帽是Σ(P−Pbase)≤0，不限制每户单独相对基线的功率；主例中单户超基线的户时段数量为{m['individual_above_baseline_intervals']}。

需求任务固定为新基线5%，不是优化变量。背景P/Q=原节点总参考负荷−新HP基线，重构残差近机器精度、无负值且不裁剪；因此总正常负荷形状保持V1。背景不是重新观测到的非HVAC负荷。

## 5. 求解、复现与数值证据

使用既有Python/CVXPY/CLARABEL环境，凸二次目标+线性物理+二阶锥线路约束。主例显式建模全部180户和全部网络约束，未按类型/节点压缩，耗时{m['wall_time_s']:.2f}s（含求解调用开销），{m['iterations']}次迭代。

其他实验先求去除网络不等式的松弛问题，仍显式180户；随后用完整网络逐节点、逐支路检验。若松弛最优解对全部原网络约束可行，则其目标既是原问题下界又由原问题可行解达到，因而在数值容差下也是完整模型最优解；否则自动回退完整SOCP。这个证书不会把不安全结果当成功，也不改变任何网络上限。每个场景summary记录具体方法。最优性仍依赖求解器状态与容差；不把optimal_inaccurate写成精确optimal。

{table(s[requiredcols])}

物理残差在实际状态/控制上重新计算，不只检查偏差变量；包含初始化、控制方程、热平衡、电热转换、节点平衡、功率/温度/末端、任务、聚合帽、网络边界。

{table(s[validationcols])}

## 6. 主例：舒适与户级分配

室温范围{m['Ta_min_C']:.6f}–{m['Ta_max_C']:.6f}°C，相对正常基线最大偏离{m['max_air_deviation_C']:.6f}°C，平均绝对偏离{m['mean_abs_air_deviation_C']:.6f}°C；末端最大空气温差{m['max_terminal_air_deviation_C']:.9f}°C，质量节点最大欠温{m['max_terminal_mass_deficit_C']:.6f}°C。质量节点无末端恢复要求，不能声称事件后全部储热已恢复。

住户净削减范围{m['min_reduction_kWh']:.6f}–{m['max_reduction_kWh']:.6f}kWh，标准差{m['reduction_std_kWh']:.6f}kWh，边际补偿范围{m['min_marginal_USD_per_kWh']:.6f}–{m['max_marginal_USD_per_kWh']:.6f}美元/kWh。

{table(typ)}

活跃约束计数以1e-5（聚合帽1e-4kW）阈值判断：{active}。温控和温度曲线选各类型净削减最接近中位数的实际住户，没有手挑最明显轨迹。全部180户的15分钟温控、电功率、热功率、室温和质量温度随包提供。

## 7. 经济—舒适敏感性

9格β、γ分别为默认0.5/1/2倍，保持同一异质样本、同一215.770…kWh任务、天气和聚合帽。实际支付与目标中的加权舒适罚分开列，支付包含线性和二次部分。

{table(grid[gridcols].sort_values(['beta_multiplier','gamma_multiplier']))}

固定β、提高γ会更重视偏离基线的平方温差；减小β/γ则更倾向舒适优先分配，增大β/γ更倾向均摊正净削减。**在默认β固定时，γ从0.5倍提高到2倍，舒适指标由{glo.comfort_metric_C2_h:.6f}降至{ghi.comfort_metric_C2_h:.6f}°C²h（约{100*(glo.comfort_metric_C2_h-ghi.comfort_metric_C2_h)/glo.comfort_metric_C2_h:.3f}%），支付由{glo.compensation_USD:.6f}升至{ghi.compensation_USD:.6f}美元。两端策略的最大逐点温控差{gamma_command_max:.6f}°C、RMS差{gamma_command_rms:.6f}°C，说明γ确实改变策略，但幅度较小。**没有改变削减任务来放大效果。相对主例，整个9格温控策略最大逐点差为{strategy.max_setpoint_difference_C.max():.6f}°C；完整RMS差异见strategy_changes.csv。对β、γ同步等比例放大的对角线，线性支付因正削减任务绑定近似常数，策略基本相同，符合相对权重机制。

图中不同β曲线采用不同支付合同，因此跨β点不是同一固定费率下的Pareto前沿；在同一β内部比较γ更直接。总任务绑定时线性支付仍接近常数，**二次项通过Σr²而依赖分配**，其与舒适罚的相对大小决定变化幅度。

## 8. 异质性与三个独立对照

{table(comp)}

补偿对照共享异质样本、帽和γ，只切换β=0/默认β。原始“实际支付”换了合同，不能仅凭非线性支付更高判断资源配置更贵；表中还用主例同一非线性合同重估所有分配及共同目标。齐次对照只恢复三个类型内共同Tnormal/Rao/Cm，使用自身重算基线和5%任务，β、γ保持主例值。因此该对照包含物理偏好及基线变化，不能把总成本差全部归因于“多样性收益”。功率帽对照使用完全同一异质基线、非线性合同与γ，只去掉24个帽。

齐次/异质的类型内分配离散度如下。齐次对照同类型策略在网络不活跃时基本相同，异质主例存在明确分散，不能把这种分散等同于总成本必然下降。

{table(hetero_comparison)}

类型内参数与分配量的Pearson相关如下。此实现中Cm与削减量的相关性较强且为正；Tnormal的关系较弱，并不意味着偏好在一般条件下不重要。相关性来自共同受约束的优化结果而非行为因果估计；三个参数、基线能量、舒适边界和末端条件可能共同作用。Cm与Rao改变动态、Tnormal改变偏好及余量，不能从一张跨类型散点图推断单一方向的物理规律。

{table(corr)}

## 9. 聚合功率帽与恢复

不加帽时最大超基线{capoff['maximum_aggregate_excess_kW']:.6f}kW；加帽后{m['maximum_aggregate_excess_kW']:.9g}kW。最后区间的超基线量分别为{capoff['final_interval_aggregate_excess_kW']:.6f}和{m['final_interval_aggregate_excess_kW']:.9g}kW。主例最大削减间隔起点为{12+peak/4:.2f}EST小时，后续聚合功率差收窄；触帽区间索引（0起）为{binding.tolist()}。恢复路径应由温控/室温图及聚合图联合理解；帽禁止事件内的总体超基线恢复，但不禁止单户补热。

相对去帽对照，实际支付变化{m['compensation_USD']-capoff['compensation_USD']:+.6f}美元，未加权舒适变化{m['comfort_metric_C2_h']-capoff['comfort_metric_C2_h']:+.6f}°C²h，总目标变化{m['objective_USD_equivalent']-capoff['objective_USD_equivalent']:+.6f}美元。末端空气约束未放宽，5%任务仍由实际求解状态及残差判定。模型只覆盖18:00前六小时，**不能据帽推断18:00以后没有反弹**，也未仿真事件后恢复。

为避免把“功率回升”等同于“温度恢复”，另以全户平均空气温差达到最负值后首次明显回升定义恢复开始（区间阈值1e-5°C）：

{table(recovery)}

## 10. 网络安全

最低电压{m['min_voltage_pu']:.6f}pu，相对0.90有{m['min_voltage_pu']-.9:.6f}pu余量；最大支路利用率{m['max_branch_loading_percent']:.6f}%，距100%仍有{100-m['max_branch_loading_percent']:.4f}个百分点。电压/容量违反量见数值表，未人为调整网络制造拥塞。聚合功率下降并不在一般网络中自动保证每条局部支路下降，所以每个场景都按户节点映射重算P/Q与电压。聚合商掌握完整研究馈线参数是本实验输入假设，不是现实数据权限结论。

## 11. 与V1比较

{table(v1table)}

V1末时段约609.455kW基线对650.711kW控制，即超基线41.256kW。V2用了自己的异质基线，不能将V1的4292.924kWh直接当V2分母。V2同时改了三项机制，整版差异不是单一措施因果效果；应以上面的单项对照解释。原V1文件没有覆盖，包内只带重现V2必需的原数值和V1主例摘要。

## 12. 结论与限制

本次完成且仅完成指定三项实质修改。递增边际支付在固定任务下提供依赖分配的成本，异质RC与偏好产生户级差异，聚合帽抑制事件内总体超基线补热。真实项目资料只提供参数背景和尺度，不能证明这种合同已部署或用户愿意执行全部计算命令。线性主动带热泵近似、等效RC、合成馈线容量、近似负荷形状、无不确定性以及无事件后恢复均限制外推。

来源：[EIA RECS表](https://www.eia.gov/consumption/residential/data/2020/hc/pdf/HC%206.1.pdf)、[ResStock 2025.1](https://natlabrockies.github.io/ResStock.github.io/assets/trd/ResStockTechnicalReferenceGuide_2025_1.pdf)、[NREL热/湿缓冲报告](https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/using_whole_house_field_tests.pdf)、[CEC住宅激励实验](https://www.energy.ca.gov/sites/default/files/2021-05/CEC-500-2021-019-APE.pdf)。完整来源、证据强度和转换见随包DATA_SOURCES.md。

## 图表

{figures}
'''
 (rep/'optimization_results_v2.md').write_text(text,encoding='utf-8')
 import markdown
 body=markdown.markdown(text,extensions=['tables','fenced_code'])
 (rep/'optimization_results_v2.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Heat Pump VPP V2</title><style>body{max-width:1120px;margin:40px auto;font:16px/1.65 system-ui;padding:0 20px;color:#17212b}h1,h2{color:#183e55}table{display:block;overflow:auto;border-collapse:collapse;font-size:13px}td,th{border:1px solid #c9d4db;padding:7px}th{background:#edf3f6}img{max-width:100%}code{background:#edf3f6}</style>'+body+'</html>',encoding='utf-8')
 write_json(tab/'delivery_summary.json',dict(scenarios=len(s),all_optimal=bool((s.solver_status=='optimal').all()),all_validation_pass=bool(s.validation_pass.all()),figures=files,main=m))
 print('Report and eight figures generated',flush=True)
