(function(){
 const club=c=>({name:c.name,abbr:c.abbr});
 const rate=n=>Number.isFinite(n)?n.toFixed(2):null;
 function model(r,label){
  const X=window.GCC8,raw=X.matchScorecardData(r),logs=X.hasBallLog(r);
  const innings=raw.innings.map(i=>{
   const inn=i.club.abbr===r.home.abbr?r.homeInnings:r.awayInnings;
   const outs=inn?.deliveries?.filter(d=>d.wicket)||[];
   const x=i.extrasBreakdown;
   return {club:club(i.club),opposition:i.opposition,ink:i.ink,display:i.display,extras:i.extras,
    extrasBreakdown:x?{byes:x.byes,legByes:x.legByes,wides:x.wides,noBalls:x.noBalls,penalty:x.penalty??null}:null,
    batting:i.batting.map(b=>({name:b.player.name,captain:b.captain??null,keeper:b.keeper??null,dismissal:b.dismissal,runs:b.runs,balls:b.balls,fours:b.fours,sixes:b.sixes,sr:rate(b.sr)})),
    dnb:i.dnb,fall:i.fall?.map((w,k)=>({wicket:w.wicket,score:w.runs,batter:i.batting.find(b=>b.player.id===(outs[k]?.playerOutId??outs[k]?.batterId))?.player.name??null,over:w.overs}))??null,
    bowling:i.bowling.map(b=>({name:b.player.name,overs:b.overs,maidens:b.maidens??null,runs:b.runs,wickets:b.wickets,econ:rate(b.economy)}))};
  });
  const rounds=raw.tieBreak.rounds?.map(t=>({innings:t.innings.map(i=>({club:club(i.club),total:i.total,wickets:i.wickets,balls:i.balls,bowler:{name:i.bowler.name}}))}))||[];
  const award=r.displayOnly?null:X.matchAwardsData(r)?.awards?.[0];
  return {status:'ready',errorMessage:null,roundLabel:label,matchTitle:r.home.name+' vs '+r.away.name,
   resultHeadline:r.winner?.name&&r.marginText?r.winner.name+' · '+r.marginText:X.resultHeadline(r),potm:award?.name?{name:award.name,reason:award.figures.map(f=>f.value+' '+f.detail).join(' · ')||null}:null,
   authoritative:r.authoritative??null,displayOnly:r.displayOnly===true,historyMode:logs?'ballByBall':'summaryOnly',innings,
   tieBreak:rounds.length||raw.tieBreak.legacy?{rounds,legacy:raw.tieBreak.legacy}:null};
 }
 function entries(s){
  const list=[];
  function add(r,key,name){
   if(!r?.scorecard?.innings?.length)return;
   const matchId=[s.year,key,r.home.abbr,r.away.abbr].join('/');
   list.push({r,matchId,label:s.year+' · '+name});
  }
  s.results?.forEach(r=>add(r,'r'+r.round,'Round '+r.round));
  s.finals?.semis?.forEach((r,k)=>add(r,'sf'+(k+1),'Semi-final '+(k+1)));
  add(s.finals?.gf,'gf','Grand Final');
  return list;
 }
 function archive(s){
  return entries(s).map(({r,label,matchId})=>{
   const card=model(r,label);card.historyMode='summaryOnly';
   return {matchId:'archive/'+matchId,card};
  });
 }
 function resolve(id){
  const s=window.GCC.state;
  const current=entries(s).find(e=>e.matchId===id);
  if(current)return model(current.r,current.label);
  for(const h of s.dynasty?.history||[]){
   const old=h.scorecards?.find(e=>e.matchId===id);
   if(old)return old.card;
  }
  return null;
 }
 let active;
 function show(card){
  active?.();
  const opener=document.activeElement,host=document.createElement('dialog');
  host.setAttribute('aria-label','Full scorecard');
  host.id='gcc104score';
  const shell=document.createElement('div');shell.style.height='100%';host.append(shell);const shadow=shell.attachShadow({mode:'open'});
  shadow.innerHTML='<style>'+window.gccScoreCSS+'</style><div id="root"></div>';
  const root=shadow.getElementById('root');
  const before=document.documentElement.style.overflow;
  document.body.append(host);
  let instance;
  function close(){
   if(!host.isConnected)return;
   active=null;instance?.destroy();host.close();host.remove();
   document.documentElement.style.overflow=before;
   if(opener?.isConnected)opener.focus({preventScroll:true});
  }
  active=close;
  instance=GCCFullScorecard.mountFullScorecard(root,{model:card,onClose:close});
  host.oncancel=e=>{e.preventDefault();close()};
  host.showModal();document.documentElement.style.overflow='hidden';
  root.querySelector('button')?.focus({preventScroll:true});
 }
 function dispatch(action){
  if(action?.type!=='OPEN_SCORECARD'||typeof action.matchId!=='string')return {ok:false,error:'Invalid scorecard action.'};
  const card=resolve(action.matchId);
  if(!card)return {ok:false,error:'This scorecard is unavailable.'};
  show(card);return {ok:true};
 }
 function open(r){
  const all=entries(window.GCC.state);
  const found=all.find(e=>e.r===r)||all.find(e=>e.r.round===r?.round&&e.r.home.abbr===r?.home?.abbr&&e.r.away.abbr===r?.away?.abbr);
  return dispatch({type:'OPEN_SCORECARD',matchId:found?.matchId});
 }
 window.GCCScorecards={dispatch,open,archive,resolve,entries};
})();
