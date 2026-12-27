"""Build 10.42 from 10.41: every-screen audit fixes (320/390/1280).

Amended for the retirement-farewell crash: the offseason screen called
buildRetirementFarewell({name, seasons, runs, wickets}), a name that
was never defined, and overview.retired carried plain name strings, so
Start Offseason crashed whenever the user's club had a retiree (also
present in released 10.34). The adapter defines the farewell from
recorded history only, and the overview now passes retiree objects.
"""
from pathlib import Path
import hashlib
ROOT=Path('.');BASE=ROOT/'releases/playable/GCC-Unified-10.41.html';OUT=ROOT/'releases/playable/GCC-Unified-10.42.html'
s=BASE.read_text(encoding='utf-8')
def rep(a,b,label):
    global s;assert s.count(a)==1,(label,s.count(a));s=s.replace(a,b,1)
css=(ROOT/'src/styles/shell1042.css').read_text(encoding='utf-8')
rep('</head>',f'<style>{css}</style></head>','shell1042')
rep('Unified 10.41 / Remainders','Unified 10.42 / Audit polish','build label')
adapter=(ROOT/'src/adapters/retirementFarewell1042.js').read_text(encoding='utf-8')
assert '</script' not in adapter
rep('</head>',f'<script>{adapter}</script></head>','retirementFarewell1042')
# Old: retired:retired.map(p=>p.name)  (two overview sites, both
# feeding the offseason screen; each must match, no silent partial fix)
# New: retiree objects with recorded career totals for the farewell.
_old='retired:retired.map(p=>p.name)'
assert s.count(_old)==2,('overview retired objects',s.count(_old))
s=s.replace(_old,'retired:retired.map(p=>window.GCCRetirementFarewell1042.forPlayer(s,p))')
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,OUT.stat().st_size,hashlib.sha256(OUT.read_bytes()).hexdigest())
