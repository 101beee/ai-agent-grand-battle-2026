[English](README.md) | 한국어

# 결과 발표 화면

일곱 문제와 조별 결과를 차례로 공개한 뒤 메달 단상과 최종 리더보드를 보여주는 독립된 발표 화면입니다. [공개 성적](../leaderboard/README.KR.md)을 반영했습니다.

## 다른 컴퓨터에서 실행

[AI_AGENT_results_portable.zip](AI_AGENT_results_portable.zip)을 내려받아 압축을 풀고, `AI_AGENT_results.html`을 최신 브라우저에서 엽니다. [index.html](index.html) 한 파일만 내려받아 직접 열어도 됩니다.

HTML에 포스터 그림, 한글 글꼴, 디자인, 결과 데이터와 프로그램이 모두 들어 있습니다. 인터넷 연결, 로그인, 설치, Python, 로컬 서버가 필요하지 않습니다.

## 발표 진행

1. 첫 화면에서 **결과 공개 시작**을 누릅니다.
2. 문제 제목과 아직 공개되지 않은 일곱 팀이 표시됩니다.
3. 클릭할 때마다 1조부터 7조까지 한 팀씩 O/X가 공개되고 누적 점수가 올라갑니다.
4. 하, 중, 상, 히든 1-4 순서로 진행합니다.
5. **시상식 시작**을 누르면 메달 단상이 나옵니다.
6. **최종 리더보드 공개**를 누르면 단상 옆에 전체 순위가 표시됩니다.

동점은 공동 순위입니다. 라온이 1위, 숀과 오합지졸이 공동 2위, 해밀과 치킨이 공동 6위입니다.

| 조작 | 기능 |
|---|---|
| 클릭 / Space | 다음 결과 공개 |
| Backspace | 이전 단계 |
| F / 전체 화면 | 전체 화면 전환 |
| 문제 선택 | 선택한 문제의 공개 전 화면으로 이동 |
| 효과음 | 합성 효과음 켜기 또는 끄기 |
| 다시 시작 | 확인 후 첫 화면으로 이동 |

진행 상태는 현재 브라우저에 저장됩니다. 처음부터 발표하려면 다시 시작을 누릅니다.

## 수정과 재생성

내용과 결과는 `show.js`, 디자인은 `style.css`, 문서 틀은 `template.html`에서 수정합니다. 점수는 `../leaderboard/results.json`, `../leaderboard/results.csv`와 일치시킵니다.

```bash
python presentation/build.py
python presentation/package.py
python scripts/check_competition_tools.py
```

Python 표준 라이브러리와 포함된 글꼴로 빌드합니다. 대회 포스터는 `../assets/poster.jpg`를 사용하고, 원본 이미지를 SVG 영역과 CSS 마스크로 표시합니다. 생성된 HTML과 ZIP은 독립 실행 형식을 유지합니다. 글꼴 이용 허락은 [FONT-LICENSE.txt](assets/FONT-LICENSE.txt)와 HTML 소스에 포함되어 있습니다.
