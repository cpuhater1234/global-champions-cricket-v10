from pathlib import Path
s=next(Path('releases').glob('*/*(14).html')).read_text(encoding='utf-8')
m=Path('src/engine/build8.js').read_text(encoding='utf-8')
def edit(a,x,y):
 assert a.count(x)==1,(x,a.count(x))
 return a.replace(x,y)
m=edit(m,'j=Number(B)',r'j=typeof B==="number"?B:typeof B==="string"&&/^\d+(?:\.\d+\.\d+)?$/.test(B.trim())?Number(B.trim().split(".")[0]):NaN')
m=edit(m,'C.weatherSeed=f(C),w(_,"MIGRATED_V9"','C.weatherSeed=C.weatherSeed??f(C),w(_,"MIGRATED_V9"')
m=edit(m,'N.legal&&(U.balls+=1)','N.extra!=="wides"&&(U.balls+=1)')
m=edit(m,'N.wicket&&($.wickets+=1)','N.wicket&&!["runOut","retiredHurt","obstructingTheField"].includes(N.wicket.type)&&($.wickets+=1)')
m=edit(m,'N.totalRuns%2===1&&m(g)','((N.batRuns+(["byes","legByes"].includes(N.extra)?N.extraRuns:N.extra==="wides"?Math.max(0,N.extraRuns-1):0))%2===1&&m(g),N.legal&&g.legalBalls%6===0&&g.wickets<g.maxWickets&&m(g))')
s=edit(s,'<meta charset="UTF-8" />','<meta charset="UTF-8" />\n<meta name="gcc-build" content="Unified 10.3 / 14+8">\n<script>(()=>{'+m+'})();</script>')
s=edit(s,"SAVE_VERSION='7.2.0'","SAVE_VERSION=10")
s=edit(s,'  function resumeSave(imported=null)', '''  function decodeCareer(raw){
    const original=window.GCC8_SAVE_CODEC.parse(raw);
    const migrations=window.GCC_SAVE_MIGRATIONS_V10;
    if(original?.version===10){migrations.validateVersion10(original);return original;}
    const {save}=migrations.migrateSaveObject(original);
    return save;
  }
  function resumeSave(imported=null)''')
for raw in ['stored.raw','checkpointValidRaw']:
 s=edit(s,'const parsed=window.GCC8_SAVE_CODEC.parse('+raw+')','const parsed=decodeCareer('+raw+')')
s=edit(s,'  let startOver=1;if(context.resumeFrom)',"""  // Replay locked balls through the same ledger before a tactical resimulation.
  const canon=window.GCC_CANONICAL_LEDGER;
  const ledger=canon.createEmptyInnings({clubId:batClub.abbr,opponentId:bowlClub.abbr,allocatedOvers:allocation,openingStrikerId:order[0].id,openingNonStrikerId:order[1].id});
  const slots=new Map(order.map((p,i)=>[p.id,i]));
  function recordBall(e){
    ledger.allocatedOvers=allocation;
    const desc=e.dismissal||'';
    const type=desc.startsWith('run out')?'runOut':desc.startsWith('c & b')?'caughtAndBowled':desc.startsWith('c ')?'caught':desc.startsWith('lbw')?'lbw':desc.startsWith('st ')?'stumped':'bowled';
    canon.applyDelivery(ledger,{over:e.over-1,ball:e.ball-1,strikerId:e.batterId,nonStrikerId:e.nonStrikerId,bowlerId:e.bowlerId,legal:e.legal,batRuns:e.batRuns,extra:e.extra,extraRuns:e.extraRuns,
      wicket:e.wicket?{type,playerOutId:e.batterId,nextBatterId:order[ledger.wickets+2]?.id??null}:null});
    total=ledger.totalRuns; wickets=ledger.wickets; balls=ledger.legalBalls;
    if(target&&total>=target){ledger.complete=true;ledger.completionReason='targetReached';}
    const bat=ledger.batters[e.batterId],b=byBat.get(e.batterId),bo=ledger.bowlers[e.bowlerId];
    Object.assign(b,{dnb:false,runs:bat.runs,balls:bat.balls,fours:bat.fours,sixes:bat.sixes});
    if(e.wicket)b.dismissal=e.dismissal;
    Object.assign(bowling.get(e.bowlerId),{runs:bo.runsConceded,balls:bo.balls,wickets:bo.wickets});
    const x=ledger.extras;
    if(e.extra)Object.assign(extras,{[e.extra]:x[e.extra],total:x.wides+x.noBalls+x.byes+x.legByes,bowlerCharged:x.wides+x.noBalls});
    phases[e.phase]+=e.runs;
    if(e.legal){phaseBalls[e.phase]++;freeHit=false;}
    if(e.extra==='noBalls')freeHit=true;
    if(!ledger.complete){
      striker=slots.get(ledger.strikerId);nonStriker=slots.get(ledger.nonStrikerId);
      batting[striker].dnb=batting[nonStriker].dnb=false;
    }
  }
  let startOver=1;if(context.resumeFrom)""")
