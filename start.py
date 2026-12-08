"""Cross-platform local launcher; run `python start.py` from the repository."""
import argparse, hashlib, os, subprocess, sys, venv, webbrowser, threading, time, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--port',type=int,default=8000); parser.add_argument('--no-open',action='store_true'); parser.add_argument('--use-current-python',action='store_true',help='Use already installed dependencies'); args=parser.parse_args()
    if not 1024<=args.port<=65535: parser.error('port must be 1024–65535')
    if sys.version_info < (3,12): parser.error('Python 3.12 or newer required')
    env=os.environ.copy(); subprocess.run([sys.executable,str(ROOT/'scripts/init_env.py')],check=True)
    for line in (ROOT/'.env').read_text().splitlines():
        if line and not line.startswith('#') and '=' in line:
            k,v=line.split('=',1); env.setdefault(k,v)
    env.setdefault('DATABASE_URL','sqlite:///./incidentiq.db'); env.setdefault('AUTO_CREATE_SCHEMA','0')
    if args.use_current_python: python=Path(sys.executable)
    else:
        vdir=ROOT/'.venv'; python=vdir/('Scripts/python.exe' if os.name=='nt' else 'bin/python'); stamp=vdir/'.incidentiq-requirements'; req=ROOT/'backend/requirements.txt'; digest=hashlib.sha256(req.read_bytes()).hexdigest()
        if not python.exists(): venv.EnvBuilder(with_pip=True).create(vdir)
        if not stamp.exists() or stamp.read_text()!=digest:
            subprocess.run([str(python),'-m','pip','install','-r',str(req)],check=True); stamp.write_text(digest)
    backend=ROOT/'backend'; subprocess.run([str(python),'-m','alembic','upgrade','head'],cwd=backend,env=env,check=True)
    url=f'http://127.0.0.1:{args.port}'; print(f'IncidentIQ: {url} (Ctrl+C to stop)',flush=True)
    if not args.no_open:
        def open_when_ready():
            for _ in range(40):
                try:
                    with urllib.request.urlopen(url+'/health',timeout=1): pass
                    webbrowser.open(url); return
                except OSError: time.sleep(.25)
        threading.Thread(target=open_when_ready,daemon=True).start()
    try: subprocess.run([str(python),'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(args.port)],cwd=backend,env=env,check=True)
    except KeyboardInterrupt: pass
if __name__=='__main__': main()
