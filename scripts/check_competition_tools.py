"""Check published scores, O/X results and the portable presentation."""
from pathlib import Path
import csv
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'leaderboard/results.json').read_text())
source = (ROOT / 'presentation/show.js').read_text()
embedded = json.loads(re.search(r'const SHOW_DATA = (.*?);\nconst LAST_STEP', source, re.S)[1])
assert data == embedded, 'Presentation results differ from results.json'
assert len(data['teams']) == len(data['questions']) == 7
rows = list(csv.DictReader((ROOT / 'leaderboard/results.csv').open(encoding='utf-8')))
by_team = {row['team']: row for row in rows}
for team in data['teams']:
    wrong = team['wrong']
    assert len(wrong) == len(set(wrong)) and all(1 <= n <= 7 for n in wrong)
    row = by_team[f"{team['number']}조 {team['name']}"]
    assert int(row['solved']) == 7 - len(wrong)
for name in ['README.md', 'README.KR.md']:
    text = (ROOT / 'leaderboard' / name).read_text()
    for n, question in enumerate(data['questions'], 1):
        matrix_row = '| ' + str(n) + '. ' + question['title'] + ' | ' + ' | '.join(
            'X' if n in team['wrong'] else 'O' for team in data['teams']) + ' |'
        assert matrix_row in text, 'Question matrix is stale: ' + name
html = (ROOT / 'presentation/index.html').read_text()
assert '7Teams 7Agents One Champion' in html
assert 'THE GRAND FINALE' not in html and '익숙한 좌표를 의심하라' not in html
assert 'data:image/jpeg;base64,' in html and 'data:font/ttf;base64,' in html
assert not any(value in html for value in ['<script src=', '<link rel="stylesheet"', 'fetch(', 'XMLHttpRequest'])
with zipfile.ZipFile(ROOT / 'presentation/AI_AGENT_results_portable.zip') as archive:
    assert archive.testzip() is None
    assert archive.read('AI_AGENT_results.html') == html.encode()
for path in ROOT.rglob('*'):
    if not path.is_file() or any(part in {'.git', '.venv', '__pycache__', 'private', 'runs'} for part in path.parts):
        continue
    if path.suffix in {'.py', '.md', '.json', '.js', '.css', '.html', '.txt', '.yml', '.csv'}:
        text = path.read_text(encoding='utf-8')
        assert ('/home/' + 'temp_id/') not in text, 'Machine-specific path in ' + str(path.relative_to(ROOT))
        assert '\u00b7' not in text, 'Unexpected separator in ' + str(path.relative_to(ROOT))
        assert not re.search(r'\bsk-[A-Za-z0-9_-]{20,}', text), 'Unexpected credential in ' + str(path.relative_to(ROOT))
print('Competition results, portable presentation and public source checks OK')
