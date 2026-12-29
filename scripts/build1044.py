"""Build 10.44 from 10.42: Season Hub desktop density.

10.43 is parked (feat/v10.43-audit-remainders, PR #37) and reserved
for Phase 6, so hub density ships as 10.44 off the 10.42 playable.
Desktop hub: summary spans the width, aside panels flow in two
columns instead of stacking beside an empty main column
(shell1044.css). No engine or save changes.
"""
from pathlib import Path
import hashlib
ROOT=Path('.');BASE=ROOT/'releases/playable/GCC-Unified-10.42.html';OUT=ROOT/'releases/playable/GCC-Unified-10.44.html'
s=BASE.read_text(encoding='utf-8')
def rep(a,b,label):
    global s;assert s.count(a)==1,(label,s.count(a));s=s.replace(a,b,1)
css=(ROOT/'src/styles/shell1044.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>',f'<style>{css}</style></head>','shell1044')
rep('Unified 10.42 / Audit polish','Unified 10.44 / Hub density','build label')
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,OUT.stat().st_size,hashlib.sha256(OUT.read_bytes()).hexdigest())
