"""Open an existing VelaGrid instance or start the local server."""
from pathlib import Path
import os,sys,json,urllib.request,webbrowser,socket,subprocess
ROOT=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
for folder in ['tmp','mpl']:(ROOT/'work'/folder).mkdir(parents=True,exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(ROOT/'work/tmp');os.environ['MPLCONFIGDIR']=str(ROOT/'work/mpl')
def main():
 local=ROOT.parent/'work/venv/Scripts/python.exe'
 if local.exists() and Path(sys.executable).resolve()!=local.resolve():
  subprocess.run([str(local),'-X','utf8','-B',str(__file__),*sys.argv[1:]],cwd=ROOT)
  return
 port=int(os.environ.get('VELAGRID_PORT','8768'))
 try:
  with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health',timeout=2) as r:existing=json.load(r)
  if existing.get('model')=='vpp-v3' and existing.get('platform_root')==str(ROOT):webbrowser.open(f'http://127.0.0.1:{port}/');return
 except Exception:pass
 # A different checkout may already use the preferred port.
 while True:
  with socket.socket() as probe:
   try:probe.bind(('127.0.0.1',port));break
   except OSError:port+=1
 try:
  from server import main as serve
 except ImportError as e:
  print('Missing dependency:',e);print(f'Install: python -m pip install --cache-dir "{ROOT / "work/pip-cache"}" -r "{ROOT.parent / "requirements.txt"}"');return
 sys.argv=[sys.argv[0],'--port',str(port)];serve()
if __name__=='__main__':main()