i=s.index('const b=byBat.get(d.batterId)',s.index('function recordBall'))
s=s[:i]+'recordBall(d);'+s[s.index('lastBowler=d.bowlerId',i):]
i=s.index('e.runs=e.batRuns+e.extraRuns;total+=',i)
s=s[:i]+'''e.runs=e.batRuns+e.extraRuns;
    recordBall(e);
    if(e.legal)legal++;
    '''+s[s.index('Object.assign(e,{total,wickets,balls',i):]
s=edit(s,"const keepFrom=Array.isArray(st.results)?Math.max(0,st.results.length-2):0;","const keepFrom=0;")
s=edit(s,"const save=window.GCC8_SAVE_CODEC.parse(raw);","const save=decodeCareer(raw);")
s=edit(s," if(!Array.isArray(s.results)||s.results.some(r=>r?.status==='noResult'", """ // Earlier releases pruned all but the last two league logs. Accept only
 // independently reconciled historical scorecards, never manufacture deliveries.
 const validSummary=(r,index)=>{
   if(!r?.displayOnly||r.authoritative!==false||index>=s.results.length-2||r.round!==index+1||
      !match(r)||!club(r.winner)||r.scorecard?.innings?.length!==2||
      !s.fullSchedule[index]?.some(f=>f.home.abbr===r.home.abbr&&f.away.abbr===r.away.abbr))return false;
   const a=r.homeInnings,b=r.awayInnings;
   if(!a||!b||![r.home.abbr,r.away.abbr].includes(r.winner.abbr))return false;
   if(a.total!==b.total&&r.winner.abbr!==(a.total>b.total?r.home:r.away).abbr)return false;
   if(a.total===b.total&&!r.tieBreak)return false;
   const nat=n=>Number.isInteger(n)&&n>=0;
   return [[a,r.home],[b,r.away]].every(([inn,t])=>{
     const c=r.scorecard.innings.find(o=>o.club?.abbr===t.abbr);
     return inn.deliveryVersion===1&&inn.deliveries===undefined&&inn.notices===undefined&&c&&
       nat(inn.total)&&nat(inn.balls)&&inn.balls<=120&&nat(inn.wickets)&&inn.wickets<=10&&
       c.total===inn.total&&c.wickets===inn.wickets&&c.balls===inn.balls&&nat(c.extras)&&
       c.batting.length===11&&c.batting.every(x=>ids.has(x.player.id)&&nat(x.runs))&&
       c.batting.reduce((n,x)=>n+x.runs,c.extras)===inn.total&&
       c.bowling.every(x=>ids.has(x.player.id)&&nat(x.balls))&&
       c.bowling.reduce((n,x)=>n+x.balls,0)===inn.balls;
   });
 };
 if(!Array.isArray(s.results)||s.results.some((r,index)=>r?.status==='noResult'""")
s=edit(s,'  ? !validSavedWashout(r)','  ? !validSavedWashout(r) : r?.displayOnly&&r?.homeInnings?.deliveryVersion===1 ? !validSummary(r,index)')
Path('releases/playable/GCC-Unified.html').write_text(s, encoding='utf-8', newline='\n')
