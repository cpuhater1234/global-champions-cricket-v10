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
 events:[{id:'e',overBall:'13.6',batterName:'A. <Finch>',outcomeLabel:'4',text:'Crunched.',isBoundary:true}]}};
const vm=slice.getViewModel(state);
assert.strictEqual(vm.target,175);assert.strictEqual(vm.runsNeeded,43);
const html=renderMatchdayBroadcast(vm,{});
for(const s of ['MLS','132/3','Need 43 off 36','Fifty','Run worm',
 'data-speed="8"','aria-pressed="true"','&lt;Finch&gt;','PLAY_NEXT_BALL'])
  assert(html.includes(s),'missing '+s);
assert(!html.includes('<Finch>'),'unescaped');
assert(!html.includes('partnership'),'invented partnership from pair totals');
const stand=renderMatchdayBroadcast(vm,{partnership:{runs:41,balls:29}});
assert(stand.includes('Current partnership: 41 runs off 29 balls')&&!stand.includes('80 runs'),'current stand only');
const evilStand=renderMatchdayBroadcast(vm,
  {partnership:{runs:'<img src=x onerror=alert(1)>',balls:'29<script>alert(2)</script>'}});
assert(!evilStand.includes('<img')&&!evilStand.includes('<script>'),'partnership unescaped');
assert(evilStand.includes('&lt;img')&&evilStand.includes('&lt;script&gt;'),'partnership not escaped');
assert(html.includes('points="25,'),'worm over scale');
assert(html.includes(' 50,')&&html.includes(' 70,'),'worm over scale 10/14');
const {momentOf}=require(root+'/src/matchday/broadcast.js');
const wk={...vm,commentary:[...vm.commentary,{batterName:'G. Maxwell',outcomeLabel:'W',text:'Bowled.',isWicket:true}]};
assert.strictEqual(momentOf(wk,{}).kind,'wicket','wicket priority');
const jump=(runs)=>momentOf({...vm,strikers:[{name:'A. <Finch>',runs,balls:30}],
  commentary:[{batterName:'A. <Finch>',outcomeLabel:'6',text:'Launched.',isBoundary:true}]},{});
assert(jump(55).text.startsWith('Fifty'),'fifty jump');
assert(jump(105).text.startsWith('Hundred'),'hundred jump');
const stale=momentOf({...vm,commentary:[{batterName:'A. <Finch>',outcomeLabel:'0',text:'Dot.'}]},{});
assert(!stale||stale.kind!=='milestone','stale fifty');
assert(html.includes('ACTIVATE_POWER_SURGE'),'surge action present');
const noSurge=renderMatchdayBroadcast({...vm,actions:vm.actions.filter(a=>a.type!=='ACTIVATE_POWER_SURGE')},{});
assert(!noSurge.includes('ACTIVATE_POWER_SURGE'),'surge without action');
const bowlVm={...vm,pendingBowlerSelection:true,
  bowlerOptions:[{playerId:61,name:'B1',overs:'2.0',wickets:1,runs:10,eligibleNextOver:true},
                 {playerId:62,name:'B2',overs:'1.0',wickets:0,runs:5,eligibleNextOver:true}],
  actions:[{type:'SELECT_BOWLER',playerId:62}]};
const bowlHtml=renderMatchdayBroadcast(bowlVm,{});
assert(bowlHtml.includes('data-player-id="62"')&&!bowlHtml.includes('data-player-id="61"'),'bowler action gate');
const onlyBall=renderMatchdayBroadcast(
  {...vm,actions:vm.actions.filter(a=>a.type!=='SIM_OVER')},{});
assert(onlyBall.includes('data-action="PLAY_NEXT_BALL"')
  &&!onlyBall.includes('data-action="SIM_OVER"'),'SIM_OVER without action');
const onlyOver=renderMatchdayBroadcast(
  {...vm,actions:vm.actions.filter(a=>a.type!=='PLAY_NEXT_BALL')},{});
assert(onlyOver.includes('data-action="SIM_OVER"')
  &&!onlyOver.includes('data-action="PLAY_NEXT_BALL"'),'PLAY_NEXT_BALL without action');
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
                score:document.querySelector('.md-score').textContent,
                pairs:[['.md-team','.md-scorebug'],['.md-score','.md-scorebug'],
                  ['.md-meta','.md-scorebug'],
                  ['.md-need','.md-scorebug'],['.md-moment','.md-moment'],
                  ['.md-card h3','.md-card'],['.md-card th','.md-card th'],
                  ['.md-ball.w','.md-ball.w'],['.md-ball.b','.md-ball.b']]
                  .map(([f,b])=>[f,getComputedStyle(document.querySelector(f)).color,
                    getComputedStyle(document.querySelector(b)).backgroundColor])}}""")
            assert not errs and not m['overflow'] and m['minBtn']>=44 and m['minFont']>=11, (w,m,errs)
            assert m['score']=='132/3'
            def lum(rgb):
                c=[int(x)/255 for x in rgb[4:-1].split(',')[:3]]
                c=[x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
                return .2126*c[0]+.7152*c[1]+.0722*c[2]
            ratios=[]
            for sel,fg,bg in m['pairs']:
                ratio=(max(lum(fg),lum(bg))+.05)/(min(lum(fg),lum(bg))+.05)
                ratios.append(ratio)
                assert ratio>=(7 if sel.endswith('th') else 4.5),(w,sel,fg,bg,ratio)
            print(f"broadcast contrast {w}px OK min={min(ratios):.2f}")
            print(f"broadcast visual {w}px OK overflow=0 minBtn={m['minBtn']} minFont={m['minFont']} bg={m['bg']}")
            pg.close()
        pg=b.new_page(viewport={'width':390,'height':800},reduced_motion='reduce')
        pg.goto(f.as_uri())
        rm=pg.evaluate("""()=>{const cs=getComputedStyle(document.querySelector('.md-moment'));
          return {matches:matchMedia('(prefers-reduced-motion: reduce)').matches,
            anim:cs.animationName,trans:cs.transitionDuration}}""")
        assert rm['matches'] and rm['anim']=='none' and rm['trans']=='0s',rm
        assert '@media (prefers-reduced-motion:reduce)' in data['css']
        print(f"broadcast reduced-motion OK {rm}")
        pg.close(); b.close()
print('matchday_broadcast OK')
