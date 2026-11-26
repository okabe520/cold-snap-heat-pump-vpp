import numpy as np
import pandas as pd
from .building_model import disturbances,free_drift,step
from .heat_pump_model import electrical_response
from .prepare import write_json

def validate(d,b,r,required=0,network=True,terminal_mass=False):
 dist=disturbances(d);plant=[];control=[]
 amin=d.houses.comfort_min_C.to_numpy()[:,None] if 'comfort_min_C' in d.houses else d.cfg.get('T_a_min_C',18)
 amax=d.houses.comfort_max_C.to_numpy()[:,None] if 'comfort_max_C' in d.houses else d.cfg.get('T_a_max_C',22.5)
 for t in range(24):
  x=np.stack([r['ta'][:,t],r['tm'][:,t]],axis=1);free=free_drift(d,x,t,dist);pred=step(d,x,d.hp['COP'][:,t]*r['p'][:,t],t,dist)
  plant.append(np.max(abs(pred-np.stack([r['ta'][:,t+1],r['tm'][:,t+1]],axis=1))))
  control.append(np.max(abs(electrical_response(d,x[:,0],free[:,0],r['setpoint'][:,t],t)-r['p'][:,t])))
 red=(b['p']-r['p']).sum()*.25;v=r['network']['voltage_pu'];flows=r['network'];capacity=d.branches.assigned_Smax_kVA.to_numpy()[:,None]
 # Independent local nodal balance check, rather than relying solely on subtree construction.
 balance=[]
 for j,br in enumerate(d.branches.itertuples()):
  child=[k for k,x in enumerate(d.branches.itertuples()) if x.from_bus==br.to_bus]
  for key,nodekey in [('branch_P_kW','node_P_kW'),('branch_Q_kvar','node_Q_kvar')]:
   val=flows[key][j]-flows[nodekey][br.to_bus-1]
   if child:val=val-flows[key][child].sum(axis=0)
   balance.append(np.max(abs(val)))
 violations=dict(plant_max_abs_C=float(max(plant)),controller_max_abs_kW=float(max(control)),heat_conversion_max_abs_kWth=float(np.max(abs(r['qth']-d.hp['COP']*r['p']))),initial_max_abs_C=float(max(np.max(abs(r['ta'][:,0]-d.houses.T_normal_C.to_numpy())),np.max(abs(r['tm'][:,0]-d.houses.T_normal_C.to_numpy())))),active_balance_max_abs_kW_or_kvar=float(max(balance)),power_bound_max_violation_kW=float(max(0,-r['p'].min(),np.max(r['p']-d.hp['P_max_kW']))),setpoint_bound_max_violation_C=float(max(0,18-r['setpoint'].min(),r['setpoint'].max()-22.5)),air_bound_max_violation_C=float(max(0,np.max(amin-r['ta'][:,1:]),np.max(r['ta'][:,1:]-amax))),terminal_air_max_violation_C=float(max(0,np.max(abs(r['ta'][:,-1]-b['ta'][:,-1]))-5/9)),DR_shortfall_kWh=float(max(0,required-red)),voltage_max_violation_pu=float(max(0,.9-v.min(),v.max()-1.05)),branch_max_violation_kVA=float(max(0,np.max(np.hypot(flows['branch_P_kW'],flows['branch_Q_kvar'])-capacity))))
 if terminal_mass:violations['terminal_mass_max_violation_C']=float(max(0,np.max(b['tm'][:,-1]-r['tm'][:,-1])-.5))
 errors=[k for k,vv in violations.items() if vv>(1e-4 if k=='DR_shortfall_kWh' else 1e-3 if k=='branch_max_violation_kVA' else 1e-5)]
 if not network:errors=[k for k in errors if k not in ['voltage_max_violation_pu','branch_max_violation_kVA']]
 violations['validation_pass']=not errors;violations['failed_checks']=','.join(errors)
 return violations

