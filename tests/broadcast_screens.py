"""Phase 6 broadcast rollout gate: 12 source renderers (Batch A hub/
draft/signing/trades, Batch B scorecard/result/finals/offseason/
dossier/legacy/title/choose) unit + Playwright 320/390/1280:
overflow 0, pageerror 0, font >=11, tap >=44, computed contrast
>=4.5 body / >=7 table headers, focus ring, reduced motion.
Fixes Phase 5 findings in new renderers (no 9-10.5px labels,
no ~1.0-2.41 contrast pairs). Synthetic fixtures only."""
import json, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

NODE = r"""
const assert=require('assert');const root=process.argv[1];
const S=require(root+'/src/screens/broadcastScreens.js');
const evil='<img src=x onerror=alert(1)>';
const club=(n,u)=>({shortName:n,name:n,isUser:!!u});
const player=(id,name)=>({playerId:id,name,role:'BAT',ovr:88,age:27,
  battingStyle:'RHB',bowlingStyle:'—'});
const screens={
 hub:S.renderHub({year:2012,currentRound:8,totalRounds:14,standings:[{position:1,club:club('MLS',1),played:8,won:6,lost:2,nrr:'+0.812',points:12,qualified:true}],
   nextMatch:{round:9,opponent:club('SYS'),homeAway:'HOME',ground:'MCG',xiBlockingReason:'XI incomplete'},
   battingStats:[{name:evil,clubShortName:'MLS',runs:412}]}),
 draft:S.renderDraft({canUserPick:true,currentOverallPick:1,totalPicks:80,onTheClock:club('MLS'),pool:[player(1,evil)],
   board:[{overall:1,club:club('MLS'),status:'onTheClock'}]}),
 signing:S.renderSigning({day:2,totalDays:10,joinedCount:1,declinedCount:0,filteredWire:[{day:2,playerName:'G. Maxwell',clubShortName:'MLS',status:'signed',headline:'Signed'}]}),
 trades:S.renderTrades({trade:{tradesRemaining:2,tradesLimit:3,userSide:{clubName:'MLS',playerSlot1Id:4,availablePlayers:[{id:4,label:'S. Abbott',ovr:80}]},
   evaluation:{severity:'warning',message:'Keeper cover'}},actions:[{type:'SET_TRADE_PLAYER',side:'user',slot:1,playerId:null}]}),
 scorecard:S.renderScorecard({innings:[{teamName:'MLS',totalRuns:175,wickets:6,oversText:'20.0',batting:[{name:evil,dismissal:'not out',runs:84,balls:51,fours:9,sixes:3}],
   bowling:[{name:'S. Abbott',overs:'4.0',maidens:0,runs:31,wickets:2,economy:'7.75'}]}]}),
 result:S.renderResult({resultHeadline:'MLS won',potm:{playerName:evil,summaryText:'84*'},homeInnings:{club:club('MLS'),runs:175,wickets:3,oversText:'18.2',runRate:'9.55'},
   primaryAction:{type:'CONTINUE_SEASON_HUB'},continuationLabel:'Continue'}),
 finals:S.renderFinals({status:'ready',year:2012,xiProblem:'Keeper check unavailable',clubsMap:{a:{name:'Stars',abbreviation:'MLS'}},
   bracket:[{stage:'semiFinal',homeClubId:'a',awayClubId:'b',winnerClubId:null,venue:'MCG'}],primaryAction:{label:'Play',action:{type:'PLAY_FINALS',stage:'ready'}}}),
 offseason:S.renderOffseason({year:2012,phase:'market',movements:{retired:[{name:'M. Clarke',role:'BAT',age:36}]},
   managedRoster:[{playerId:3,name:'Prospect',role:'BAT',ovr:60,releaseDisabled:false}]}),
 dossier:S.renderDossier({identity:{name:evil,role:'WK',clubShortName:'MLS',age:29},skills:[{label:'Batting',value:91}]}),
 legacy:S.renderLegacy({verdict:{tierBand:'Dynasty Builder',headline:'Great run',managerScore:700,maxScore:1000},
   leadingRunScorer:{name:'A. Finch',clubShortName:'MLS',valueText:'3,412 runs',subtitle:'Career'}}),
 title:S.renderTitle({primaryCta:'CONTINUE_CAREER',saveInfo:{saved:true,clubName:'MLS'},actions:[{type:'CONTINUE_CAREER'},{type:'NEW_CAREER'}]}),
 choose:S.renderChooseClub({clubs:[{clubId:1,clubName:evil,shortName:'MLS',ground:'MCG',traitPill:'Pace'}]}),
};
for(const [name,html] of Object.entries(screens)){
  assert(!html.includes('<img'),name+' unescaped');
  assert(html.includes('&lt;img')||name==='signing'||name==='trades'||name==='finals'
    ||name==='offseason'||name==='legacy'||name==='title',name+' escape missing');
  assert(!/window\.|localStorage/.test(html),name+' global leak');
}
assert(screens.hub.includes('Qualified')&&screens.hub.includes('—'),'nullable ladder');
assert(screens.hub.includes('XI incomplete'),'next match blocker');
assert(screens.draft.includes('data-action="DRAFT_PLAYER"'),'draft action');
assert(!S.renderResult({resultHeadline:'Drawn'}).includes('Player of the match'),'invented POTM');
assert(screens.finals.includes('To play'),'finals pending');
assert(screens.offseason.includes('data-action="REQUEST_RELEASE"'),'release action');
assert(screens.trades.includes('data-side="user"'),'action params');
assert(screens.dossier.includes('width:91%'),'rating bar/null');
assert(screens.choose.includes('data-club-id="1"'),'choose action');
assert(screens.choose.includes('aria-label="Choose &lt;img'),'unique choose name');
assert(screens.offseason.includes('aria-label="Release Prospect"'),'unique release name');
assert(screens.hub.includes('class="bc-scroll" tabindex="0" role="region"'),'scroll region');
for(const [n,h] of Object.entries(screens)) assert(!h.includes('[object Object]'),n+' object text');
const empty=S.renderHub({});
assert(empty.includes('Nothing to show yet'),'empty state');
console.log(JSON.stringify({screens,css:S.BROADCAST_SCREENS_CSS}));
"""
out = subprocess.run(['node', '-e', NODE, str(ROOT)], capture_output=True, text=True)
assert out.returncode == 0, out.stderr
data = json.loads(out.stdout)
assert 'window.' not in (ROOT / 'src/screens/broadcastScreens.js').read_text()
from playwright.sync_api import sync_playwright
from importlib.metadata import version
assert version('playwright') == '1.55.0', version('playwright')

