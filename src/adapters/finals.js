(()=>{
 const empty={status:'empty',errorMessage:null};
 function getViewModel(){
  const s=window.GCC?.state,f=s?.finals;
  if(!f)return empty;
  const {stage,top,semis,gfPair,gf}=f,own=s.userClub.abbr;
  const seed=id=>top.findIndex(c=>c.abbr===id)+1||null;
  const userSeed=seed(own),clubsMap=Object.fromEntries(top.map(c=>[c.abbr,{name:c.name,abbreviation:c.abbr}]));
  const finalist=semis.some(r=>r.winner.abbr===own);
  const canEditXI=!!userSeed&&(stage==='ready'||stage==='gf-ready'&&finalist);
  const xiProblem=canEditXI?GCC8.read.xiProblem()||null:null;
  const championClubId=gf?.winner.abbr??null;
  const userOutcome=!userSeed?'non_qualifier':stage==='ready'?'active':!finalist?'eliminated_sf':!gf?'active':championClubId===own?'champion':'runner_up';
  const entries=GCCScorecards.entries(s);
  function match(key,h,a,r){
   const id=entries.find(e=>e.r===r)?.matchId;
   const scores=r?GCC8.designResultCardData(r).sides:null;
   return {stage:key==='gf'?'final':'semiFinal',matchId:id||[s.year,key,h.abbr,a.abbr].join('/'),homeClubId:h.abbr,awayClubId:a.abbr,winnerClubId:r?.winner.abbr??null,homeSeed:seed(h.abbr),awaySeed:seed(a.abbr),venue:h.ground??null,homeScore:scores?.find(c=>c.abbr===h.abbr)?.score??null,awayScore:scores?.find(c=>c.abbr===a.abbr)?.score??null,marginText:r?.marginText??null,scorecardAvailable:!!id};
  }
  const bracket=[match('sf1',top[0],top[3],semis[0]),match('sf2',top[1],top[2],semis[1])];
  if(gfPair)bracket.push(match('gf',gfPair.home,gfPair.away,gf));
  const primaryAction=xiProblem?{label:'Edit Playing XI',action:{type:'EDIT_FINALS_XI'}}:stage==='semis'?{label:'Advance to Grand Final',action:{type:'ADVANCE_FINALS'}}:stage==='done'?{label:'Season Review',action:{type:'OPEN_SEASON_REVIEW'}}:{label:(canEditXI?'Play ':'Watch ')+(stage==='ready'?'Semi-Finals':'Grand Final'),action:{type:'PLAY_FINALS',stage}};
  return {status:'ready',errorMessage:null,year:s.year,stage,qualified:!!userSeed,userSeed,userOutcome,championClubId,xiProblem,canEditXI,primaryAction,clubsMap,bracket,roadToFinal:semis.map(r=>({clubId:r.winner.abbr,text:r.winner.name+' won their semi-final '+r.marginText}))};
 }
 function dispatch(a){
  const m=getViewModel(),bad={ok:false,error:'Action unavailable for this finals stage.'};
  if(m.status!=='ready'||GCC8.ui.view!=='finals'||GCC8.ui.modal||!a)return bad;
  if(a.type==='OPEN_SCORECARD')return m.bracket.some(r=>r.matchId===a.matchId&&r.scorecardAvailable)?GCCScorecards.dispatch(a):bad;
  if(a.type==='EDIT_FINALS_XI'?!m.canEditXI:a.type!==m.primaryAction.action.type)return bad;
  if(a.type==='PLAY_FINALS'&&a.stage!==m.stage)return bad;
  const command={PLAY_FINALS:'simulateFinals',ADVANCE_FINALS:'advanceFinals',EDIT_FINALS_XI:'editXI',OPEN_SEASON_REVIEW:'review'}[a.type];
  return GCC8.dispatch(command,command==='editXI'?['finals']:[])?{ok:true}:bad;
 }
 window.GCCFinals={getViewModel,dispatch};
})();
