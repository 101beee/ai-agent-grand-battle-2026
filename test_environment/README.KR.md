[English](README.md) | 한국어

# 에이전트 테스트 화면

각 조가 제출한 에이전트를 채팅 형식으로 실행하는 로컬 웹 애플리케이션입니다. [결과 발표 화면](../presentation/README.KR.md)과 별도로 동작합니다.

## 시작

Python 3.11 이상에서 실행합니다.

```bash
cd test_environment
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python launch.py
```

Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`로 가상환경을 활성화합니다. 기본 주소는 `http://127.0.0.1:8501`입니다. 브라우저를 열지 않으려면 `python launch.py --no-browser`를 사용합니다. 포트는 `AGENT_WORKBENCH_PORT`로 바꿀 수 있습니다.

저장소에는 화면과 문제 목록이 포함됩니다. 실제 에이전트를 실행하려면 아래 설명에 따라 제출 코드와 개별 Python 환경, 입력 파일을 연결합니다. 제출본이 연결되지 않은 상태에서도 화면과 라이브러리를 볼 수 있으며, 실행 시 설정 안내가 표시됩니다.

## 사용

1. 왼쪽에서 조를 고르고 상단에서 제출본을 선택합니다.
2. 질문을 직접 입력하거나 TEST LIBRARY에서 조별 문제, 조교 문제, 히든 문제를 고릅니다.
3. 문제를 누르면 전체 지문과 입력 파일을 볼 수 있습니다. 파일이 연결되어 있으면 이미지, Excel, ZIP 내부 구성을 미리 볼 수 있습니다.
4. 실행 후 답변과 실시간 로그, 생성 파일을 확인합니다. 로그 맨 아래에서는 최신 출력을 따라가고, 위로 스크롤하면 읽던 위치를 유지합니다.
5. 순차 실행 패널에서 문제를 체크하고 **선택한 문제 실행**을 누릅니다. 선택한 문제만 목록 순서대로 실행하며, 앞선 실행과 정리가 끝난 뒤 다음 문제를 시작합니다.
6. **중지** 또는 **전체 중지**로 실행을 멈춥니다. **전체 기록 비우기**는 완료된 기록을 로컬 복구 보관함으로 이동합니다.

문제마다 보존된 원본에서 새 실행 복사본을 만듭니다. 화면은 제출 에이전트의 결과를 표시하며 정답을 대신 만들거나 에이전트를 고치지 않습니다. 애플리케이션 차원의 문제별 실행 제한시간은 없습니다. 제출 코드 내부의 제한은 그대로 적용됩니다.

## 구성된 실행 환경 연결

```bash
export AGENT_SUBMISSIONS_DIR=/absolute/path/to/private-submissions
export AGENT_CATALOG_PATH=/absolute/path/to/private-catalog.json
python launch.py
```

PowerShell에서는 `$env:AGENT_SUBMISSIONS_DIR = "C:\path\to\private-submissions"` 형식으로 설정합니다. 포함된 격리 실행기를 사용하려면 아래의 Linux 실행 환경을 준비합니다.

| 설정 | 용도 |
|---|---|
| `AGENT_SUBMISSIONS_DIR` | `profiles.json`, `pristine/`, 제출본별 실행 환경이 있는 로컬 디렉토리 |
| `AGENT_CATALOG_PATH` | 별도로 구성한 문제 목록. 생략하면 `data/catalog.json` 사용 |
| `AGENT_EXECUTOR_PATH` | 기존 실행기 `run_student.py` 경로. `command(profile, args, network, model_only, cleanup_callbacks)` 함수 제공 |
| `AGENT_WORKBENCH_PORT` | HTTP 포트. 기본값 `8501` |
| `AGENT_RUNTIME_ROOT` | 포함된 Linux 실행기에 연결할 Python 및 공용 런타임 경로 |
| `AGENT_NODE_BIN` | 도구 실행에 사용할 Node 실행 파일 디렉토리 |
| `AGENT_MODEL_HOST` | 모델 전용 모드에서 연결할 제공 로컬 모델의 HTTPS 호스트. 로컬 Ollama는 11434 포트 사용 |

`AGENT_SUBMISSIONS_DIR/tools/run_student.py`가 있으면 자동으로 사용하며, 없으면 포함된 [실행기](executor/run_student.py)를 사용합니다. 포함된 실행기는 Linux와 Bubblewrap(`bwrap`), 제출본별 환경이 필요합니다. Ubuntu에서는 `sudo apt install bubblewrap`으로 설치합니다. 다른 운영체제에서도 웹 화면을 볼 수 있지만 포함된 격리 실행기는 Linux용입니다.

새 실행 환경은 [profiles.example.json](data/profiles.example.json)을 기준으로 구성합니다. `pristine/<variant>/`에 코드 종류별 원본을 보관하고, 각 프로필에 코드 루트, 프로젝트 위치, 가상환경, Python 실행 파일과 진입 스크립트를 지정합니다. 프로필 ID는 문제 목록의 제출본 ID와 같아야 합니다. 포함된 실행기는 프로필의 코드 디렉토리 바로 위에 있는 `runtime.env`를 추가 설정으로 읽습니다. 제출 코드가 필요로 하는 모델 서버와 브라우저, 도구 의존성은 해당 실행 환경에 준비합니다.

## 입력 파일과 정답 참고

문제 목록에 적힌 파일을 `private/inputs/`에 두거나, 별도의 문제 목록에서 파일 경로를 지정합니다. 상대 경로는 애플리케이션 디렉토리를 기준으로 해석합니다. 없는 파일은 파일명과 연결 안내를 표시합니다. 얼굴 학습 ZIP은 로컬 입력 파일로 제공하며, 별도 평가 이미지와 정답은 평가기 전용 디렉토리에 보관합니다.

조교용 참고 답안은 문제 ID를 키로 하는 `private/references.json`에 둘 수 있습니다. 참고 보기 버튼에 표시되며 에이전트 실행에 첨부하지 않습니다.

## 얼굴 분류 평가

제공된 평가기를 `private/face-evaluation/dataset/이미지인식_평가기/`에 설치합니다. `evaluator.py`, `classes.json`, `test/` 구조를 유지합니다. 실행에서 예측 코드와 가중치가 생성된 뒤 평가합니다.

```bash
python tools/evaluate_faces.py RUN_ID --submission work/predict.py --checkpoint work/best_model.pt
```

경로는 해당 실행의 프로젝트 디렉토리 기준입니다. 추론은 정답과 네트워크를 차단한 별도 복사본에서 진행하고, 이후 원본 평가기로 채점합니다. 제출 소스와 가중치는 수정하지 않습니다. 결과는 `private/face-evaluation/jobs/`에 저장됩니다.

## 파일 구성

| 경로 | 용도 |
|---|---|
| `app.py`, `engine.py` | 로컬 인증, HTTP API, 실행 대기열 |
| `static/` | 조 선택, 채팅, 문제 라이브러리, 입력 미리보기 |
| `data/catalog.json` | 공개 문제와 팀 목록 |
| `executor/` | Linux 격리 실행기, 설정 로더, 모델 연결 |
| `private/` | 로컬 실행 설정, 참고 답안, 평가 데이터 |
| `runs/` | 실행별 코드 복사본, 로그, 답변, 생성 파일 |

마지막 두 디렉토리는 로컬에서 생성되며 Git에 포함되지 않습니다.
