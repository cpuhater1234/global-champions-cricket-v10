from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.29.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.30.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    return s.replace(a, b)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


s = rep(src('src/adapters/seasonHub1029.js'), src('src/adapters/seasonHub1030.js'), 'seasonHub 1029 source')
s = rep(src('src/adapters/playingXiMount1029.js'), src('src/adapters/playingXiMount1030.js'), 'playingXiMount 1029 source')
s = rep('Unified 10.29 / Stabilisation', 'Unified 10.30 / Review Fixes', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
