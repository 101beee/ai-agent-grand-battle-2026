"""Read-only previews of the exact inputs attached to a catalog task."""
from pathlib import Path,PurePosixPath
from collections import Counter
import csv,io,json,mimetypes,zipfile
from fastapi import HTTPException
RASTER={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gif':'image/gif','.bmp':'image/bmp'}
TEXT={'.txt','.md','.py','.json','.csv','.tsv','.html','.htm','.yaml','.yml'}

def asset_path(catalog,task_id,index):
 task=next((t for t in catalog['tasks'] if t['id']==task_id),None)
 if task is None or index<0 or index>=len(task.get('assets',[])):raise HTTPException(404,'입력 파일을 찾지 못했습니다.')
 path=Path(task['assets'][index])
 if not path.is_file():raise HTTPException(404,'입력 파일을 찾지 못했습니다.')
 return task,path

def metadata(task,path,index):
 ext=path.suffix.lower();base=f'/api/tasks/{task["id"]}/files/{index}'
 kind='image' if ext in RASTER else 'archive' if ext=='.zip' else 'spreadsheet' if ext in ['.xlsx','.xls'] else 'html' if ext in ['.html','.htm'] else 'text' if ext in TEXT else 'file'
 if not path.is_file():return {'id':index,'name':path.name,'bytes':0,'kind':'file','missing':True,'download_url':None,'preview_url':None,'image_url':None,'common':task['id'].startswith('ta-') and path.name not in task['prompt']}
 info={'id':index,'name':path.name,'bytes':path.stat().st_size,'kind':kind,'download_url':base,'preview_url':base+'/preview','image_url':base+'/image' if kind=='image' else None,'common':task['id'].startswith('ta-') and path.name not in task['prompt']}
 if kind=='archive':
  overview=zip_preview(path,base)
  info['archive_summary']={k:overview[k] for k in ['files','class_count','extensions']}
  info['archive_summary']['splits']=[{k:v for k,v in s.items() if k in ['name','images','label_rows']} for s in overview['splits']]
 return info

def decode(data):
 for encoding in ['utf-8-sig','cp949']:
  try:return data.decode(encoding)
  except UnicodeDecodeError:pass
 return data.decode('utf-8',errors='replace')

def visible_member(info):
 parts=PurePosixPath(info.filename).parts
 return not info.is_dir() and '__MACOSX' not in parts and not any(p.startswith('._') or p=='.DS_Store' for p in parts)

def zip_preview(path,base):
 with zipfile.ZipFile(path) as archive:
  infos=archive.infolist()
  if len(infos)>50000:raise HTTPException(413,'파일 목록이 너무 큽니다.')
  files=[(i,x) for i,x in enumerate(infos) if visible_member(x)]
  extensions=Counter(Path(x.filename).suffix.lower() or '(확장자 없음)' for _,x in files)
  groups={}
  for _,x in files:
   parent=str(PurePosixPath(x.filename).parent);g=groups.setdefault(parent,{'path':parent,'files':0,'images':0,'bytes':0})
   g['files']+=1;g['bytes']+=x.file_size;g['images']+=int(Path(x.filename).suffix.lower() in RASTER)
  # Include every folder in the tree. Large image folders expose a few names
  # and samples, while retaining their full exact file count.
  folders=sorted(groups.values(),key=lambda g:g['path'])
  root_files=[]
  for _,x in files:
   if Path(x.filename).suffix.lower() not in RASTER:
    root_files.append({'path':x.filename,'bytes':x.file_size})
  if len(root_files)>80:root_files=root_files[:80]
  splits=[]
  for name in ['train','val','validation','test']:
   subset=[(i,x) for i,x in files if name in [p.casefold() for p in PurePosixPath(x.filename).parts[:-1]]]
   if not subset:continue
   images=[(i,x) for i,x in subset if Path(x.filename).suffix.lower() in RASTER]
   labels=next((x for _,x in subset if PurePosixPath(x.filename).name.casefold()=='labels.csv' and x.file_size<2*1024**2),None)
   item={'name':name,'files':len(subset),'images':len(images),'label_file':labels.filename if labels else None,'samples':[{'name':PurePosixPath(x.filename).name,'url':base+f'/entries/{i}/image'} for i,x in images[:4]]}
   if labels:
    rows=list(csv.DictReader(io.StringIO(decode(archive.read(labels)))))
    item['label_rows']=len(rows)
   splits.append(item)
  classes=next((x for _,x in files if PurePosixPath(x.filename).name=='classes.json' and x.file_size<256*1024),None)
  class_count=None
  if classes:
   try:
    value=json.loads(decode(archive.read(classes)));class_count=len(value) if isinstance(value,(list,dict)) else None
   except (ValueError,TypeError):pass
  samples=[]
  if not splits:samples=[{'name':PurePosixPath(x.filename).name,'url':base+f'/entries/{i}/image'} for i,x in files if Path(x.filename).suffix.lower() in RASTER][:8]
  return {'kind':'archive','files':len(files),'expanded_bytes':sum(x.file_size for _,x in files),'extensions':[{'extension':k,'count':v} for k,v in sorted(extensions.items())],'folders':folders[:150],'folder_count':len(folders),'documents':root_files,'splits':splits,'class_count':class_count,'samples':samples}

def preview(catalog,task_id,index):
 task,path=asset_path(catalog,task_id,index);info=metadata(task,path,index);base=info['download_url']
 if info['kind']=='archive':return zip_preview(path,base)
 if info['kind']=='image':return {'kind':'image','url':base+'/image'}
 if info['kind']=='html':return {'kind':'html','url':base+'/html'}
 if info['kind']=='spreadsheet':
  # Keep formatting-dependent puzzle inputs in their original workbook form.
  if task_id=='hidden-01':return {'kind':'spreadsheet','sheets':[],'original_layout':True}
  from openpyxl import load_workbook
  workbook=load_workbook(path,read_only=False,data_only=True,keep_links=False)
  try:
   sheets=[]
   for sheet in workbook:
    if sheet.sheet_state!='visible':continue
    columns=[c for c in range(1,min(sheet.max_column,24)+1) if not sheet.column_dimensions[sheet.cell(1,c).column_letter].hidden]
    rows=[]
    for r in range(1,min(sheet.max_row,80)+1):
     if sheet.row_dimensions[r].hidden:continue
     rows.append(['' if sheet.cell(r,c).value is None else str(sheet.cell(r,c).value) for c in columns])
     if len(rows)>=30:break
    sheets.append({'name':sheet.title,'rows':rows,'total_rows':sheet.max_row,'total_columns':sheet.max_column})
   return {'kind':'spreadsheet','sheets':sheets}
  finally:workbook.close()
 if info['kind']=='text':
  with path.open('rb') as f:data=f.read(100001)
  return {'kind':'text','text':decode(data[:100000]),'truncated':len(data)>100000}
 return {'kind':'file'}

def archive_image(catalog,task_id,index,entry):
 _,path=asset_path(catalog,task_id,index)
 if path.suffix.lower()!='.zip':raise HTTPException(404)
 with zipfile.ZipFile(path) as archive:
  infos=archive.infolist()
  if entry<0 or entry>=len(infos):raise HTTPException(404)
  info=infos[entry];mime=RASTER.get(Path(info.filename).suffix.lower())
  if not mime or not visible_member(info):raise HTTPException(404)
  if info.file_size>10*1024**2:raise HTTPException(413)
  return archive.read(info),mime
