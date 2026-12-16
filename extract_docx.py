from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

path = Path(r"c:\Users\viet\Desktop\rida 1-06-26\تم تحميلهم من الموقع مشاريع 2024final - Copie\Descriptif Filière_ Intelligence Artificielle pour l'Economie Numérique et la Gestion .docx")
out = Path(r"c:\Users\viet\Desktop\projet pedarogique\extracted_filiere_iaeng.txt")
print('exists=', path.exists())
print('size=', path.stat().st_size if path.exists() else 'missing')
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(path) as z:
    xml = z.read('word/document.xml')
root = ET.fromstring(xml)
lines = []
for p in root.findall('.//w:p', ns):
    texts = []
    for t in p.findall('.//w:t', ns):
        texts.append(t.text or '')
    line = ''.join(texts).strip()
    if line:
        lines.append(line)
content = '\n'.join(lines)
out.write_text(content, encoding='utf-8')
print('written=', out)
print('lines=', len(lines))
print(content[:4000])
