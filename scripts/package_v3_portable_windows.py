"""Build and smoke-test a Windows VelaGrid bundle with NO Python installer."""
from __future__ import annotations
import hashlib,json,os
from pathlib import Path
import shutil,subprocess,sys,time,urllib.request,zipfile

SHA="3974f44eecb1456e9ae6a2873eff6aa69d918af4"
PYTHON_URL="https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"portable-build"
STAGE=BUILD/"VelaGrid_V3_Portable"
OUT=ROOT/"dist"/"VelaGrid_V3_Portable_Windows_Offline.zip"

BAT=r'''@echo off
setlocal EnableExtensions DisableDelayedExpansion
title VelaGrid V3 - Portable Windows Platform
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
if not exist "work\tmp" mkdir "work\tmp"
if not exist "work\mpl" mkdir "work\mpl"
set "TEMP=%CD%\work\tmp"
set "TMP=%TEMP%"
echo ================================================================
echo   VelaGrid V3 - Self-Contained Python and Optimization Engine
echo ================================================================
echo.
echo [1/2] Checking bundled Python 3.12 and optimization libraries...
if not exist "portable_python\python.exe" goto broken
"portable_python\python.exe" -B -c "import sys, cvxpy, clarabel, numpy, scipy, pandas; print('Python',sys.version.split()[0],'- CVXPY',cvxpy.__version__,'- CLARABEL',clarabel.__version__)"
if errorlevel 1 goto broken
echo [2/2] Opening VelaGrid web platform...
echo This is a LOCAL server. Keep this window open.
echo If the browser does not open, visit http://127.0.0.1:8768/
echo.
"portable_python\python.exe" -X utf8 -B "portable_start.py"
if errorlevel 1 goto broken
exit /b 0
:broken
echo.
echo [ERROR] The portable Windows package is missing or failed a check.
echo Extract ALL files into a NEW folder and try again.
echo This version does NOT use the Windows Python installer.
pause
exit /b 1
'''
PLATFORM_BAT=r'''@echo off
call "%~dp0..\START_VELAGRID_WINDOWS.bat"
exit /b %errorlevel%
'''
ENTRY='''"""Start original VelaGrid with the bundled Python interpreter."""
import json,os,socket,sys,urllib.request,webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"platform"))
if __name__=="__main__":
    port=int(os.environ.get("VELAGRID_PORT","8768"))
    while True:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health",timeout=2) as r:
                current=json.load(r)
            if current.get("model")=="vpp-v3" and current.get("platform_root")==str(ROOT/"platform"):
                print(f"Existing instance: http://127.0.0.1:{port}/",flush=True)
                webbrowser.open(f"http://127.0.0.1:{port}/")
                sys.exit(0)
        except Exception:pass
        with socket.socket() as probe:
            try:probe.bind(("127.0.0.1",port));break
            except OSError:port+=1
    from server import main
    sys.argv=["server.py","--port",str(port)]
    main()
'''
README='''VelaGrid V3 - SELF-CONTAINED WINDOWS (NO INSTALLATION)
========================================================
This ZIP contains the original research web platform, accepted data and
results, and an included 64-bit Python 3.12 with CVXPY and CLARABEL.

1. Extract the FULL ZIP into a NEW folder (NOT over a previous extraction).
2. Double-click START_VELAGRID_WINDOWS.bat.
3. The platform opens in your browser, normally http://127.0.0.1:8768/.
4. Keep the console window open while you use the platform.

NO SYSTEM PYTHON. NO ADMINISTRATOR RIGHTS. NO WINDOWS PYTHON INSTALLER.
NO PACKAGE DOWNLOADS AT STARTUP. The standalone executable and packages
have already been assembled and smoke-tested on Windows.

Saved optimization scenarios load immediately; a NEW 180-household solve
can take several minutes. These are research simulations, not live data.
If your computer security settings block portable executables, ask IT
to authorize them. Do not bypass organizational security settings.

Source: https://github.com/okabe520/cold-snap-heat-pump-vpp
Source commit: 3974f44eecb1456e9ae6a2873eff6aa69d918af4
'''
def run(args,**kw):
    print("RUN",*map(str,args),flush=True)
    subprocess.run(args,check=True,**kw)
