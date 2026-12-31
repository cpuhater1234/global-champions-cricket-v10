"""Build 10.52 from 10.51: stats/leaders Bolt pass + toast tap-through."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.51.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.52.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


css = (ROOT / 'src/styles/shell1052.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>', f'<style>{css}</style></head>', 'inject shell1052.css')
rep('Unified 10.51 / Finals context isolation',
    'Unified 10.52 / Stats and leaders', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
