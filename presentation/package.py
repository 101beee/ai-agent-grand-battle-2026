"""Create a portable archive from the self-contained presentation."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
with ZipFile(root / 'AI_AGENT_results_portable.zip', 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
    archive.write(root / 'index.html', 'AI_AGENT_results.html')
    archive.writestr('START_HERE.txt',
        'AI AGENT GRAND BATTLE 2026\n\n'
        'Open AI_AGENT_results.html in a modern web browser.\n'
        'No installation, internet connection, account or server is needed.\n'
        'Click or press SPACE to reveal the next result.\n'
        'BACKSPACE: previous step. F: full screen.\n\n'
        '압축을 푼 뒤 AI_AGENT_results.html을 브라우저에서 여세요.\n'
        '설치, 인터넷, 로그인, 별도 서버가 필요하지 않습니다.\n'
        '클릭 또는 SPACE: 다음 공개 / BACKSPACE: 이전 / F: 전체 화면\n')
print('Portable archive created')
