"""Build 10.49 from 10.48 with phone fixture-label and toast placement fixes."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.48.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.49.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


css = (ROOT / 'src/styles/shell1049.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>', f'<style>{css}</style></head>', 'inject shell1049.css')
rep('Unified 10.48 / Bolt visual pass',
    'Unified 10.49 / Phone layout fixes', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
