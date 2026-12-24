from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.30.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.31.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


rep(src('src/adapters/playingXiSheet1029.js'), src('src/adapters/playingXiSheet1031.js'), 'sheet source')
# The header already names the season and club.
rep('a.jsxs("div",{className:l.eyebrowRow,children:[a.jsx("span",{className:l.eyebrowDot}),a.jsx("span",{children:[p,g].filter(Boolean).join(" · ")})]}),a.jsx("h1",{children:h})',
    'a.jsx("h1",{children:h})', 'season eyebrow')
# Crest without a club colour: neutral, not green.
rep('colour:r="#1b6b45",size:', 'colour:r="#3a4f66",size:', 'crest default')
rep('Unified 10.30 / Review Fixes', 'Unified 10.31 / Shell & Club Identity', 'build label')
head, sep, tail = s.rpartition('</body>')
assert sep
s = head + '<style>' + src('src/styles/shell1031.css') + '</style>' + sep + tail

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
