"""Actual selected-run duals and analytical KKT audit for household-weighted objectives."""
import numpy as np
import cvxpy as cp
import json
import pandas as pd
from types import SimpleNamespace
def kkt(m):
 variables=[m.dp,m.ds,m.da,m.dm,m.r]
 grad={v.id:np.zeros(v.size) for v in variables}
 def add(expr,weights,scale=1):
  w=np.asarray(weights).reshape(-1,order='F')
  for v,g in expr.grad.items():
   if g is not None:grad[v.id]+=scale*np.asarray(g@w).ravel()
 # CVXPY 1.5.3's matrix-slice quad_over_lin gradient uses an inconsistent
 # vector order. The canonicalized objective is correct; audit it analytically.
 grad[m.r.id]=m.c0+float(m.beta.value)*np.asarray(m.r.value)
 objective_air=np.zeros(m.da.shape)
 objective_air[:,1:]=2*float(m.gamma.value)*.25*np.asarray(m.da.value)[:,1:]*getattr(m,"multipliers",np.ones(180))[:,None]
 grad[m.da.id]=objective_air.reshape(-1,order='F')
 ineq_primal=0.;eq_primal=0.;complement=0.;dual_min=0.;soc_feas=0.;soc_comp=0.
 for name,c in m.constraint_refs.items():
  if isinstance(c,cp.constraints.second_order.SOC):
   nu=np.asarray(c.dual_value[0]).ravel();eta=np.asarray(c.dual_value[1]);t=np.asarray(c.args[0].value).ravel();x=np.asarray(c.args[1].value)
   add(c.args[0],nu,-1);add(c.args[1],eta,-1)
   soc_feas=max(0.,float(np.max(np.linalg.norm(eta,axis=0)-nu)))
   ineq_primal=max(ineq_primal,float(np.max(np.linalg.norm(x,axis=0)-t)))
   soc_comp=float(np.max(np.abs(nu*t+np.sum(eta*x,axis=0))))
  else:
   val=np.asarray(c.expr.value);dv=np.asarray(c.dual_value);add(c.expr,dv)
   if isinstance(c,cp.constraints.zero.Equality):eq_primal=max(eq_primal,float(np.max(np.abs(val))))
   else:
    ineq_primal=max(ineq_primal,float(np.max(val)));dual_min=min(dual_min,float(dv.min()));complement=max(complement,float(np.max(np.abs(val*dv))))
 # r >= 0 is a CVXPY variable-domain bound. Recover its nonnegative multiplier.
 r=np.asarray(m.r.value);raw=grad[m.r.id];alpha=np.where(r<1e-7,np.maximum(raw,0),0.)
 grad[m.r.id]-=alpha
 return {'equality_primal_max':eq_primal,'inequality_primal_max':max(0,ineq_primal),'inequality_dual_min':dual_min,'soc_dual_feasibility_max':soc_feas,'scalar_complementarity_max_USD':complement,'soc_complementarity_max_USD':soc_comp,'domain_complementarity_max_USD':float(np.max(np.abs(alpha*r))),'stationarity_max':float(max(np.max(np.abs(g)) for g in grad.values())),'stationarity_by_variable':{name:float(np.max(np.abs(grad[v.id]))) for name,v in zip(['delta_power','delta_setpoint','delta_air','delta_mass','positive_reduction'],variables)}}

def analysis(model,out,case):
    from shadow_prices import analysis as published
    from src.feeder_model import evaluate
    summary=json.loads((out/'summary.json').read_text());cfg=json.loads((model/'config/scenarios.json').read_text())
    inputs=model/'data/processed/heterogeneous';houses=pd.read_csv(inputs/'houses_180.csv')
    b=dict(np.load(inputs/'baseline.npz'));a=dict(np.load(out/'solution_arrays.npz'));raw=dict(np.load(out/'duals.npz'))
    duals=dict(raw);duals['branch_capacity']=[raw['branch_capacity_0'],raw['branch_capacity_1']]
    H=np.zeros((33,180));H[houses.bus_id.to_numpy()-1,np.arange(180)]=1
    branches=pd.read_csv(inputs/'branch_limits.csv');net=evaluate(SimpleNamespace(cfg=cfg,H=H,branches=branches),a['p'],b['bgP'],b['bgQ'])
    cap_slack=(b['p']-a['p']).sum(axis=0)
    cap=[dict(time_index=t,slack_kW=float(cap_slack[t]),dual_USD_per_kW=float(duals['aggregate_cap'][t])) for t in range(24)]
    terminal=[]
    for i,h in houses.iterrows():
        low=float(h.get('comfort_min_C',cfg['T_a_min_C']));high=float(h.get('comfort_max_C',cfg['T_a_max_C']))
        terminal.append(dict(house_id=h.house_id,archetype=h.archetype,bus_id=int(h.bus_id),
            preferred_C=float(h.T_normal_C),minimum_C=low,maximum_C=high,
            lower_slack_C=float(a['ta'][i,-1]-b['ta'][i,-1]+cfg['epsilon_a_C']),
            upper_slack_C=float(cfg['epsilon_a_C']-a['ta'][i,-1]+b['ta'][i,-1]),
            lower_dual_USD_per_C=float(duals['terminal_lower'][i]),upper_dual_USD_per_C=float(duals['terminal_upper'][i]),
            air_C=a['ta'][i,1:].tolist(),baseline_air_C=b['ta'][i,1:].tolist(),
            air_lower_dual_USD_per_C=np.asarray(duals['air_lower'][i]).tolist(),air_upper_dual_USD_per_C=np.asarray(duals['air_upper'][i]).tolist()))
    vlow=net['v_pu2']-cfg['V_min_pu']**2;vhigh=cfg['V_max_pu']**2-net['v_pu2']
    nu=np.array(duals['branch_capacity'][0]).reshape(32,24)
    slack=branches.assigned_Smax_kVA.to_numpy()[:,None]-np.hypot(net['branch_P_kW'],net['branch_Q_kvar'])
    network=[]
    for name,values,margin,unit,slackunit in [
        ('Voltage lower',np.array(duals['voltage_lower']),vlow,'USD/pu²','pu²'),
        ('Voltage upper',np.array(duals['voltage_upper']),vhigh,'USD/pu²','pu²'),
        ('Branch capacity',nu/10000,slack,'USD/kVA','kVA')]:
        network.append(dict(name=name,max_dual=float(values.max()),min_slack=float(margin.min()),
                            active=int(np.sum(values>1e-6)),count=int(values.size),unit=unit,slack_unit=slackunit))
    math=dict(published('default')['math'])
    return dict(case=case,label='Participation preferences',summary=summary,cap=cap,houses=terminal,network=network,kkt=summary['kkt'],sensitivity=None,decomposition=None,math=math,provenance=dict(summary='summary.json',duals='duals.npz',active_dual_threshold=1e-6))
