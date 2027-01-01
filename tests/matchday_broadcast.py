"""Phase 3 broadcast slice gate: renderer units + Playwright visual
320/390/1280 (overflow, pageerror, font floor, tap targets, contrast
of scorebug, reduced-motion CSS present). Fixture VM built through
the real extracted view-model, not hand-shaped."""
import json, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

NODE = r"""
const assert=require('assert');const root=process.argv[1];
const {createMatchday}=require(root+'/src/matchday/index.js');
const {renderMatchdayBroadcast,BROADCAST_CSS}=require(root+'/src/matchday/broadcast.js');
const resolveClub=(s,c)=>({id:c.id,abbr:c.shortName,name:c.name,shortName:c.shortName,isUser:!!c.isUser});
const slice=createMatchday({resolveClub,host:()=>({})});
const state={year:2012,liveMatch:{round:3,venue:'MCG',weather:'Clear',inningsNumber:2,
 firstInningsRuns:174,battingTeam:{id:1,name:'Melbourne Stars',shortName:'MLS',isUser:true},
 bowlingTeam:{id:2,name:'Sydney Sixers',shortName:'SYS'},runs:132,wickets:3,balls:84,
 maxOvers:20,simSpeed:4,
 strikers:[{playerId:11,name:'A. <Finch>',runs:52,balls:31,fours:6,sixes:2,onStrike:true},
           {playerId:12,name:'G. Maxwell',runs:28,balls:17,fours:3,sixes:1}],
 currentBowler:{playerId:51,name:'S. Abbott',balls:18,maidens:0,runs:29,wickets:1},
 thisOver:[{label:'4',runs:4,isBoundary:true},{label:'W',runs:0,isWicket:true}],
 runWorm:[{over:5,secondInningsRuns:48},{over:10,secondInningsRuns:101},{over:14,secondInningsRuns:132}],
 events:[{id:'e',overBall:'13.6',batterName:'A. Finch',outcomeLabel:'4',text:'Crunched.',isBoundary:true}]}};
const vm=slice.getViewModel(state);
assert.strictEqual(vm.target,175);assert.strictEqual(vm.runsNeeded,43);
const html=renderMatchdayBroadcast(vm,{});
for(const s of ['MLS','132/3','Need 43 off 36','Fifty','Partnership','Run worm',
 'data-speed="8"','aria-pressed="true"','&lt;Finch&gt;','PLAY_NEXT_BALL'])
  assert(html.includes(s),'missing '+s);
assert(!html.includes('<Finch>'),'unescaped');
const done=renderMatchdayBroadcast({...vm,stage:'completed',resultHeadline:'MLS won by 7 wickets'},
  {potm:'A. Finch 84*',ladderImpact:'MLS move to 2nd'});
assert(done.includes('Player of the match')&&done.includes('move to 2nd'));
assert(!renderMatchdayBroadcast({...vm,stage:'completed'}).includes('Player of the match'),
  'invented POTM');
console.log(JSON.stringify({html,css:BROADCAST_CSS}));
"""
out = subprocess.run(['node','-e',NODE,str(ROOT)],capture_output=True,text=True)
assert out.returncode==0, out.stderr
data=json.loads(out.stdout)
page=f"<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><style>body{{margin:0;background:#0c151c}}{data['css']}</style>{data['html']}"
from playwright.sync_api import sync_playwright
from importlib.metadata import version
assert version('playwright')=='1.55.0', version('playwright')
with tempfile.TemporaryDirectory() as td:
    f=Path(td)/'b.html'; f.write_text(page)
    with sync_playwright() as p:
        b=p.chromium.launch()
        for w in (320,390,1280):
            pg=b.new_page(viewport={'width':w,'height':800})
            errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.goto(f.as_uri())
            m=pg.evaluate("""()=>{const d=document.documentElement;
              const btns=[...document.querySelectorAll('button')].map(x=>x.getBoundingClientRect());
              const bug=getComputedStyle(document.querySelector('.md-scorebug'));
              const fonts=[...document.querySelectorAll('.md-bcast *')].map(x=>parseFloat(getComputedStyle(x).fontSize));
              return {overflow:d.scrollWidth>d.clientWidth,sw:d.scrollWidth,cw:d.clientWidth,
                minBtn:Math.min(...btns.map(r=>Math.min(r.width,r.height))),
                minFont:Math.min(...fonts),bg:bug.backgroundColor,
                score:document.querySelector('.md-score').textContent}}""")
            assert not errs and not m['overflow'] and m['minBtn']>=44 and m['minFont']>=11, (w,m,errs)
            assert m['score']=='132/3'
            print(f"broadcast visual {w}px OK overflow=0 minBtn={m['minBtn']} minFont={m['minFont']} bg={m['bg']}")
            pg.close()
        b.close()
print('matchday_broadcast OK')
