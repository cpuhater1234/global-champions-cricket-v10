"""Build 10.53 from 10.52: restore phone table full-width fill."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.52.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.53.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


css = (ROOT / 'src/styles/shell1053.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>', f'<style>{css}</style></head>', 'inject shell1053.css')
rep('Unified 10.52 / Stats and leaders',
    'Unified 10.53 / Phone table fill', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
