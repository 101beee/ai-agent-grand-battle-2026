from __future__ import annotations
import pathlib,json,secrets,hmac,os,re,shutil
from fastapi import FastAPI,Request,HTTPException,UploadFile,File,Form
from fastapi.responses import HTMLResponse,RedirectResponse,FileResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
import engine
import input_files
ROOT=pathlib.Path(__file__).resolve().parent
(ROOT/'private').mkdir(parents=True,exist_ok=True)
PORT=int(os.environ.get('AGENT_WORKBENCH_PORT','8501'))
TOKEN_FILE=ROOT/'private/session.token'
if not TOKEN_FILE.exists():
 fd=os.open(TOKEN_FILE,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:f.write(secrets.token_urlsafe(32))
TOKEN=TOKEN_FILE.read_text().strip()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
@app.middleware('http')
async def auth(request:Request,call_next):
 if request.url.path=='/' and request.query_params.get('access'):
  if not hmac.compare_digest(request.query_params['access'],TOKEN):return HTMLResponse('잘못된 접근 링크입니다.',403)
  response=RedirectResponse('/',303);response.set_cookie('agentlab_session',TOKEN,httponly=True,samesite='strict',max_age=60*60*24*30);response.headers['Cache-Control']='no-store';return response
 if request.url.path=='/health':return JSONResponse({'status':'ok','app':'agent-workbench'})
 if not hmac.compare_digest(request.cookies.get('agentlab_session',''),TOKEN):
  return HTMLResponse('<meta charset="utf-8"><h2>에이전트 테스트 화면</h2><p>로컬 실행 파일 “앱 실행.sh”로 화면을 열어주세요.</p>',401)
 if request.method not in ['GET','HEAD']:
  origin=request.headers.get('origin')
  if origin and origin not in [f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}']:return JSONResponse({'detail':'허용되지 않은 요청입니다.'},403)
 response=await call_next(request);response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff';return response
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
@app.get('/api/catalog')
def catalog():
 d=engine.CATALOG
 tasks=[{k:v for k,v in t.items() if k!='assets'}|{'files':[input_files.metadata(t,pathlib.Path(p),i) for i,p in enumerate(t['assets'])]} for t in d['tasks']]
 return {'teams':d['teams'],'tasks':tasks,'image_credit':d['image_credit'],'image_source':'https://commons.wikimedia.org/wiki/File:GoldenGateBridge-001.jpg','image_license':'https://creativecommons.org/licenses/by/2.5/'}
@app.get('/api/tasks/{task_id}/files/{index}')
def task_file(task_id:str,index:int):
 _,path=input_files.asset_path(engine.CATALOG,task_id,index)
 return FileResponse(path,filename=path.name,media_type='application/octet-stream')
@app.get('/api/tasks/{task_id}/files/{index}/preview')
def task_file_preview(task_id:str,index:int):
 return input_files.preview(engine.CATALOG,task_id,index)
@app.get('/api/tasks/{task_id}/files/{index}/image')
def task_image(task_id:str,index:int):
 _,path=input_files.asset_path(engine.CATALOG,task_id,index);mime=input_files.RASTER.get(path.suffix.lower())
 if not mime:raise HTTPException(404)
 return FileResponse(path,media_type=mime)
@app.get('/api/tasks/{task_id}/files/{index}/html')
def task_html(task_id:str,index:int):
 _,path=input_files.asset_path(engine.CATALOG,task_id,index)
 if path.suffix.lower() not in ['.html','.htm']:raise HTTPException(404)
 return HTMLResponse(input_files.decode(path.read_bytes()),headers={'Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'",'Referrer-Policy':'no-referrer'})
@app.get('/api/tasks/{task_id}/files/{index}/entries/{entry}/image')
def task_archive_image(task_id:str,index:int,entry:int):
 data,mime=input_files.archive_image(engine.CATALOG,task_id,index,entry)
 return Response(data,media_type=mime)
@app.get('/api/history')
def history():
 with engine.LOCK:return [engine.public_run(r) for r in sorted(engine.RUNS.values(),key=lambda x:x['started_at'])]
@app.delete('/api/history')
def clear_history():
 try:return engine.clear_history()
 except RuntimeError as e:raise HTTPException(409,str(e))
@app.get('/api/batch')
def batch():return engine.public_batch()
@app.post('/api/batches')
def start_batch(team_id:str=Form(...),submission:str=Form(...),task_ids:list[str]=Form(...),network:bool=Form(True),timeout:int=Form(0)):
 try:return engine.start_batch(team_id,submission,network,0,task_ids)
 except (RuntimeError,ValueError,StopIteration) as e:raise HTTPException(409,str(e))
@app.post('/api/batches/{ident}/stop')
def stop_batch(ident:str):
 try:return engine.stop_batch(ident)
 except ValueError as e:raise HTTPException(404,str(e))
@app.get('/api/runs/{ident}')
def get_run(ident:str):
 if ident not in engine.RUNS:raise HTTPException(404,'실행 기록을 찾지 못했습니다.')
 return engine.public_run(engine.RUNS[ident])
@app.post('/api/runs')
async def run(team_id:str=Form(...),submission:str=Form(...),prompt:str=Form(''),task_id:str=Form(''),network:bool=Form(True),timeout:int=Form(0),recipient:str=Form(''),files:list[UploadFile]=File(default=[])):
 if task_id:
  task=next((t for t in engine.CATALOG['tasks'] if t['id']==task_id),None)
  if not task:raise HTTPException(422,'문제를 찾지 못했습니다.')
  prompt=task['prompt']
  if task_id in ['ohap-01','pig-01'] and recipient:
   recipients=[x.strip() for x in recipient.split(',')]
   if not 1<=len(recipients)<=8 or not all(re.fullmatch(r'[^\s@,]+@[^\s@,]+\.[^\s@,]+',x) for x in recipients):raise HTTPException(422,'메일 주소를 쉼표로 구분해 입력하세요.')
   prompt=prompt.replace(task['recipient'],', '.join(recipients))
 if not prompt.strip() or len(prompt)>100000:raise HTTPException(422,'문제는 1~100,000자로 입력하세요.')
 uploads=[]
 if len(files)>8:raise HTTPException(422,'파일은 한 번에 8개까지 첨부할 수 있습니다.')
 for f in files:
  name=pathlib.Path(f.filename.replace('\\','/')).name
  if not name or name.startswith('.') or name in ['agent.py','my_server.py','run.py','requirements.txt']:raise HTTPException(422,'다른 첨부 파일 이름을 사용하세요.')
  if pathlib.Path(name).suffix.lower() not in {'.pdf','.docx','.xlsx','.pptx','.csv','.tsv','.txt','.md','.json','.png','.jpg','.jpeg','.webp','.wav','.mp3','.m4a','.mp4','.zip','.dat','.bin','.sqlite','.db'}:raise HTTPException(422,'지원하는 문서, 이미지, 음성 또는 데이터 파일을 선택하세요.')
  data=await f.read(50*1024*1024+1)
  if len(data)>50*1024*1024:raise HTTPException(422,'첨부 파일은 각각 50MB 이하로 선택하세요.')
  uploads.append((name,data))
 try:return engine.start(team_id,submission,prompt,task_id or None,network,0,uploads)
 except (RuntimeError,ValueError,StopIteration) as e:raise HTTPException(409,str(e))
@app.post('/api/runs/{ident}/stop')
def stop(ident:str):
 if ident not in engine.RUNS:raise HTTPException(404)
 if engine.RUNS[ident]['status'] in ['preparing','running']:
  batch=engine.public_batch()
  if batch and batch['id']==engine.RUNS[ident].get('batch_id') and engine.batch_busy():engine.stop_batch(batch['id'])
  else:engine.stop(ident)
 return {'ok':True}
@app.get('/api/runs/{ident}/log')
def log(ident:str):
 if ident not in engine.RUNS:raise HTTPException(404)
 p=pathlib.Path(engine.RUNS[ident]['directory'])/'execution.log'
 if not p.exists():p.write_text(engine.redact(engine.RUNS[ident].get('raw','')))
 return FileResponse(p,filename='execution.log',media_type='text/plain')
@app.get('/api/runs/{ident}/artifacts/{index}')
def artifact(ident:str,index:int):
 if ident not in engine.RUNS:raise HTTPException(404)
 run=engine.RUNS[ident]
 try:a=run['artifacts'][index]
 except IndexError:raise HTTPException(404)
 p=(pathlib.Path(run['project'])/a['path']).resolve();root=pathlib.Path(run['project']).resolve()
 if not p.is_relative_to(root) or not p.is_file():raise HTTPException(403)
 return FileResponse(p,filename=a['name'])
@app.get('/api/reference/{task_id}')
def reference(task_id:str):
 path=ROOT/'private/references.json';refs=json.loads(path.read_text()) if path.exists() else {};text=refs.get(task_id,'')
 if task_id.startswith('ta-'):text=refs.get('ta-reference','')
 return {'text':text or '이 문제에는 별도로 제출된 정답 자료가 없습니다. 실행 결과와 원문 조건을 비교하세요.'}

@app.get('/api/runs/{ident}/preview/{index}')
def preview_html(ident:str,index:int):
 if ident not in engine.RUNS:raise HTTPException(404)
 run=engine.RUNS[ident]
 if index<0 or index>=len(run.get('artifacts',[])):raise HTTPException(404)
 artifact=run['artifacts'][index];root=pathlib.Path(run['project']).resolve();path=(root/artifact['path']).resolve()
 if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower() not in ['.html','.htm']:raise HTTPException(403)
 return HTMLResponse(path.read_text(encoding='utf-8',errors='replace'),headers={'Content-Security-Policy':"sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'",'Referrer-Policy':'no-referrer'})