def save(d,b,name,r,info):
 out=d.root/'results/tables'/name;out.mkdir(exist_ok=True,parents=True);N,T=r['p'].shape
 np.savez_compressed(out/'solution_arrays.npz',p=r['p'],qth=r['qth'],ta=r['ta'],tm=r['tm'],setpoint=r['setpoint'])
 dist=disturbances(d);controls=[];states=[];house=[]
 for i,h in enumerate(d.houses.itertuples()):
  for t in range(T):
   free=free_drift(d,np.stack([r['ta'][:,t],r['tm'][:,t]],axis=1),t,dist)[i,0]
   controls.append(dict(house_id=h.house_id,archetype=h.archetype,bus_id=h.bus_id,time_index=t,timestamp_local=d.weather.timestamp_local.iloc[t],T_set_C=r['setpoint'][i,t],P_HP_kW=r['p'][i,t],Q_th_kWth=r['qth'][i,t],Q_elec_kvar=r['p'][i,t]*np.tan(np.arccos(.98)),T_free_next_C=free,T_free_sensed_C=.5*(r['ta'][i,t]+free),baseline_P_kW=b['p'][i,t],interval_reduction_kWh=(b['p'][i,t]-r['p'][i,t])*.25))
  for t in range(T+1):states.append(dict(house_id=h.house_id,archetype=h.archetype,bus_id=h.bus_id,state_index=t,T_a_C=r['ta'][i,t],T_m_C=r['tm'][i,t],T_a_baseline_C=b['ta'][i,t],T_m_baseline_C=b['tm'][i,t]))
  ebase=b['p'][i].sum()*.25;econtrol=r['p'][i].sum()*.25;red=ebase-econtrol;cm=.25*np.sum((r['ta'][i,1:]-b['ta'][i,1:])**2)
  rp=max(red,0);beta=info.get('beta',0);c0=info.get('c0',.5);fixed=info.get('fixed_reward_USD',0);variable=c0*rp+.5*beta*rp**2;bill=info.get('retail_USD_per_kWh',0)*red
  house.append(dict(house_id=h.house_id,archetype=h.archetype,bus_id=h.bus_id,T_normal_C=h.T_normal_C,R_ao_K_per_kW=h.R_ao_K_per_kW,C_m_kWh_per_K=h.C_m_kWh_per_K,baseline_kWh=ebase,controlled_kWh=econtrol,net_reduction_kWh=red,reduction_percent=100*red/ebase,compensation_USD=variable,variable_compensation_USD=variable,fixed_participation_USD=fixed,total_compensation_USD=fixed+variable,bill_savings_USD=bill,total_benefit_USD=fixed+variable+bill,linear_compensation_USD=c0*rp,quadratic_compensation_USD=.5*beta*rp**2,marginal_USD_per_kWh=c0+beta*rp,comfort_C2_h=cm,weighted_comfort_USD_equivalent=float(h.comfort_weight_USD_per_C2h if hasattr(h,'comfort_weight_USD_per_C2h') else info.get('gamma',.25))*cm,min_air_C=r['ta'][i,1:].min(),max_air_C=r['ta'][i,1:].max(),terminal_air_deviation_C=r['ta'][i,-1]-b['ta'][i,-1],terminal_mass_deviation_C=r['tm'][i,-1]-b['tm'][i,-1]))
 pd.DataFrame(controls).to_csv(out/'household_controls.csv',index=False);pd.DataFrame(states).to_csv(out/'household_states.csv',index=False);pd.DataFrame(house).to_csv(out/'household_summary.csv',index=False)
 net=r['network'];nodes=[];branches=[]
 for n in range(33):
  for t in range(24):nodes.append(dict(bus_id=n+1,time_index=t,P_kW=net['node_P_kW'][n,t],Q_kvar=net['node_Q_kvar'][n,t],v_pu2=net['v_pu2'][n,t],V_pu=net['voltage_pu'][n,t]))
 for j,br in enumerate(d.branches.itertuples()):
  for t in range(24):branches.append(dict(from_bus=br.from_bus,to_bus=br.to_bus,time_index=t,P_kW=net['branch_P_kW'][j,t],Q_kvar=net['branch_Q_kvar'][j,t],S_kVA=np.hypot(net['branch_P_kW'][j,t],net['branch_Q_kvar'][j,t]),Smax_kVA=br.assigned_Smax_kVA,loading_percent=net['branch_loading_percent'][j,t]))
 pd.DataFrame(nodes).to_csv(out/'node_voltages.csv',index=False);pd.DataFrame(branches).to_csv(out/'branch_flows.csv',index=False)
 aggregate=pd.DataFrame(dict(time_index=range(24),timestamp_local=d.weather.timestamp_local,P_base_kW=b['p'].sum(axis=0),P_control_kW=r['p'].sum(axis=0)))
 aggregate['interval_reduction_kWh']=(aggregate.P_base_kW-aggregate.P_control_kW)*.25;aggregate['cumulative_reduction_kWh']=aggregate.interval_reduction_kWh.cumsum();aggregate.to_csv(out/'aggregate_timeseries.csv',index=False)
 write_json(out/'summary.json',info)
