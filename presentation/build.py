from pathlib import Path
import base64
root=Path(__file__).resolve().parent
font=root/'assets/NanumSquareRoundR.ttf'
font_css="@font-face{font-family:'Battle KR';src:url(data:font/ttf;base64,"+base64.b64encode(font.read_bytes()).decode()+") format('truetype');font-style:normal;font-weight:100 900;font-display:swap;}"
out=(root/'template.html').read_text().replace('__FONT__',font_css).replace('__CSS__',(root/'style.css').read_text()).replace('__JS__',(root/'show.js').read_text()).replace('__POSTER__','data:image/jpeg;base64,'+base64.b64encode((root.parent/'assets/poster.jpg').read_bytes()).decode())
license_text=(root/'assets/FONT-LICENSE.txt').read_text()
out=out.replace('<html lang="ko">','<html lang="ko"><!-- Embedded font license\n'+license_text+'\n-->')
assert '\u00b7' not in out
(root/'index.html').write_text(out)
print('Built self-contained presentation:',len(out.encode()),'bytes')
