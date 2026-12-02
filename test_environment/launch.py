#!/usr/bin/env python3
import pathlib,urllib.request,json,subprocess,sys,time,webbrowser,os
ROOT=pathlib.Path(__file__).resolve().parent;PORT=int(os.environ.get('AGENT_WORKBENCH_PORT','8501'));URL=f'http://127.0.0.1:{PORT}'
(ROOT/'private').mkdir(parents=True,exist_ok=True)
def ready():
 try:
  with urllib.request.urlopen(URL+'/health',timeout=1) as r:return json.load(r).get('app')=='agent-workbench'
 except Exception:return False
if not ready():
 python=ROOT/('.venv/Scripts/python.exe' if os.name=='nt' else '.venv/bin/python')
 with (ROOT/'private/server.log').open('ab') as f:p=subprocess.Popen([str(python) if python.exists() else sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(PORT),'--no-access-log'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 (ROOT/'private/server.pid').write_text(str(p.pid))
 for _ in range(100):
  if ready():break
  if p.poll() is not None:raise SystemExit('서버 시작 실패: private/server.log를 확인하세요.')
  time.sleep(.1)
 if not ready():raise SystemExit('서버 시작 시간을 초과했습니다.')
print(URL)
if '--no-browser' not in sys.argv:
 token=(ROOT/'private/session.token').read_text().strip();webbrowser.open(URL+'/?access='+token)
