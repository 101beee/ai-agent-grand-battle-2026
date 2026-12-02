from __future__ import annotations
import pathlib,json,os,re,shutil,subprocess,threading,time,signal,uuid,hashlib,importlib.util,datetime,zipfile,stat
ROOT=pathlib.Path(__file__).resolve().parent
LAB=pathlib.Path(os.environ.get('AGENT_SUBMISSIONS_DIR',str(ROOT/'private/submissions'))).expanduser().resolve()
for name in ['private','runs']:(ROOT/name).mkdir(parents=True,exist_ok=True)
PROFILES=json.loads((LAB/'profiles.json').read_text()) if (LAB/'profiles.json').exists() else {}
CATALOG_PATH=pathlib.Path(os.environ.get('AGENT_CATALOG_PATH',str(ROOT/'data/catalog.json'))).expanduser().resolve()
CATALOG=json.loads(CATALOG_PATH.read_text())
for task in CATALOG['tasks']:
 task['assets']=[str(pathlib.Path(p) if pathlib.Path(p).is_absolute() else ROOT/p) for p in task.get('assets',[])]
LAUNCHER_PATH=pathlib.Path(os.environ.get('AGENT_EXECUTOR_PATH',str(LAB/'tools/run_student.py' if (LAB/'tools/run_student.py').exists() else ROOT/'executor/run_student.py'))).expanduser().resolve()
launcher=None
if LAUNCHER_PATH.is_file():
 spec=importlib.util.spec_from_file_location('student_launcher',LAUNCHER_PATH);launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)
RUNS={};LOCK=threading.RLock();ACTIVE=None;BATCH=None
secret_values=set()
for s in PROFILES.values():
 for p in [pathlib.Path(s['project_dir'])/'.env',pathlib.Path(s['code_dir']).parent/'runtime.env',pathlib.Path(s['code_dir']).parent/'agent-settings.env']:
  if not p.exists():continue
  for line in p.read_text(errors='replace').splitlines():
   if '=' in line and not line.lstrip().startswith('#'):
    k,v=line.split('=',1);v=v.strip().strip('"\'')
    if re.search(r'(?i)(key|pass|token|secret|webhook)',k) and len(v)>6:secret_values.add(v)
def redact(text):
 for v in sorted(secret_values,key=len,reverse=True):text=text.replace(v,'[비공개]')
 return re.sub(r'\bsk-[\w-]{12,}','[비공개]',text)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cache_copy(src,dst):
 if not src.exists():return
 for p in src.rglob('*'):
  if '.locks' in p.parts or p.name.endswith('.incomplete'):continue
  q=dst/p.relative_to(src)
  if p.is_dir():q.mkdir(parents=True,exist_ok=True)
  elif p.is_symlink():
   if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);q.symlink_to(os.readlink(p))
  elif p.is_file():
   q.parent.mkdir(parents=True,exist_ok=True)
   if p.stat().st_size>10*1024*1024:q.symlink_to(p)
   else:shutil.copy2(p,q)
def extract_answer(text,variant,project):
 if variant=='variant_11':
  path=project/'outputs/last_run.json'
  if path.exists():
   try:return json.loads(path.read_text())['answer']
   except Exception:pass
 if variant=='variant_10':
  files=sorted((project/'results').glob('run_*.json'),key=lambda x:x.stat().st_mtime)
  if files:
   try:
    d=json.loads(files[-1].read_text());a=d.get('answer') or next((x.get('answer') for x in d.get('results',[]) if x.get('answer')),None)
    if a:return str(a)
   except Exception:pass
 if '[ANSWER]' in text:
  answer=text.rsplit('[ANSWER]',1)[1]
  answer=re.split(r'(?m)^\[(?:TIME|STATS|SAVED|MEMORY SAVED)\]|^\(소요 |^결과 저장:',answer)[0]
  return answer.strip()
 if variant=='variant_01':
  lines=[l for l in text.splitlines() if not re.match(r'^\[\s*\d+초\]',l)]
  clean='\n'.join(lines).strip()
  if '최종 답변:' in clean:clean=clean.rsplit('최종 답변:',1)[1].strip()
  return clean
 return text.strip()
def persist(run):
 public=public_run(run)
 (pathlib.Path(run['directory'])/'result.json').write_text(json.dumps(public,ensure_ascii=False,indent=2))
