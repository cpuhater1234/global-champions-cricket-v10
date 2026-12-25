"""Build GCC-Unified-10.34 from 10.33: Playing XI rating colours."""
from pathlib import Path
import hashlib, json, re
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.33.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.34.html'
s = BASE.read_text(encoding='utf-8')
def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)
def src(p): return (ROOT / p).read_text(encoding='utf-8')
rep(src('src/adapters/playingXiSheet1033.js'), src('src/adapters/playingXiSheet1034.js'), 'sheet1034')
m = re.search(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', s)
assert m, 'playingXiCSS anchor'
css = json.loads(m.group(1)) + '\n' + src('src/styles/playingXi1034.css')
s = s[:m.start(1)] + json.dumps(css) + s[m.end(1):]
rep('Unified 10.33 / Engine Ownership', 'Unified 10.34 / Playing XI Rating Colours', 'build label')
shell1033 = src('src/styles/shell1033.css')
marker = '<style>' + shell1033 + '</style></body>'
assert s.count(marker) == 1, 'shell1033 marker'
s = s.replace(marker, '<style>' + shell1033 + '</style><style>' + src('src/styles/shell1034.css') + '</style></body>', 1)
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
