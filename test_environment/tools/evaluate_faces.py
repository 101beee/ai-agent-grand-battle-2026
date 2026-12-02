#!/usr/bin/env python3
"""Run the supplied face evaluator without exposing its test labels to submission code."""
from pathlib import Path
import argparse,importlib.util,json,os,re,shutil,signal,subprocess,sys,uuid
ROOT=Path(__file__).resolve().parents[1];LAB=Path(os.environ.get('AGENT_SUBMISSIONS_DIR',str(ROOT/'private/submissions'))).expanduser().resolve();PRIVATE=ROOT/'private/face-evaluation'

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('run_id',help='웹 실행 기록의 ID')
 parser.add_argument('--submission',default='predict.py',help='생성된 predict.py의 작업 폴더 기준 상대 경로')
 parser.add_argument('--checkpoint',required=True,help='학습 가중치의 작업 폴더 기준 상대 경로')
 parser.add_argument('--timeout',type=int,default=0,help='선택적 추론 제한 시간(초), 기본 0은 제한 없음')
 args=parser.parse_args()
 if not re.fullmatch(r'[0-9a-f]{32}',args.run_id) or args.timeout<0:parser.error('실행 ID와 제한 시간을 확인하세요.')
 record=ROOT/'runs'/args.run_id/'result.json'
 if not record.is_file():parser.error('실행 결과를 찾지 못했습니다.')
 run=json.loads(record.read_text());profiles=json.loads((LAB/'profiles.json').read_text());profile=dict(profiles[run['submission']])
 project=record.parent/'code'/Path(profile['project_dir']).relative_to(profile['code_dir']);project=project.resolve()
 for name in [args.submission,args.checkpoint]:
  path=(project/name).resolve()
  if Path(name).is_absolute():parser.error('작업 폴더 기준 상대 경로를 입력하세요.')
  if not path.is_relative_to(project) or not path.is_file():parser.error('제출 코드와 가중치는 해당 실행 작업 폴더 안의 실제 파일이어야 합니다.')
 dataset=PRIVATE/'dataset/이미지인식_평가기';job=PRIVATE/'jobs'/uuid.uuid4().hex;code=job/'code';code.mkdir(parents=True,mode=0o700)
 shutil.copytree(project,code/'submission',symlinks=True,ignore=shutil.ignore_patterns('.git','__pycache__','.cache'))
 shutil.copy2(dataset/'evaluator.py',code/'evaluator.py');shutil.copytree(dataset/'test/images',code/'images')
 # The inference job contains no test labels. Scoring runs separately below.
 profile.update(code_dir=str(code),project_dir=str(code/'submission'))
 spec=importlib.util.spec_from_file_location('student_launcher',os.environ.get('AGENT_EXECUTOR_PATH',str(LAB/'tools/run_student.py' if (LAB/'tools/run_student.py').exists() else ROOT/'executor/run_student.py')));launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)
 command=[str(code/'evaluator.py'),'predict','--submission',str(code/'submission'/args.submission),'--checkpoint',str(code/'submission'/args.checkpoint),'--images',str(code/'images'),'--device','cpu','--output',str(code/'predictions.csv')]
 process=subprocess.Popen(launcher.command(profile,command),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
 try:log,_=process.communicate(timeout=args.timeout or None)
 except subprocess.TimeoutExpired:
  os.killpg(process.pid,signal.SIGKILL);log,_=process.communicate();(job/'inference.log').write_text(log);print('추론 제한 시간 초과:',job);return 1
 (job/'inference.log').write_text(log)
 if process.returncode:
  print('제출 코드 추론 실패. 원본을 수정하지 않았습니다. 로그:',job/'inference.log');return process.returncode
 result=subprocess.run([sys.executable,str(dataset/'evaluator.py'),'score','--predictions',str(code/'predictions.csv'),'--labels',str(dataset/'test/labels.csv'),'--classes',str(dataset/'classes.json'),'--output',str(job/'score_report.json')],capture_output=True,text=True)
 (job/'score.log').write_text(result.stdout+result.stderr);print(result.stdout or result.stderr);print('평가 결과:',job/'score_report.json');return result.returncode

if __name__=='__main__':raise SystemExit(main())