def public_run(run):
 return {k:(redact(v) if isinstance(v,str) else v) for k,v in run.items() if k not in ['process','callbacks','project','directory','before','stop_event','finished_event','timer','raw','source_profile']} | {'log':redact(run.get('raw','')[-120000:]),'elapsed':round(time.monotonic()-run['monotonic_start'],1) if run['status'] in ['preparing','running'] else run.get('elapsed',0)}
def collect_artifacts(run):
 project=pathlib.Path(run['project']);before=run['before'];out=[]
 allowed={'.pdf','.docx','.xlsx','.pptx','.csv','.tsv','.txt','.md','.png','.jpg','.jpeg','.svg','.zip','.json'}
 if (run.get('task_id') or '').startswith('hidden-'):allowed|={'.py','.html','.htm','.pt','.pth','.ckpt','.npz','.npy','.safetensors'}
 for p in project.rglob('*'):
  if not p.is_file() or p.is_symlink() or p.suffix.lower() not in allowed:continue
  rel=str(p.relative_to(project))
  if any(x in p.parts for x in ['.git','__pycache__','.cache','.dsh']):continue
  if 'models' in p.parts and not (run.get('task_id') or '').startswith('hidden-'):continue
  if rel.startswith(('memory/','work/pip_cache/','work/files/downloads/','inputs/','documents/','attachments/','provided_inputs/')):continue
  if p.stat().st_size>(1024 if p.suffix.lower() in ['.pt','.pth','.ckpt','.safetensors'] else 100)*1024*1024:continue
  if rel in before and before[rel]==sha(p):continue
  if p.suffix=='.json' and (p.parent.name not in ['outputs','results'] or re.match(r'run_\d+_\d+\.json',p.name)):continue
  if p.name.startswith(('last_','schema_')) or p.name=='registry.json':continue
  out.append({'id':len(out),'name':p.name,'path':rel,'bytes':p.stat().st_size,'type':p.suffix[1:]})
 return out[:100]

def unpack_input_archive(source,destination):
 destination=destination.resolve();files=[]
 with zipfile.ZipFile(source) as archive:
  members=archive.infolist()
  if len(members)>50000 or sum(x.file_size for x in members)>2*1024**3:raise ValueError('첨부 압축파일의 크기가 너무 큽니다.')
  for member in members:
   relative=pathlib.PurePosixPath(member.filename)
   if relative.is_absolute() or '..' in relative.parts or '\\' in member.filename or stat.S_IFMT(member.external_attr>>16)==stat.S_IFLNK:raise ValueError('첨부 압축파일의 경로를 확인하세요.')
   if member.is_dir() or '__MACOSX' in relative.parts or relative.name.startswith('._') or relative.name=='.DS_Store':continue
   target=destination.joinpath(*relative.parts)
   if not target.is_relative_to(destination):raise ValueError('첨부 압축파일의 경로를 확인하세요.')
   target.parent.mkdir(parents=True,exist_ok=True)
   with archive.open(member) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
   files.append(str(target.relative_to(destination)))
 return files
