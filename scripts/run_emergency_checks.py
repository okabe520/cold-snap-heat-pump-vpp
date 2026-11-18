from pathlib import Path
import json,os,subprocess,sys,time,uuid
root=Path(__file__).resolve().parents[1];platform=root/'platform'
(platform/'work/tmp').mkdir(parents=True,exist_ok=True)
os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['TEMP']=os.environ['TMP']=str(platform/'work/tmp')
def run(jid,case,request):
 out=platform/'work/runs'/jid;out.mkdir(parents=True,exist_ok=True)
 (out/'request.json').write_text(json.dumps(request))
 p=subprocess.run([sys.executable,'-B',str(platform/'bridge_worker.py'),'--job',jid,'--case',case],cwd=platform)
 assert p.returncode==0,jid
 job=json.loads((out/'job.json').read_text());info=json.loads((out/'results/tables'/job['result_id']/'summary.json').read_text())
 print(jid,info['solver_status'],info['compensation_USD'],info['total_compensation_USD'],info['comfort_metric_C2_h'],flush=True)
 return job,info
e=json.loads((root/'config/emergency_parameters.json').read_text())
j,main=run(uuid.uuid4().hex[:12],'emergency_main',{})
(platform/'work/emergency_main.json').write_text(json.dumps(j))
# Two targeted comparisons: linear payment and a larger comfort weight.
results={'main':main}
for jid,name,opts in [('000000001118','linear',{'beta':0}),('000000001119','comfort_2x',{'gamma':2*e['gamma_USD_per_C2h']})]:
 _,results[name]=run(uuid.uuid4().hex[:12],'emergency_main',opts)
(platform/'work/economic_checks.json').write_text(json.dumps(results,indent=2))
