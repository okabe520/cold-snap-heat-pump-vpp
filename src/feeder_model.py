import numpy as np
def matrices(d):
 children={n:[] for n in range(1,34)}
 for r in d.branches.itertuples():children[r.from_bus].append(r.to_bus)
 def subtree(n):return [n]+[v for c in children[n] for v in subtree(c)]
 downstream=np.zeros((32,33));path=np.zeros((33,32))
 for j,r in enumerate(d.branches.itertuples()):
  downstream[j,np.array(subtree(r.to_bus))-1]=1
  path[r.to_bus-1]=path[r.from_bus-1];path[r.to_bus-1,j]=1
 return downstream,path
def evaluate(d,p,bgP,bgQ):
 down,path=matrices(d);nodep=bgP+d.H@p;nodeq=bgQ+d.H@(p*np.tan(np.arccos(d.cfg['PF'])))
 fp=down@nodep;fq=down@nodeq
 v=d.cfg['V_slack_pu']**2-2*path@(d.branches.R_pu.to_numpy()[:,None]*fp/10000+d.branches.X_pu.to_numpy()[:,None]*fq/10000)
 loading=100*np.hypot(fp,fq)/d.branches.assigned_Smax_kVA.to_numpy()[:,None]
 return dict(node_P_kW=nodep,node_Q_kvar=nodeq,branch_P_kW=fp,branch_Q_kvar=fq,v_pu2=v,voltage_pu=np.sqrt(np.maximum(v,0)),branch_loading_percent=loading)
