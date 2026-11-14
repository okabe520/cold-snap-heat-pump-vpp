import numpy as np
import pandas as pd
from .building_model import disturbances,free_drift,step
from .heat_pump_model import electrical_response,reactive_power
from .feeder_model import evaluate
from .prepare import write_json

def simulate(d):
 n,T=180,24;dist=disturbances(d);x=np.zeros((n,2,T+1));normal=d.houses.T_normal_C.to_numpy();x[:,:,0]=normal[:,None];p=np.zeros((n,T));sp=np.tile(normal[:,None],(1,T))
 for t in range(T):
  f=free_drift(d,x[:,:,t],t,dist);p[:,t]=electrical_response(d,x[:,0,t],f[:,0],sp[:,t],t)
  if p[:,t].min()<-1e-8 or np.max(p[:,t]-d.hp['P_max_kW'][:,t])>1e-8:raise ValueError('Baseline outside affine active band: no clipping or redraw allowed')
  x[:,:,t+1]=step(d,x[:,:,t],d.hp['COP'][:,t]*p[:,t],t,dist)
 lam=d.scaling.normalized_lambda.to_numpy();refP=d.buses.base_P_kW.to_numpy()[:,None]*lam;refQ=d.buses.base_Q_kvar.to_numpy()[:,None]*lam
 bgP=refP-d.H@p;bgQ=refQ-d.H@reactive_power(d,p)
 if min(bgP.min(),bgQ.min())<-1e-8:raise ValueError('Negative background, no clipping')
 net=evaluate(d,p,bgP,bgQ);b=dict(p=p,ta=x[:,0],tm=x[:,1],setpoint=sp,qth=d.hp['COP']*p,bgP=bgP,bgQ=bgQ,network=net,E_base_kWh=float(p.sum()*.25))
 np.savez_compressed(d.input_dir/'baseline.npz',**{k:v for k,v in b.items() if isinstance(v,np.ndarray)})
 pd.DataFrame([dict(bus_id=i+1,time_index=t,P_total_reference_kW=refP[i,t],Q_total_reference_kvar=refQ[i,t],background_P_kW=bgP[i,t],background_Q_kvar=bgQ[i,t],HP_baseline_P_kW=(d.H@p)[i,t]) for i in range(33) for t in range(T)]).to_csv(d.input_dir/'bus_loads_24.csv',index=False)
 write_json(d.input_dir/'baseline_summary.json',dict(E_base_kWh=b['E_base_kWh'],required_kWh=.05*b['E_base_kWh'],zoh_identity_residual=d.zoh_residual,background_min_P_kW=float(bgP.min()),background_min_Q_kvar=float(bgQ.min()),background_reconstruction_residual_kW=float(abs(bgP+d.H@p-refP).max())))
 return b
