"""Build 10.42 from 10.41: every-screen audit fixes (320/390/1280)."""
from pathlib import Path
import hashlib
ROOT=Path('.');BASE=ROOT/'releases/playable/GCC-Unified-10.41.html';OUT=ROOT/'releases/playable/GCC-Unified-10.42.html'
s=BASE.read_text(encoding='utf-8')
def rep(a,b,label):
    global s;assert s.count(a)==1,(label,s.count(a));s=s.replace(a,b,1)
css=(ROOT/'src/styles/shell1042.css').read_text(encoding='utf-8')
rep('</head>',f'<style>{css}</style></head>','shell1042')
rep('Unified 10.41 / Remainders','Unified 10.42 / Audit polish','build label')
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,OUT.stat().st_size,hashlib.sha256(OUT.read_bytes()).hexdigest())
