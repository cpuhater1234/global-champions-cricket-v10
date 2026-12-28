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
farewell=(ROOT/'src/adapters/retirementFarewell1042.js').read_text(encoding='utf-8').strip()
rep('function x0({props:e}){',farewell+'\nfunction x0({props:e}){','retirement farewell helper')
# Replace the buildRetirementFarewell call from {name,seasons,runs,wickets} to just u (the retiree object)
old_call = 'buildRetirementFarewell({name:u.name,seasons:u.seasons,runs:u.runs,wickets:u.wickets})'
new_call = 'buildRetirementFarewell(u)'
rep(old_call, new_call, 'retirement farewell call site')
assert s.count('retired:retired.map(p=>p.name),')==2
s=s.replace('retired:retired.map(p=>p.name),','retired,')
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,OUT.stat().st_size,hashlib.sha256(OUT.read_bytes()).hexdigest())
