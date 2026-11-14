"""Rebuild individual RC models from preserved V1 inputs; no downloads."""
import json, shutil
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
from scipy.linalg import expm
from scipy.stats import truncnorm

def write_json(path,obj):
 path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)),encoding='utf-8')

def load(root,homogeneous=False):
 root=Path(root);ref=root/'data/v1_reference';out=root/'data/processed'/('homogeneous' if homogeneous else 'heterogeneous');out.mkdir(parents=True,exist_ok=True)
 cfg=json.loads((root/'config/scenarios.json').read_text());h=pd.read_csv(ref/'houses_180.csv');ar=pd.read_csv(ref/'archetypes.csv');perf=pd.read_csv(ref/'hp_performance.csv');rng=np.random.default_rng(20261114)
 # Fixed realization, generated once per reproducible load; never resampled by scenario.
 if (out/'houses_180.csv').exists():
  frozen=pd.read_csv(out/'houses_180.csv')
  assert frozen[['house_id','archetype','bus_id']].equals(h[['house_id','archetype','bus_id']])
  h=frozen
 elif not homogeneous:
  h['T_normal_C']=truncnorm.rvs(-2,2,loc=20,scale=.5,size=180,random_state=rng)
  h['R_ao_K_per_kW']*=1+rng.uniform(-.15,.15,180)
  h['C_m_kWh_per_K']*=1+rng.uniform(-.20,.20,180)
 else:h['T_normal_C']=20.
 h['T_a0_C']=h.T_normal_C;h['T_m0_C']=h.T_normal_C
 hpkeys=['COP','P_max_kW','Q_max_kWth','Q_int_kWth','Q_sol_kWth','P_bias_kW','k_inst_kW_per_K','k_eff_kW_per_K','P_bias_eff_kW','outdoor_temp_C']
 hp={key:np.array([perf[perf.archetype==typ].sort_values('time_index')[key].to_numpy() for typ in h.archetype]) for key in hpkeys}
 ads=[];bds=[];eds=[];mats={};rows=[];zoh_errors=[]
 for i,a in h.iterrows():
  ra,rm,ca,cm=a.R_ao_K_per_kW,a.R_am_K_per_kW,a.C_a_kWh_per_K,a.C_m_kWh_per_K
  assert min(ra,rm,ca,cm)>0
  ac=np.array([[-(1/ra+1/rm)/ca,1/(rm*ca)],[1/(rm*cm),-1/(rm*cm)]])
  bc=np.array([[1/ca],[0.]]);ec=np.array([[1/(ra*ca),1/ca,.5/ca],[0,0,.5/cm]])
  aug=np.zeros((6,6));aug[:2,:2]=ac;aug[:2,2:]=np.hstack([bc,ec]);disc=expm(.25*aug)
  ad=disc[:2,:2];bd=disc[:2,2];ed=disc[:2,3:];ads.append(ad);bds.append(bd);eds.append(ed)
  # Independent integral identity: A_c * integral(exp(A_c t)) = A_d-I.
  zoh_errors.append(np.max(abs(ac@np.column_stack([bd,ed])-(ad-np.eye(2))@np.hstack([bc,ec]))))
  mats[a.house_id]={'A_c':ac.tolist(),'B_c':bc.tolist(),'E_c':ec.tolist(),'A_d':ad.tolist(),'B_d':bd.tolist(),'E_d':ed.tolist()}
  bias=((a.T_normal_C-hp['outdoor_temp_C'][i])/ra-hp['Q_int_kWth'][i]-hp['Q_sol_kWth'][i])/hp['COP'][i]
  den=1+.5*hp['k_inst_kW_per_K'][i]*bd[0]*hp['COP'][i]
  hp['P_bias_kW'][i]=bias;hp['P_bias_eff_kW'][i]=bias/den;hp['k_eff_kW_per_K'][i]=hp['k_inst_kW_per_K'][i]/den
  for t in range(24):rows.append(dict(house_id=a.house_id,archetype=a.archetype,time_index=t,**{key:val[i,t] for key,val in hp.items()}))
 h.to_csv(out/'houses_180.csv',index=False);pd.DataFrame(rows).to_csv(out/'hp_performance.csv',index=False);write_json(out/'building_matrices.json',mats)
 H=np.zeros((33,180));H[h.bus_id.to_numpy()-1,np.arange(180)]=1
 for f in ['weather_24.csv','load_scaling_24.csv','buses.csv','branch_limits.csv','archetypes.csv']:shutil.copy2(ref/f,out/f)
 return SimpleNamespace(root=root,input_dir=out,cfg=cfg,houses=h,archetypes=ar,weather=pd.read_csv(ref/'weather_24.csv'),scaling=pd.read_csv(ref/'load_scaling_24.csv'),branches=pd.read_csv(ref/'branch_limits.csv'),buses=pd.read_csv(ref/'buses.csv'),hp=hp,Ad=np.array(ads),Bd=np.array(bds),Ed=np.array(eds),H=H,zoh_residual=float(max(zoh_errors)),homogeneous=homogeneous)
