import numpy as np
def electrical_response(d,air,free_air,setpoint,t,clip=False):
 sensed=(1-d.cfg['alpha'])*air+d.cfg['alpha']*free_air
 p=d.hp['P_bias_eff_kW'][:,t]+d.hp['k_eff_kW_per_K'][:,t]*(setpoint-sensed)
 return np.clip(p,0,d.hp['P_max_kW'][:,t]) if clip else p
def thermal_power(d,p):return d.hp['COP']*p
def reactive_power(d,p):return np.tan(np.arccos(d.cfg['PF']))*p