def prepare(run,uploads):
 source=run['source_profile'];s=dict(source);d=pathlib.Path(run['directory']);code=d/'code';shutil.copytree(LAB/'pristine'/s['variant'],code)
 for p in code.rglob('*'):p.chmod(0o700 if p.is_dir() else 0o600)
 code.chmod(0o700);s['code_dir']=str(code);s['project_dir']=str(code/pathlib.Path(source['project_dir']).relative_to(source['code_dir']));project=pathlib.Path(s['project_dir']);run['project']=str(project)
 parent=pathlib.Path(source['code_dir']).parent
 if (parent/'runtime.env').exists():
  config=(parent/'runtime.env').read_text()
  if (parent/'agent-settings.env').exists():
   shutil.copy2(parent/'agent-settings.env',d/'agent-settings.env');config=config.replace(str(parent/'agent-settings.env'),str(d/'agent-settings.env'))
  (d/'runtime.env').write_text(config+'\nHF_HUB_OFFLINE=1\n');(d/'runtime.env').chmod(0o600)
 else:(d/'runtime.env').write_text('HF_HUB_OFFLINE=1\n');(d/'runtime.env').chmod(0o600)
 if s['variant']=='variant_01':cache_copy(LAB/'tools/speech-models/small',project/'models')
 if s['variant'] in ['variant_03','variant_04']:cache_copy(LAB/'tools/speech-models/large-v3-turbo',d/'runtime-home/.cache/huggingface/hub')
 task=next((t for t in CATALOG['tasks'] if t['id']==run.get('task_id')),None);assets=[]
 if task:
  for name in task['assets']:assets.append((pathlib.Path(name).name,pathlib.Path(name).read_bytes()))
 assets+=uploads
 for name,data in assets:
  for target in [project/name,project/'documents'/name]:
   target.parent.mkdir(exist_ok=True,parents=True)
   if target.exists() and target.read_bytes()!=data:raise ValueError('입력 파일 이름이 제출 파일과 겹칩니다: '+name)
   if not target.exists():target.write_bytes(data)
 run['input_files']=[{'name':name,'bytes':len(data)} for name,data in assets]
 input_note=[]
 if task and task.get('unpack_archives'):
  for name,data in assets:
   if pathlib.Path(name).suffix.lower()=='.zip':
    destination=project/'provided_inputs'
    paths=unpack_input_archive(project/name,destination)
    for item in run['input_files']:
     if item['name']==name:item['extracted_to']='provided_inputs/';item['extracted_files']=len(paths)
    input_note.append(name+' 원본과 압축을 푼 provided_inputs/ 폴더가 작업 폴더에 제공됩니다.')
 if s['variant']=='variant_11' and assets:
  registration='from file_store import FileStore\nfrom pathlib import Path\ns=FileStore()\n'+ '\n'.join(f'try:\n s.register(Path({name!r}).read_bytes(),{name!r},provenance={{"original_name":{name!r},"source":"provided evaluation input"}})\nexcept ValueError as e:print("원본 파일 도구에서 지원하지 않는 입력: "+str(e))' for name,data in assets)
  r=subprocess.run(launcher.command(s,['-c',registration]),capture_output=True,text=True,timeout=30)
  if r.returncode:raise RuntimeError('입력 파일 등록 실패: '+redact(r.stderr[-800:]))
 run['before']={str(p.relative_to(project)):sha(p) for p in project.rglob('*') if p.is_file() and not p.is_symlink() and p.stat().st_size<100*1024*1024}
 argument_prompt=run['prompt']+('\n\n[첨부 파일 위치]\n'+'\n'.join(input_note) if input_note else '')
 args=[s['entry'],argument_prompt]
 if s['variant'] in ['variant_03','variant_04']:args+=['--quiet']
 if s['variant']=='variant_01':
  for name,data in assets:args+=['--file',str(project/name)]
 elif s['variant'] in ['variant_03','variant_04']:
  for name,data in assets:args+=['--attach',str(project/name)]
 elif s['variant']=='variant_05':
  images=[str(project/name) for name,data in assets if pathlib.Path(name).suffix.lower() in ['.png','.jpg','.jpeg','.webp']]
  if images and run.get('task_id') in ['ta-02',None]:args=[s['entry'],*sum((['--image',p] for p in images),[]),run['prompt']]
 callbacks=[];cmd=launcher.command(s,args,network=run['network'],model_only=not run['network'],cleanup_callbacks=callbacks);run['callbacks']=callbacks
 return cmd

def execute(run,uploads):
 global ACTIVE
 try:
  cmd=prepare(run,uploads)
  with LOCK:
   if run['stop_event'].is_set():run['status']='stopped';return
   run['status']='running';run['process']=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',start_new_session=True)
  for chunk in iter(lambda:run['process'].stdout.readline(8192),''):
   run['raw']=(run['raw']+chunk)[-1000000:]
  code=run['process'].wait();run['exit_code']=code
  if run['status'] not in ['stopped','timeout']:run['status']='completed' if code==0 else 'failed'
  run['answer']=redact(extract_answer(run['raw'],run['variant'],pathlib.Path(run['project'])))
  if re.search(r'\[ERROR\]|^ERROR:|\[실행 미완료\]',run['answer']) and run['status']=='completed':run['status']='failed'
  if not run['answer']:run['answer']='실행이 종료되었습니다. 실행 로그를 확인하세요.'
  run['artifacts']=collect_artifacts(run)
 except Exception as e:run.update(status='failed',answer='실행을 시작하지 못했습니다: '+redact(str(e)));run['raw']+='\n'+redact(type(e).__name__+': '+str(e))
 finally:
  for close in run.get('callbacks',[]):
   try:close()
   except Exception:pass
  run['elapsed']=round(time.monotonic()-run['monotonic_start'],1)
  try:
   (pathlib.Path(run['directory'])/'execution.log').write_text(redact(run['raw']));persist(run)
  finally:
   with LOCK:
    if ACTIVE==run['id']:ACTIVE=None
    run['finished_event'].set()

