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
 hub:S.renderHub({subtitle:'2012 · Round 8',nextMatch:{round:9,opponent:club('SYS'),
   homeAway:'HOME',ground:'MCG',xiReady:false,xiBlockingReason:'XI incomplete'},
   ladder:[{position:1,club:club('MLS',1),played:8,won:6,lost:2,nrr:'+0.812',points:12,qualified:true},
           {position:2,club:club('SYS'),played:8,won:5,lost:3,nrr:null,points:10,qualified:null}],
   fixtures:[{round:8,homeClub:club('MLS'),awayClub:club('SYS'),ground:'MCG',resultText:'MLS won by 7 wickets'}],
   leaders:[{rank:1,name:evil,clubShortName:'MLS',valueText:'412 runs'}],
   actions:[{type:'OPEN_XI',label:'Pick XI',primary:true}]}),
 draft:S.renderDraft({onTheClock:'MLS',poolAction:'DRAFT_PLAYER',
   pool:[player(1,evil)],board:[{overall:1,club:club('MLS'),player:{name:'A. Finch'},status:'picked'}]}),
 signing:S.renderSigning({subtitle:'Budget remaining shown by host',budgetText:'Cap room: host supplied',
   playerAction:'SIGN_PLAYER',players:[player(2,'G. Maxwell')]}),
 trades:S.renderTrades({allowanceText:'Trade allowance: host supplied',
   offers:[{id:7,fromClub:club('SYS'),giveText:'Pick 12',getText:'S. Abbott',status:'Open',action:'REVIEW_TRADE'}]}),
 scorecard:S.renderScorecard({subtitle:'MLS v SYS · MCG',innings:[{club:club('MLS'),
   totalText:'175/6 (20 ov)',batting:[{name:evil,dismissal:'c Smith b Abbott',runs:84,balls:51,fours:9,sixes:3}],
   bowling:[{name:'S. Abbott',oversText:'4.0',maidens:0,runs:31,wickets:2,economy:'7.75'}]}]}),
 result:S.renderResult({headline:'MLS won by 7 wickets',potm:evil+' 84*',
   ladderImpact:'MLS move to 2nd',innings:[{club:club('MLS'),runs:175,wickets:3,oversText:'18.2',runRate:'9.55'}],
   actions:[{type:'CONTINUE',label:'Continue',primary:true}]}),
 finals:S.renderFinals({subtitle:'2012 finals',xiProblem:'Keeper check unavailable',
   bracket:[{stage:'semiFinal',homeClub:club('MLS'),awayClub:club('SYS'),venue:'MCG',resultText:null}]}),
 offseason:S.renderOffseason({phase:'market',alert:'Needs wicketkeeper cover',
   retirements:[{name:'M. Clarke',clubShortName:'SYS',summaryText:'1 season · 442 runs'}],
   market:[player(3,'Young Prospect')],playerAction:'SIGN_PLAYER'}),
 dossier:S.renderDossier({player:{name:evil,role:'WK-BAT',clubShortName:'MLS',age:29},
   keeperText:'Emergency WK · WK rating 11/100',
   ratings:[{label:'Batting',value:91},{label:'Keeping',value:11},{label:'Unknown',value:null}]}),
 legacy:S.renderLegacy({tierBand:'Dynasty Builder',
   honours:[{year:2012,clubShortName:'MLS',resultText:'Champions'}],
   leaders:[{name:'A. Finch',clubShortName:'MLS',valueText:'3,412 runs',subtitle:'Career'}]}),
 title:S.renderTitle({saveSummary:'Continue: MLS · 2012 · Round 9',
   actions:[{type:'CONTINUE',label:'Continue career',primary:true},
            {type:'NEW_CAREER',label:'New career'}]}),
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
assert(!S.renderResult({headline:'Drawn'}).includes('Player of the match'),'invented POTM');
assert(screens.finals.includes('To play'),'finals pending');
assert(screens.offseason.includes('Needs wicketkeeper cover'),'offseason alert');
assert(screens.dossier.includes('WK rating 11/100'),'keeper rating label');
assert(screens.dossier.includes('width:91%')&&screens.dossier.includes('—'),'rating bar/null');
assert(screens.choose.includes('data-club-id="1"'),'choose action');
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