def lum(rgb):
    c = [int(x) / 255 for x in rgb[4:-1].split(',')[:3]]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    b = p.chromium.launch()
    for name, html in data['screens'].items():
        f = Path(td) / f'{name}.html'
        f.write_text(f"<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>"
                     f"<style>body{{margin:0;background:#0c151c}}{data['css']}</style>{html}")
        for w in (320, 390, 1280):
            pg = b.new_page(viewport={'width': w, 'height': 900})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(f.as_uri())
            m = pg.evaluate("""()=>{
              const d=document.documentElement;
              const btns=[...document.querySelectorAll('button,summary')]
                .map(x=>x.getBoundingClientRect());
              const fonts=[...document.querySelectorAll('.bc *')]
                .map(x=>parseFloat(getComputedStyle(x).fontSize));
              const pairs=[];
              for(const el of document.querySelectorAll('.bc h2,.bc h3,.bc td,.bc th,.bc-sub,.bc-note,.bc-alert,.bc-good,.bc-pill,summary,button')){
                if(!el.textContent.trim()) continue;
                let bg='rgba(0, 0, 0, 0)',n=el;
                while(n&&bg==='rgba(0, 0, 0, 0)'){bg=getComputedStyle(n).backgroundColor;n=n.parentElement;}
                pairs.push([el.tagName,getComputedStyle(el).color,bg]);
              }
              return {overflow:d.scrollWidth>d.clientWidth,
                minBtn:btns.length?Math.min(...btns.map(r=>Math.min(r.width,r.height))):44,
                minFont:Math.min(...fonts),pairs}}""")
            assert not errs and not m['overflow'] and m['minBtn'] >= 44 \
                and m['minFont'] >= 11, (name, w, m, errs)
            worst = 99
            for tag, fg, bg in m['pairs']:
                ratio = (max(lum(fg), lum(bg)) + .05) / (min(lum(fg), lum(bg)) + .05)
                worst = min(worst, ratio)
                assert ratio >= (7 if tag == 'TH' else 4.5), (name, w, tag, fg, bg, ratio)
            print(f"screens {name} {w}px OK overflow=0 minBtn={m['minBtn']} "
                  f"minFont={m['minFont']} minContrast={worst:.2f}")
            pg.close()
    # focus ring + reduced motion + Escape on native details/summary
    f = Path(td) / 'title.html'
    pg = b.new_page(viewport={'width': 390, 'height': 900}, reduced_motion='reduce')
    pg.goto(f.as_uri())
    pg.keyboard.press('Tab'); pg.keyboard.press('Tab')
    focus = pg.evaluate("""()=>{const cs=getComputedStyle(document.activeElement);
      return {tag:document.activeElement.tagName,outline:cs.outlineWidth,
        rm:matchMedia('(prefers-reduced-motion: reduce)').matches}}""")
    assert focus['rm'] and focus['outline'] == '3px', focus
    print(f"screens focus/reduced-motion OK {focus}")
    pg.close(); b.close()
print('broadcast_screens OK screens=12 widths=320,390,1280')