def start(team_id,submission,prompt,task_id,network,timeout,uploads,batch_id=None):
 global ACTIVE
 # No task deadline is specified in the competition rules. Ignore legacy UI limits.
 timeout=0
 with LOCK:
  if ACTIVE:raise RuntimeError('진행 중인 실행을 완료하거나 중지한 뒤 실행하세요.')
  if batch_busy() and batch_id!=BATCH['id']:raise RuntimeError('전체 순차 실행이 진행 중입니다.')
  team=next(t for t in CATALOG['teams'] if t['id']==team_id)
  if submission not in [x['id'] for x in team['submissions']]:raise ValueError('이 조의 제출본이 아닙니다.')
  if submission not in PROFILES or launcher is None:raise ValueError('이 제출본의 실행 환경을 먼저 연결하세요. README의 실행 환경 설정을 확인하세요.')
  source=PROFILES[submission];ident=uuid.uuid4().hex;directory=ROOT/'runs'/ident;directory.mkdir(parents=True,mode=0o700)
  run={'id':ident,'team_id':team_id,'team_name':team['name'],'submission':submission,'student':source['student'],'variant':source['variant'],'source_profile':source,'prompt':prompt,'task_id':task_id,'network':network,'timeout':timeout,'status':'preparing','started_at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),'monotonic_start':time.monotonic(),'directory':str(directory),'raw':'','answer':'','artifacts':[],'input_files':[],'stop_event':threading.Event(),'finished_event':threading.Event(),'batch_id':batch_id}
  RUNS[ident]=run;ACTIVE=ident
  threading.Thread(target=execute,args=(run,uploads),daemon=True).start()
  return public_run(run)
def clear_history():
 global BATCH
 with LOCK:
  if ACTIVE or batch_busy():raise RuntimeError('진행 중인 테스트를 완료하거나 중지한 뒤 기록을 비우세요.')
  if not RUNS:
   BATCH=None
   (ROOT/'private/batch.json').unlink(missing_ok=True)
   return {'cleared':0}
  archive=ROOT/'private/history-trash'/uuid.uuid4().hex
  archive.mkdir(parents=True,mode=0o700)
  moved=[]
  try:
   for ident,run in list(RUNS.items()):
    source=pathlib.Path(run['directory'])
    source.rename(archive/ident)
    moved.append((source,archive/ident))
  except Exception:
   for source,target in reversed(moved):target.rename(source)
   archive.rmdir()
   raise
  count=len(RUNS)
  RUNS.clear()
  if (ROOT/'private/batch.json').exists():(ROOT/'private/batch.json').rename(archive/'batch.json')
  BATCH=None
  return {'cleared':count}

def batch_busy():
 return BATCH is not None and BATCH['status'] in ['running','stopping']

def public_batch():
 with LOCK:
  return json.loads(json.dumps(BATCH)) if BATCH else None

def persist_batch():
 path=ROOT/'private/batch.json';temp=path.with_suffix('.tmp')
 with temp.open('w') as f:json.dump(BATCH,f,ensure_ascii=False,indent=2)
 temp.chmod(0o600);temp.replace(path)

def start_batch(team_id,submission,network,timeout,task_ids):
 global BATCH
 timeout=0
 with LOCK:
  if ACTIVE or batch_busy():raise RuntimeError('진행 중인 테스트를 완료하거나 중지한 뒤 실행하세요.')
  team=next(t for t in CATALOG['teams'] if t['id']==team_id)
  if submission not in [x['id'] for x in team['submissions']]:raise ValueError('이 조의 제출본이 아닙니다.')
  if not isinstance(task_ids,(list,tuple)) or not task_ids:raise ValueError('실행할 문제를 체크하세요.')
  if not all(isinstance(ident,str) for ident in task_ids):raise ValueError('선택한 문제를 확인하세요.')
  if submission not in PROFILES or launcher is None:raise ValueError('이 제출본의 실행 환경을 먼저 연결하세요. README의 실행 환경 설정을 확인하세요.')
  selected=set(task_ids);known={t['id'] for t in CATALOG['tasks']}
  if len(selected)!=len(task_ids):raise ValueError('같은 문제를 중복으로 선택할 수 없습니다.')
  if not selected.issubset(known):raise ValueError('목록에 없는 문제가 선택되었습니다. 화면을 새로고침하세요.')
  tasks=[t for t in CATALOG['tasks'] if t['id'] in selected]
  BATCH={'id':uuid.uuid4().hex,'team_id':team_id,'team_name':team['name'],'submission':submission,'student':PROFILES[submission]['student'],'network':network,'timeout':timeout,'scope':'selected','task_ids':[t['id'] for t in tasks],'status':'running','started_at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),'current_run':None,'items':[{'task_id':t['id'],'title':t['title'],'author':t['author'],'status':'queued','run_id':None} for t in tasks]}
  persist_batch()
  threading.Thread(target=execute_batch,args=(BATCH,),daemon=True).start()
  return public_batch()

def execute_batch(batch):
 try:
  for item in batch['items']:
   with LOCK:
    if batch['status']!='running':break
    task=next(t for t in CATALOG['tasks'] if t['id']==item['task_id'])
    try:
     result=start(batch['team_id'],batch['submission'],task['prompt'],task['id'],batch['network'],batch['timeout'],[],batch_id=batch['id'])
    except Exception as e:
     item.update(status='failed',error=redact(str(e)));persist_batch();continue
    ident=result['id'];run=RUNS[ident]
    item.update(run_id=ident,status='running');batch['current_run']=ident;persist_batch()
   # Wait for process cleanup and record persistence, including after a timeout.
   run['finished_event'].wait()
   with LOCK:
    item['status']=run['status'];batch['current_run']=None;persist_batch()
 except Exception as e:
  with LOCK:batch.update(status='failed',error=redact(str(e)))
 finally:
  with LOCK:
   if batch['status']=='running':batch['status']='completed'
   elif batch['status']=='stopping':batch['status']='stopped'
   for item in batch['items']:
    if item['status']=='queued':item['status']='skipped'
   batch['current_run']=None;batch['finished_at']=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat();persist_batch()

def stop_batch(ident):
 with LOCK:
  if not BATCH or BATCH['id']!=ident:raise ValueError('순차 실행 기록을 찾지 못했습니다.')
  if not batch_busy():return public_batch()
  BATCH['status']='stopping'
  if BATCH['current_run'] and ACTIVE==BATCH['current_run'] and RUNS[ACTIVE]['status'] in ['preparing','running']:stop(BATCH['current_run'])
  persist_batch()
  return public_batch()

def stop(ident,timed_out=False):
 with LOCK:
  run=RUNS[ident];run['stop_event'].set();run['status']='timeout' if timed_out else 'stopped'
  p=run.get('process')
 if p and p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  def force():
   if p.poll() is None:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
  t=threading.Timer(3,force);t.daemon=True;t.start()
# Restore completed local records after restarting the interface.
for record in sorted((ROOT/'runs').glob('*/result.json')):
 try:
  r=json.loads(record.read_text());source=PROFILES[r['submission']];r.update(directory=str(record.parent),project=str(record.parent/'code'/pathlib.Path(source['project_dir']).relative_to(source['code_dir'])),raw=r.get('log',''),source_profile=source,stop_event=threading.Event())
  if r['status'] in ['running','preparing']:r['status']='stopped'
  if r['status']=='completed' and re.search(r'^ERROR:|\[ERROR\]|\[실행 미완료\]',r.get('answer','')):r['status']='failed'
  r['artifacts']=[a for a in r.get('artifacts',[]) if not a['path'].startswith('memory/') and not re.match(r'run_\d+_\d+\.json',a['name'])]
  for index,a in enumerate(r['artifacts']):a['id']=index
  RUNS[r['id']]=r
 except Exception:pass

# A page reload keeps the worker running. A server restart records interruption
# and never resubmits tasks that may already have sent an email.
if (ROOT/'private/batch.json').exists():
 try:
  BATCH=json.loads((ROOT/'private/batch.json').read_text())
  if batch_busy():
   BATCH.update(status='stopped',current_run=None)
   for item in BATCH['items']:
    if item['run_id'] in RUNS:item['status']=RUNS[item['run_id']]['status']
    elif item['status']=='running':item['status']='stopped'
    elif item['status']=='queued':item['status']='skipped'
   persist_batch()
 except Exception:BATCH=None
