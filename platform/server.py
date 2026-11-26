"""Local VelaGrid UI, read-only accepted results, and isolated unchanged-model runs."""
from pathlib import Path
import os,sys,json,io,zipfile,mimetypes,subprocess,time,threading,uuid,argparse,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs,unquote
ROOT=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
for sub in ['tmp','mpl','runs']:(ROOT/'work'/sub).mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'work/tmp');os.environ['MPLCONFIGDIR']=str(ROOT/'work/mpl');os.environ['OPENBLAS_NUM_THREADS']='1'
from adapter import catalog,detail,paths,read_json,MODEL
from customer import home,economics,preferences
LOCK=threading.Lock();ACTIVE=None

def start_job(case,customer=None):
 global ACTIVE
 allowed={x['id'] for x in catalog()}|{'customer','emergency_main'}
 if case=='customer':customer=preferences(customer or {})
 if case not in allowed:raise ValueError('Choose a saved scenario to solve')
 overrides={}
 if case.startswith('run_'):
  selected=detail(case);info=selected['summary'];customer=selected.get('customer')
  overrides={k:info[k] for k in ['beta','gamma']}
  case='customer' if customer else 'emergency_main'
  if customer:customer=preferences(customer)
 with LOCK:
  if ACTIVE and ACTIVE.poll() is None:raise ValueError('An optimization is already running')
  jid=uuid.uuid4().hex[:12];out=ROOT/'work/runs'/jid;out.mkdir();(out/'job.json').write_text(json.dumps({'id':jid,'scenario':case,'state':'queued','phase':'Queued','started_at':time.time()}),encoding='utf-8')
  (out/'request.json').write_text(json.dumps({'interactive':True,**overrides,**({'customer':customer} if customer else {})}),encoding='utf-8')
  log=(out/'worker.log').open('w',encoding='utf-8');ACTIVE=subprocess.Popen([sys.executable,'-B',str(ROOT/'bridge_worker.py'),'--job',jid,'--case',case],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));log.close();return {'id':jid}

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,data,kind='application/json; charset=utf-8',status=200,filename=None):
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-cache');self.send_header('X-Content-Type-Options','nosniff')
  if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
  self.end_headers();self.wfile.write(data)
 def json(self,obj,status=200):self.send(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode('utf-8'),status=status)
 def do_GET(self):
  try:self.get()
  except (BrokenPipeError,ConnectionResetError):pass
  except (ValueError,FileNotFoundError,KeyError):self.json({'error':'Not found'},404)
  except Exception as e:self.json({'error':str(e)},500)
 def get(self):
  parsed=urlparse(self.path);path=unquote(parsed.path)
  if path=='/api/health':return self.json({'status':'ok','model':'vpp-v3','mode':'open-loop','platform_root':str(ROOT)})
  if path=='/api/home':return self.json(home())
  if path=='/api/shadow-prices':
   from shadow_prices import selected_analysis
   query=parse_qs(parsed.query);case=query.get('case',[''])[0];data=selected_analysis(case)
   if query.get('download')==['1']:
    if not data['available']:return self.json({'error':'No shadow-price data'},409)
    return self.send(json.dumps(data,allow_nan=False,indent=2).encode(),'application/json; charset=utf-8',filename='VelaGrid_Shadow_Prices_'+data['case']+'.json')
   return self.json(data)
  if path=='/api/customer/latest':
   for p in sorted((ROOT/'work/runs').glob('*/job.json'),key=lambda p:p.stat().st_mtime,reverse=True):
    job=read_json(p)
    if job['state']=='done' and job['scenario']=='customer':return self.json(detail(job['result_id']))
   return self.json(None)
  if path=='/api/catalog':
   return self.json({'scenarios':catalog(),'runs':[],'economic':economics(),'emergency':economics()})
  if path=='/api/active':
   jobs=sorted((ROOT/'work/runs').glob('*/job.json'),key=lambda p:p.stat().st_mtime,reverse=True)
   for p in jobs:
    obj=read_json(p)
    request=read_json(p.parent/'request.json') if (p.parent/'request.json').exists() else {}
    if obj['state'] in ['queued','running'] and request.get('interactive'):return self.json(obj)
   return self.json(None)
  if path.startswith('/api/scenarios/'):return self.json(detail(path.split('/')[-1]))
  if path.startswith('/api/jobs/'):
   jid=path.split('/')[-1]
   if len(jid)!=12 or not jid.isalnum():raise ValueError()
   obj=read_json(ROOT/'work/runs'/jid/'job.json');obj['elapsed_s']=obj.get('elapsed_s',time.time()-obj['started_at']);return self.json(obj)
  if path=='/api/export':
   case=parse_qs(parsed.query).get('case',['main_5pct'])[0];model,out=paths(case);s=read_json(out/'summary.json');kind='homogeneous' if s['homogeneous'] else 'heterogeneous';buf=io.BytesIO()
   with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('selected_scenario.json',json.dumps(s,indent=2))
    for p in out.iterdir():
     if p.is_file():z.write(p,'results/'+p.name)
    for name in ['houses_180.csv','bus_loads_24.csv','building_matrices.json','baseline.npz','hp_performance.csv','weather_24.csv','branch_limits.csv','buses.csv']:z.write(model/'data/processed'/kind/name,'inputs/'+name)
    if (model/'customer.json').exists():z.write(model/'customer.json','inputs/customer.json')
    if (MODEL/'config/emergency_parameters.json').exists():z.write(MODEL/'config/emergency_parameters.json','config/emergency_parameters.json')
    for name in ['scenarios.json','economic_parameters.json']:z.write(model/'config'/name,'config/'+name)
   return self.send(buf.getvalue(),'application/zip',filename='VelaGrid_'+case+'.zip')
  if path.startswith('/documents/'):
   names={'report':MODEL/'reports/V3_DUAL_SENSITIVITY_ANALYSIS.md','sources':MODEL/'DATA_SOURCES.md','decisions':MODEL/'docs/DECISIONS.md'};p=names.get(path.split('/')[-1])
   if p is None:raise ValueError()
   return self.send(p.read_bytes(),'text/plain; charset=utf-8')
  if path.startswith('/figures/'):
   p=(MODEL/'results/figures'/path.split('/')[-1]).resolve();base=(MODEL/'results/figures').resolve()
   if not p.is_relative_to(base) or p.suffix!='.png':raise ValueError()
   return self.send(p.read_bytes(),'image/png')
  rel='index.html' if path=='/' else path.removeprefix('/web/');target=(ROOT/'web'/rel.lstrip('/')).resolve()
  if not target.is_relative_to((ROOT/'web').resolve()) or not target.is_file():raise ValueError()
  kind=mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
  if target.suffix in ['.html','.js','.css']:kind+='; charset=utf-8'
  return self.send(target.read_bytes(),kind)
 def do_POST(self):
  try:
   if self.path not in ['/api/run','/api/customer/run']:return self.json({'error':'Not found'},404)
   size=int(self.headers.get('Content-Length','0'))
   if size<=0 or size>2048:raise ValueError('Invalid request')
   obj=json.loads(self.rfile.read(size));return self.json(start_job('customer' if self.path=='/api/customer/run' else obj.get('scenario','emergency_main'),obj.get('customer')),202)
  except ValueError as e:self.json({'error':str(e)},400)
  except Exception as e:self.json({'error':str(e)},500)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8766);ap.add_argument('--no-browser',action='store_true');args=ap.parse_args()
 from snapshots import restore_published_results
 restore_published_results()
 from participation_snapshots import restore_participation_results
 restore_participation_results()
 server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);url=f'http://127.0.0.1:{args.port}/';print('VelaGrid VPP · '+url,flush=True)
 if not args.no_browser:threading.Timer(.8,lambda:webbrowser.open(url)).start()
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()

if __name__=='__main__':main()
