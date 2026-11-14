import numpy as np
def disturbances(d):
 return np.einsum('ijk,ikt->ijt',d.Ed,np.stack([d.hp['outdoor_temp_C'],d.hp['Q_int_kWth'],d.hp['Q_sol_kWth']],axis=1))
def free_drift(d,state,t,dist):
 return np.einsum('ijk,ik->ij',d.Ad,state)+dist[:,:,t]
def step(d,state,qth,t,dist):
 return free_drift(d,state,t,dist)+d.Bd*qth[:,None]
