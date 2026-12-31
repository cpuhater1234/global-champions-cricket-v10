"""Build 10.54 from 10.53: deterministic recommended XI ordering."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.53.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.54.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


old_comparator = (
    "    const pool=[...selectable].sort((a,b)=>((b.overall||70)"
    "+(Math.random()-0.5)*14)-((a.overall||70)+(Math.random()-0.5)*14));"
)
new_comparator = """    const xiCareerSeed=state.dynasty?.careerModel?.seed??state.weatherSeed??state.seed;
    const xiWeatherSeed=state.weatherSeed??state.seed;
    const xiSeason=state.year||2008;
    const xiClub=state.userClub?.abbr||'';
    const xiJitter=id=>{
      const key=xiCareerSeed+'|'+xiWeatherSeed+'|'+xiSeason+'|'+xiClub+'|'+id;
      let h=2166136261;
      for(let i=0;i<key.length;i++){h^=key.charCodeAt(i);h=Math.imul(h,16777619);}
      return ((h>>>0)/4294967296)*14-7;
    };
    const xiScore=p=>(p.overall||70)+xiJitter(p.id);
    const pool=[...selectable].sort((a,b)=>xiScore(b)-xiScore(a)||(Number(a.id)-Number(b.id)));"""
rep(old_comparator, new_comparator, 'selectRecommendedXI comparator')
rep('Unified 10.53 / Phone table fill',
    'Unified 10.54 / Deterministic recommended XI', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
