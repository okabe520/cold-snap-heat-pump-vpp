"""Explicit 180-house convex model, preserving thermostat-mediated electrical response."""
import time
import numpy as np
import cvxpy as cp
from .feeder_model import matrices,evaluate

class VPPProblem:
 def __init__(self,d,b,cap=True,network=True):
  self.d=d;self.b=b;self.cap=cap;self.network=network;n,T=180,24;hp=d.hp;Ad=d.Ad;Bd=d.Bd
  self.dp=cp.Variable((n,T));self.ds=cp.Variable((n,T));self.da=cp.Variable((n,T+1));self.dm=cp.Variable((n,T+1));self.r=cp.Variable(n,nonneg=True)
  self.beta=cp.Parameter(nonneg=True);self.gamma=cp.Parameter(nonneg=True)
  self.c0=float(d.cfg.get('c0',.5));self.fixed=float(d.cfg.get('fixed_reward_USD',0))
  self.air_min=d.houses.comfort_min_C.to_numpy()[:,None] if 'comfort_min_C' in d.houses else np.full((n,1),d.cfg.get('T_a_min_C',18))
  self.air_max=d.houses.comfort_max_C.to_numpy()[:,None] if 'comfort_max_C' in d.houses else np.full((n,1),d.cfg.get('T_a_max_C',22.5))
  p=b['p']+self.dp;ta=b['ta']+self.da;sp=d.houses.T_normal_C.to_numpy()[:,None]+self.ds
  free=cp.multiply(Ad[:,0,0,None],self.da[:,:T])+cp.multiply(Ad[:,0,1,None],self.dm[:,:T]);sensed=.5*(self.da[:,:T]+free);q=cp.multiply(hp['COP'],self.dp)
  red=-.25*cp.sum(self.dp,axis=1)
  # Zero-default RHS perturbations are used only by local sensitivity analysis.
  self.required_reduction=cp.Parameter(nonneg=True,value=.05*b['E_base_kWh'])
  self.cap_relaxation=cp.Parameter(T,value=np.zeros(T))
  self.terminal_lower_relaxation=cp.Parameter(n,nonneg=True,value=np.zeros(n))
  self.dr=cp.sum(red)>=self.required_reduction
  cons=[self.da[:,0]==0,self.dm[:,0]==0,self.da[:,1:]==free+cp.multiply(Bd[:,0,None],q),self.dm[:,1:]==cp.multiply(Ad[:,1,0,None],self.da[:,:T])+cp.multiply(Ad[:,1,1,None],self.dm[:,:T])+cp.multiply(Bd[:,1,None],q),self.dp==cp.multiply(hp['k_eff_kW_per_K'],self.ds-sensed),p>=0,p<=hp['P_max_kW'],sp>=d.cfg.get('T_set_min_C',18),sp<=d.cfg.get('T_set_max_C',22.5),ta[:,1:]>=self.air_min,ta[:,1:]<=self.air_max,self.da[:,-1]>=-5/9-self.terminal_lower_relaxation,self.da[:,-1]<=5/9,self.r>=red,self.dr]
  self.constraint_refs=dict(zip(['initial_air','initial_mass','air_dynamics','mass_dynamics','controller','power_lower','power_upper','setpoint_lower','setpoint_upper','air_lower','air_upper','terminal_lower','terminal_upper','reduction_epigraph','dr'],cons))
  self.expression_refs={'power':p,'air':ta,'setpoint':sp,'net_reduction':red}
  if cap:
   self.constraint_refs['aggregate_cap']=cp.sum(self.dp,axis=0)<=self.cap_relaxation
   cons.append(self.constraint_refs['aggregate_cap'])
  if network:
   down,path=matrices(d);nodep=b['bgP']+d.H@p;nodeq=b['bgQ']+np.tan(np.arccos(.98))*d.H@p
   fp=down@nodep/10000;fq=down@nodeq/10000;v=1-2*path@(cp.multiply(d.branches.R_pu.to_numpy()[:,None],fp)+cp.multiply(d.branches.X_pu.to_numpy()[:,None],fq))
   flat=cp.vstack([cp.reshape(fp,(1,32*T),order='C'),cp.reshape(fq,(1,32*T),order='C')]);capacity=np.repeat(d.branches.assigned_Smax_kVA.to_numpy()/10000,T)
   # Explicit SOC is the same apparent-power circle, exposing its full cone dual.
   self.constraint_refs.update(voltage_lower=v>=.9**2,voltage_upper=v<=1.05**2,branch_capacity=cp.SOC(capacity,flat,axis=0))
   self.expression_refs.update(voltage_squared=v,branch_flow_pu=flat,branch_capacity_pu=capacity)
   cons.extend([self.constraint_refs[k] for k in ['voltage_lower','voltage_upper','branch_capacity']])
  self.problem=cp.Problem(cp.Minimize(self.c0*cp.sum(self.r)+.5*self.beta*cp.sum_squares(self.r)+self.gamma*.25*cp.sum_squares(self.da[:,1:])),cons)
  assert self.problem.is_dcp()

 def solve(self,beta,gamma):
  self.beta.value=beta;self.gamma.value=gamma;start=time.perf_counter()
  self.problem.solve(solver='CLARABEL',tol_gap_abs=1e-8,tol_gap_rel=1e-8,tol_feas=1e-8,max_iter=200,verbose=False,warm_start=True)
  info=dict(solver_status=self.problem.status,solver_name='CLARABEL',wall_time_s=time.perf_counter()-start,solver_time_s=self.problem.solver_stats.solve_time,iterations=self.problem.solver_stats.num_iters,beta=beta,gamma=gamma,c0=self.c0,fixed_reward_USD=self.fixed,rho=.05,physical_households=180,optimization_variables_households=180,aggregate_cap=self.cap,network_in_solver=self.network,homogeneous=self.d.homogeneous,required_kWh=float(self.required_reduction.value))
  if self.problem.status not in ['optimal','optimal_inaccurate']:return info,None
  b=self.b;p=b['p']+self.dp.value;ta=b['ta']+self.da.value;tm=b['tm']+self.dm.value;sp=self.d.houses.T_normal_C.to_numpy()[:,None]+self.ds.value
  red=.25*(b['p']-p).sum(axis=1);rp=np.maximum(red,0);comfort=float(.25*np.sum((ta[:,1:]-b['ta'][:,1:])**2));lin=float(self.c0*rp.sum());quad=float(.5*beta*np.sum(rp**2));net=evaluate(self.d,p,b['bgP'],b['bgQ']);delta=p.sum(axis=0)-b['p'].sum(axis=0)
  info.update(objective_USD_equivalent=float(self.problem.value),compensation_USD=lin+quad,linear_compensation_USD=lin,quadratic_compensation_USD=quad,comfort_metric_C2_h=comfort,weighted_comfort_USD_equivalent=gamma*comfort,baseline_HVAC_kWh=b['E_base_kWh'],controlled_HVAC_kWh=float(p.sum()*.25),reduction_kWh=float(red.sum()),Ta_min_C=float(ta[:,1:].min()),Ta_max_C=float(ta[:,1:].max()),max_air_deviation_C=float(abs(ta[:,1:]-b['ta'][:,1:]).max()),mean_abs_air_deviation_C=float(abs(ta[:,1:]-b['ta'][:,1:]).mean()),max_terminal_air_deviation_C=float(abs(ta[:,-1]-b['ta'][:,-1]).max()),max_terminal_mass_deficit_C=float(np.max(b['tm'][:,-1]-tm[:,-1])),min_voltage_pu=float(net['voltage_pu'].min()),max_branch_loading_percent=float(net['branch_loading_percent'].max()),maximum_aggregate_excess_kW=float(delta.max()),final_interval_aggregate_excess_kW=float(delta[-1]),cap_binding_intervals=int(np.sum(abs(delta)<1e-4)),reduction_std_kWh=float(red.std()),min_reduction_kWh=float(red.min()),max_reduction_kWh=float(red.max()),min_marginal_USD_per_kWh=float((self.c0+beta*rp).min()),max_marginal_USD_per_kWh=float((self.c0+beta*rp).max()),DR_shadow_USD_per_kWh=float(self.dr.dual_value),individual_above_baseline_intervals=int(np.sum(p-b['p']>1e-5)))
  info.update(variable_compensation_USD=lin+quad,fixed_participation_USD=180*self.fixed,total_compensation_USD=180*self.fixed+lin+quad,retail_USD_per_kWh=float(self.d.cfg.get('retail_USD_per_kWh',0)))
  return info,dict(p=p,ta=ta,tm=tm,setpoint=sp,qth=self.d.hp['COP']*p,network=net,red=red,rplus=self.r.value)