def build():
    STAGE.mkdir(parents=True,exist_ok=True)
    repo=BUILD/"v3_main_exact.zip"
    run(["git","archive","--format=zip","--output",str(repo),SHA],cwd=ROOT)
    with zipfile.ZipFile(repo) as z:
        assert z.testzip() is None
        z.extractall(STAGE)
    assert (STAGE/"results/v3_validation_dual_20261120/tables/default_summary.json").is_file()
    embed_zip=BUILD/"python-3.12.10-embed-amd64.zip"
    if not embed_zip.exists():
        print("Downloading official embeddable CPython ZIP (NOT an installer)...",flush=True)
        with urllib.request.urlopen(PYTHON_URL,timeout=240) as resp,embed_zip.open("wb") as out:
            shutil.copyfileobj(resp,out)
    print("OFFICIAL_PYTHON_ZIP_SHA256",hashlib.sha256(embed_zip.read_bytes()).hexdigest(),flush=True)
    embed=STAGE/"portable_python"
    embed.mkdir()
    with zipfile.ZipFile(embed_zip) as z:
        assert z.testzip() is None
        z.extractall(embed)
    site=embed/"Lib/site-packages"
    site.mkdir(parents=True)
    (embed/"python312._pth").write_text("python312.zip\n.\n..\n..\\platform\nLib\\site-packages\nimport site\n",encoding="ascii")
    run([sys.executable,"-m","pip","install","--only-binary=:all:","--ignore-installed","--no-compile",
         "--target",str(site),"-r",str(STAGE/"requirements.txt")],cwd=STAGE)
    (STAGE/"portable_start.py").write_text(ENTRY,encoding="utf-8")
    (STAGE/"START_VELAGRID_WINDOWS.bat").write_text(BAT,encoding="ascii",newline="\r\n")
    (STAGE/"platform/START_PLATFORM.bat").write_text(PLATFORM_BAT,encoding="ascii",newline="\r\n")
    (STAGE/"READ_ME_FIRST.txt").write_text(README,encoding="utf-8")
    (STAGE/"SOURCE_COMMIT.txt").write_text("SHA="+SHA+"\n",encoding="ascii")
    p=embed/"python.exe"
    run([str(p),"-X","utf8","-B","-c",
        "import sys, cvxpy,clarabel,numpy,scipy,pandas,fitz,matplotlib,requests,markdown,tzdata; from src.optimization import VPPProblem; print('PORTABLE_IMPORT_OK',sys.version,cvxpy.__version__)"],cwd=STAGE)
    return p
def smoke_server(p):
    logfile=BUILD/"web_server_smoke.log"
    with logfile.open("wb") as log:
        process=subprocess.Popen([str(p),"-B","platform/server.py","--port","18768","--no-browser"],
                                 cwd=STAGE,stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+420
            while time.monotonic()<deadline:
                if process.poll() is not None:
                    raise RuntimeError("Server failed: "+logfile.read_text(errors="replace")[-3500:])
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18768/api/health",timeout=5) as req:
                        h=json.load(req)
                    if h.get("model")=="vpp-v3":break
                except Exception:time.sleep(2)
            else:raise TimeoutError("Server did not start: "+logfile.read_text(errors="replace")[-3500:])
            def fetch(path):
                with urllib.request.urlopen("http://127.0.0.1:18768"+path,timeout=120) as req:
                    return json.load(req)
            cases=fetch("/api/catalog")["scenarios"]
            assert "run_published001" in [x["id"] for x in cases]
            d=fetch("/api/scenarios/run_published001")
            assert len(d["houses"])==180 and len(d["network"]["nodes"])==33 and len(d["aggregate"]["P_base_kW"])==24
            shadow=fetch("/api/shadow-prices?case=run_published001")
            assert shadow["available"] and len(shadow["cap"])==24
            print("PORTABLE_V3_WEB_API_PASS (3 saved cases, 180 homes, 33 buses, 24 intervals)",flush=True)
        finally:
            process.terminate()
            try:process.wait(timeout=20)
            except subprocess.TimeoutExpired:process.kill()
def pack():
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT,"w",zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for p in STAGE.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc":
                z.write(p,"VelaGrid_V3_Portable/"+p.relative_to(STAGE).as_posix())
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        n=set(z.namelist())
        for f in ["START_VELAGRID_WINDOWS.bat","portable_python/python.exe","portable_python/python312._pth",
                  "platform/server.py","platform/web/index.html","src/optimization.py","portable_start.py","requirements.txt"]:
            assert "VelaGrid_V3_Portable/"+f in n,f
    report={"source_sha":SHA,"size_bytes":OUT.stat().st_size,"sha256":hashlib.sha256(OUT.read_bytes()).hexdigest(),"files":len(n)}
    OUT.with_suffix(".manifest.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("PORTABLE_ARCHIVE_READY",json.dumps(report),flush=True)
if __name__=="__main__":
    p=build()
    smoke_server(p)
    pack()
