"""Build 10.50 from 10.49: phone fit for ladder/stats tables and Draft Pool names."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.49.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.50.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


css = (ROOT / 'src/styles/shell1050.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>', f'<style>{css}</style></head>', 'inject shell1050.css')
rep('Unified 10.49 / Phone layout fixes',
    'Unified 10.50 / Ladder and Draft Pool fit', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
