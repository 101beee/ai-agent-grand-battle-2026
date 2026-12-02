#!/usr/bin/env python3
"""Launch an unchanged student working copy in an isolated filesystem."""
import argparse,json,os,pathlib,subprocess,sys,tempfile,time,urllib.parse,atexit
TOOLS=pathlib.Path(__file__).resolve().parent
BASE=pathlib.Path(os.environ.get('AGENT_SUBMISSIONS_DIR',str(TOOLS.parent/'private/submissions'))).expanduser().resolve()
USER_HOME=pathlib.Path.home()
PROFILES=json.loads((BASE/'profiles.json').read_text()) if (BASE/'profiles.json').exists() else {}
RUNTIME=pathlib.Path(os.environ.get('AGENT_RUNTIME_ROOT',sys.base_prefix)).expanduser().resolve()
NODE=pathlib.Path(os.environ.get('AGENT_NODE_BIN','/usr/bin'))
def command(s,args,network=False,model_only=False,cleanup_callbacks=None):
 student=pathlib.Path(s['code_dir']).parent;home=student/'runtime-home';home.mkdir(exist_ok=True,mode=0o700)
 cmd=['bwrap','--die-with-parent','--new-session','--unshare-pid','--unshare-ipc','--unshare-uts','--ro-bind','/','/','--tmpfs',str(USER_HOME),'--tmpfs','/tmp','--tmpfs','/run','--proc','/proc','--dev','/dev','--ro-bind',str(RUNTIME),str(RUNTIME),'--ro-bind',s['env_dir'],s['env_dir'],'--bind',str(student),str(student),'--ro-bind',str(TOOLS),str(TOOLS),'--clearenv']
 cache=BASE/'tools/browsers'
 if cache.exists():cmd+=['--ro-bind',str(cache),str(cache)]
 if not network:cmd+=['--unshare-net']
 else:
  resolver=home/'resolv.conf';resolver.write_text(pathlib.Path('/etc/resolv.conf').read_text())
  target=pathlib.Path('/etc/resolv.conf').resolve()
  cmd+=['--dir',str(target.parent),'--ro-bind',str(resolver),str(target)]
 if model_only:
  cmd+=['--unshare-user','--uid','0','--gid','0','--cap-add','CAP_NET_BIND_SERVICE']
  host=os.environ.get('AGENT_MODEL_HOST','localhost')
  relay_dir=pathlib.Path(tempfile.mkdtemp(prefix='model-relay-',dir='/tmp'))
  hosts=relay_dir/'hosts';hosts.write_text('127.0.0.1 localhost '+host+'\n::1 localhost\n')
  sock=relay_dir/'relay.sock'
  relay=subprocess.Popen([sys.executable,str(TOOLS/'model_relay.py'),str(sock),host,'443'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  def cleanup():
   relay.terminate()
   try:relay.wait(timeout=5)
   except subprocess.TimeoutExpired:relay.kill()
   import shutil
   shutil.rmtree(relay_dir,ignore_errors=True)
  if cleanup_callbacks is None:atexit.register(cleanup)
  local_relay=subprocess.Popen([sys.executable,str(TOOLS/'model_relay.py'),str(relay_dir/'ollama.sock'),'127.0.0.1','11434'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  if cleanup_callbacks is None:atexit.register(local_relay.terminate)
  else:
   def close_relays():
    local_relay.terminate()
    try:local_relay.wait(timeout=5)
    except subprocess.TimeoutExpired:local_relay.kill()
    cleanup()
   cleanup_callbacks.append(close_relays)
  for _ in range(100):
   if sock.exists() and (relay_dir/'ollama.sock').exists():break
   if relay.poll() is not None:raise RuntimeError('model relay failed')
   time.sleep(0.02)
  cmd+=['--ro-bind',str(hosts),'/etc/hosts','--ro-bind',str(relay_dir),'/tmp/competition-model']
  args=[str(TOOLS/'model_bridge.py'),'/tmp/competition-model',s['python'],*args]
 env={'HOME':str(home),'PATH':os.pathsep.join([str(pathlib.Path(s['python']).parent),str(NODE),str(BASE/'tools/node/node_modules/.bin'),str(BASE/'tools/ffmpeg/usr/bin'),str(BASE/'tools/ollama/bin'),'/usr/local/bin','/usr/bin','/bin']),'LD_LIBRARY_PATH':':'.join(str(BASE/'tools/ffmpeg/usr/lib/x86_64-linux-gnu'/x) for x in ['', 'blas', 'lapack']),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PYTHONUNBUFFERED':'1','VIRTUAL_ENV':s['env_dir'],'PLAYWRIGHT_BROWSERS_PATH':str(cache)}
 
 if not network:env['HF_HUB_OFFLINE']='1'
 for k,v in env.items():cmd+=['--setenv',k,v]
 config=student/'runtime.env'
 if config.exists():args=[str(TOOLS/'config_entry.py'),str(config),s['python'],*args]
 cmd+=['--chdir',s['project_dir'],'--',s['python'],*args]
 return cmd
if __name__=='__main__':
 parser=argparse.ArgumentParser(description='학생 원본 보존 실행기. 기본값은 외부 통신 차단입니다.')
 parser.add_argument('student',nargs='?',help='목록의 학생 ID 또는 이름')
 parser.add_argument('--list',action='store_true');parser.add_argument('--mode',choices=['offline','model','network'],default='offline',help='offline: 통신 차단, model: 제공 모델 서버와 로컬 Ollama만 허용, network: 인터넷 허용')
 parser.add_argument('arguments',nargs=argparse.REMAINDER)
 opt=parser.parse_args()
 if opt.list or not opt.student:
  for key,s in PROFILES.items():print(key,s['variant'])
  sys.exit()
 matches=[v for k,v in PROFILES.items() if opt.student in (k,v['student'])]
 if len(matches)!=1:parser.error('학생 ID 또는 이름을 정확하게 입력하세요.')
 s=matches[0];args=opt.arguments
 if args[:1]==['--']:args=args[1:]
 if not args:args=[s['entry']]
 sys.exit(subprocess.call(command(s,args,opt.mode=="network",opt.mode=="model")))
