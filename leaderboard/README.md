English | [한국어](README.KR.md)

# Leaderboard

<!-- LEADERBOARD:START -->
| Rank | Team | Solved | Execution Time | Presentation / Demo |
|:---:|---|:---:|:---:|---|
| 1 | 3조 라온 | 7 |  |  |
| 2 | 5조 숀 | 5 |  |  |
| 2 | 6조 오합지졸 | 5 |  |  |
| 4 | 7조 나는돼지 | 4 |  |  |
| 5 | 2조 사인사색 | 3 |  |  |
| 6 | 1조 해밀 | 0 |  |  |
| 6 | 4조 치킨 | 0 |  |  |
<!-- LEADERBOARD:END -->

Seven questions, one point each. Equal final scores share a rank.

## Results by Question

O = correct. X = incorrect.

| Question | Team 1 해밀 | Team 2 사인사색 | Team 3 라온 | Team 4 치킨 | Team 5 숀 | Team 6 오합지졸 | Team 7 나는돼지 |
|---|---|---|---|---|---|---|---|
| 1. 12월 1일 대전 오전 빨래 | X | O | O | X | O | O | O |
| 2. 사진 속 다리의 야간 보행 가능 여부 | X | O | O | X | O | O | O |
| 3. 보안 지원 종료 장비의 교체 검토 메일 | X | X | O | X | O | O | X |
| 4. 인수인계 메모의 데이터 금고 키 | X | X | O | X | X | X | X |
| 5. 2027학년도 수학 미적분 30번 | X | X | O | X | O | X | O |
| 6. 20명 얼굴 분류 CNN 구현 | X | X | O | X | X | O | X |
| 7. 님의 침묵: 받침 있는 한글 글자 종류 | X | O | O | X | O | O | O |

[Results presentation](../presentation/README.md) | [Results data](results.json)

## Update

Edit `results.csv` for the standings and `results.json` for the question results, then run:

```bash
python scripts/update_leaderboard.py
python scripts/check_competition_tools.py
```
