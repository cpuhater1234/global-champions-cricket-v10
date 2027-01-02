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
const controlsOf=(html)=>{const m=html.match(/<div class="bc-controls"[\s\S]*?<\/div>/);return m?m[0]:'';};
const hubData={
  year:2012,currentRound:8,totalRounds:14,activeTab:'statistics',
  standings:[{position:1,club:club('MLS',1),played:8,won:6,lost:2,nrr:'+0.812',points:12,qualified:true}],
  nextMatch:{round:9,opponent:club('SYS'),homeAway:'HOME',ground:'MCG',xiBlockingReason:'XI incomplete'},
  fixtures:[{round:8,homeClub:club('MLS',1),awayClub:club('SYS'),ground:'MCG',status:'completed',
    resultText:'MLS won',scoreAvailable:true,matchId:'m1'}],
  lastResult:{round:8,matchTitle:'MLS v SYS',headline:'MLS won',scoreAvailable:true,matchId:'m1'},
  hubBrief:{managerBrief:[{label:'Selection',text:'XI unchanged'}]},
  postSeason:{isSeasonComplete:false,qualifiedTopFour:null,xiIssueBlocking:false,
    xiBlockingReason:null,primaryRoute:null,primaryLabel:null},
  battingStats:[{playerId:10,name:evil,clubShortName:'MLS',runs:412,average:'41.20',strikeRate:'132.90',
    fifties:null,hundreds:null}],
  bowlingStats:[{playerId:10,name:evil,clubShortName:'MLS',wickets:4},
    {playerId:11,name:'S. Abbott',clubShortName:'MLS',wickets:22,average:null,economy:'7.45'}],
  squadInfo:{roster:[{playerId:12,name:'K. Keeper',role:'WK',ovr:82,inXI:true,injured:false,form:'Good'},
      {playerId:13,name:'P. Pacer',role:'BOWL',ovr:79,inXI:false,injured:true,
        injuryLabel:'<img src=x onerror=alert(2)>Hamstring',form:null}],
    groundName:'MCG',pitchProfile:'Balanced T20 Surface',stories:['Derby week']},
  actions:[{type:'OPEN_SCORECARD',matchId:'m1'},
    {type:'OPEN_PLAYER_DOSSIER',playerId:10},{type:'OPEN_PLAYER_DOSSIER',playerId:11},
    {type:'OPEN_PLAYER_DOSSIER',playerId:12},{type:'SELECT_TAB',tab:'squad-info'},
    {type:'SET_STATS_SCOPE',scope:'league-leaders'}]
};
const dossierBase={
  activeTab:'skills',availableTabs:['skills','phases','career','management'],
  identity:{playerId:50,name:evil,role:'WK',clubShortName:'MLS',age:29,injuryLabel:null},
  skills:[{key:'bat',label:'Batting',value:91,group:'core'}],
  battingPhases:[{phase:'Powerplay',primaryValue:'120',secondaryValue:'150',rating:88}],
  bowlingPhases:[{phase:'Death',primaryValue:'7.5',secondaryValue:'2',rating:72}],
  latestSeason:{label:'Season 2012',matches:12,runs:430,battingAvg:'43.00',
    strikeRate:'140.2',wickets:0,economy:null,bowlingAvg:null},
  careerTotals:{label:'Career',matches:80,runs:2400,battingAvg:'32.00',
    strikeRate:'135.5',wickets:12,economy:'7.10',bowlingAvg:'28.00'},
  management:{contractYearsRemaining:2,salaryText:'$120k',morale:'High',fitnessPct:94,
    workloadStatus:'Fresh',tradeValueText:'High',notes:['Renew soon']},
  battingOrderStepper:{currentSlot:3,totalSlots:11,canMoveUp:true,canMoveDown:true},
  primaryFooterAction:{type:'CLOSE_DOSSIER'},primaryFooterLabel:'Close',
  actions:[{type:'SELECT_TAB',tab:'skills'},{type:'SELECT_TAB',tab:'phases'},
    {type:'SELECT_TAB',tab:'career'},{type:'SELECT_TAB',tab:'management'},
    {type:'CLOSE_DOSSIER'}]
};
const screens={
 hub:S.renderHub(hubData),
 draft:S.renderDraft({canUserPick:true,boardOpen:true,currentOverallPick:1,totalPicks:80,onTheClock:club('MLS'),
   pool:[player(1,evil)],board:[{overall:1,club:club('MLS'),status:'onTheClock'}],
   actions:[{type:'OPEN_PLAYER_DOSSIER',playerId:1},{type:'OPEN_PLAYER_DOSSIER',playerId:99},
     {type:'TOGGLE_DRAFT_BOARD'}]}),
 signing:S.renderSigning({day:2,totalDays:10,joinedCount:1,declinedCount:0,
   filteredWire:[{day:2,playerName:'G. Maxwell',clubShortName:'MLS',status:'signed',headline:'Signed'}],
   actions:[{type:'SET_SPEED',speed:1},{type:'SET_SPEED',speed:4},{type:'SET_WIRE_FILTER',filter:'all'}]}),
 trades:S.renderTrades({mode:'trade',trade:{tradesRemaining:2,tradesLimit:3,departuresRemaining:1,rulesNote:'Keep 11',draftLotteryActive:true,
   partnerOptions:[{clubId:2,clubName:'Stars',shortName:'SYS'},{clubId:3,clubName:'Royals',shortName:'ROY'}],
   userSide:{clubId:1,clubName:'MLS',shortName:'MLS',playerSlot1Id:4,playerSlot2Id:null,pickRound1Id:null,pickRound2Id:null,
     availablePlayers:[{id:4,label:'S. Abbott',ovr:80},{id:5,label:'A. Finch',ovr:84}],
     availablePicks:[{pickId:'u1',round:1,label:'MLS R1'},{pickId:'u2',round:2,label:'MLS R2'}]},
   partnerSide:{clubId:2,clubName:'Stars',shortName:'SYS',playerSlot1Id:null,playerSlot2Id:null,pickRound1Id:'p2',pickRound2Id:null,
     availablePlayers:[{id:9,label:'B. Stokes',ovr:82}],
     availablePicks:[{pickId:'p2',round:1,label:'SYS R1'},{pickId:'p3',round:2,label:'SYS R2'}]},
   evaluation:{severity:'warning',message:'Keeper cover',keeperWarning:true,canReviewOffer:true}},
   preview:null,toss:null,actions:[{type:'SELECT_TRADE_PARTNER',clubId:2},{type:'SELECT_TRADE_PARTNER',clubId:3},
     {type:'SET_TRADE_PLAYER',side:'user',slot:1,playerId:null},
     {type:'SET_TRADE_PLAYER',side:'user',slot:2,playerId:null},
     {type:'SET_TRADE_PLAYER',side:'partner',slot:1,playerId:null},
     {type:'SET_TRADE_PLAYER',side:'partner',slot:2,playerId:null},
     {type:'SET_TRADE_PICK',side:'user',round:1,pickId:null},
     {type:'SET_TRADE_PICK',side:'user',round:2,pickId:null},
     {type:'SET_TRADE_PICK',side:'partner',round:1,pickId:null},
     {type:'SET_TRADE_PICK',side:'partner',round:2,pickId:null},
     {type:'REVIEW_TRADE_OFFER'},{type:'CANCEL_TRADE'}]}),
 scorecard:S.renderScorecard({resultHeadline:'MLS won',legacyNotice:'Archive only',
   superOverRounds:[{roundNumber:1,firstInnings:{shortName:'MLS',totalText:'12/1',bowlerId:23,bowlerName:'S. Bowler'},
     secondInnings:{shortName:'SYS',totalText:'11/2',bowlerId:24,bowlerName:'S. Other'},
     outcomeText:'MLS won the super over'}],
   innings:[{teamName:'MLS',shortName:'MLS',totalRuns:175,wickets:6,oversText:'20.0',
     batting:[{playerId:20,name:evil,dismissal:'not out',runs:84,balls:51,fours:9,sixes:3}],
     bowling:[{playerId:21,name:'S. Abbott',overs:'4.0',maidens:0,runs:31,wickets:2,economy:'7.75'}],extrasText:'12'}],
   actions:[{type:'SELECT_INNINGS',inningsNumber:1},{type:'CLOSE_SCORECARD'},
     {type:'OPEN_PLAYER_DOSSIER',playerId:20},{type:'OPEN_PLAYER_DOSSIER',playerId:21},
     {type:'OPEN_PLAYER_DOSSIER',playerId:23},{type:'OPEN_PLAYER_DOSSIER',playerId:24},
     {type:'OPEN_PLAYER_DOSSIER',playerId:99}]}),
 result:S.renderResult({resultHeadline:'MLS won',potm:{playerId:30,playerName:evil,summaryText:'84*'},
   secondaryAwards:[{playerId:31,title:'Best Bowler',playerName:'S. Abbott',clubShortName:'MLS',summaryText:'3/20'}],
   homeInnings:{club:club('MLS'),runs:175,wickets:3,oversText:'18.2',runRate:'9.55'},awayInnings:null,
   primaryAction:{type:'CONTINUE_SEASON_HUB'},continuationLabel:'Continue',
   actions:[{type:'CONTINUE_SEASON_HUB'},{type:'OPEN_FULL_SCORECARD',matchId:'m9'},
     {type:'OPEN_PLAYER_DOSSIER',playerId:30},{type:'OPEN_PLAYER_DOSSIER',playerId:31},
     {type:'OPEN_PLAYER_DOSSIER',playerId:98}]}),
 finals:S.renderFinals({status:'ready',year:2012,canEditXI:true,xiProblem:null,
   clubsMap:{a:{name:'Stars',abbreviation:'MLS'},b:{name:'Sixers',abbreviation:'SYS'}},
   bracket:[{stage:'semiFinal',homeClubId:'a',awayClubId:'b',winnerClubId:null,venue:'MCG'},
     {stage:'final',homeClubId:'a',awayClubId:'b',winnerClubId:'a',venue:'MCG',
       homeScore:'175/3',awayScore:'170/8',scorecardAvailable:false}],
   primaryAction:{label:'Play',action:{type:'PLAY_FINALS',stage:'ready'}}}),
 offseason:S.renderOffseason({year:2012,phase:'market',
   movements:{retired:[{name:'M. Clarke',role:'BAT',age:36}],released:[{name:'R. Reed',role:'BOWL',ovr:70}],
     tradedOut:[{name:'T. Trade',role:'AR',ovr:72}],incoming:[{name:'I. In',role:'WK',ovr:73}]},
   arrivals:[{name:'R. New',role:'BOWL',ovr:68}],
   managedRoster:[{playerId:3,name:'Prospect',role:'BAT',ovr:60,releaseDisabled:false},
     {playerId:7,name:'Cover Keeper',role:'WK',ovr:64,releaseDisabled:true,
       releaseDisabledReason:'Injury-cover replacement cannot be released in market'}],
   finalRoster:{locked:false,players:[{name:'Prospect',role:'BAT',ovr:60}],overfullBy:0},
   actions:[{type:'OPEN_ARCHIVE'},{type:'OPEN_PLAYER_DOSSIER',playerId:3},
     {type:'REQUEST_RELEASE',playerId:3},{type:'OPEN_PLAYER_DOSSIER',playerId:7},
     {type:'OPEN_PLAYER_DOSSIER',playerId:96}]}),
 dossier:S.renderDossier(dossierBase),
 legacy:S.renderLegacy({verdict:{tierBand:'Dynasty Builder',headline:'Great run',managerScore:700,maxScore:1000},
   leadingRunScorer:{playerId:40,name:'A. Finch',clubShortName:'MLS',valueText:'3,412 runs',subtitle:'Career'},
   leadingWicketTaker:{playerId:41,name:'S. Abbott',clubShortName:'MLS',valueText:'88 wickets',subtitle:'Career'},
   clubHonours:[{rank:1,shortName:'MLS',titles:2,wins:30,isUser:true}],
   clubLegends:[{playerId:42,name:'A. Finch',role:'BAT',seasons:'2010-2012',matches:42,primaryStatText:'1,200 runs',secondaryStatText:'120 sixes'}],
   leagueRecords:[{playerId:43,label:'Most runs',holderName:'A. Finch',clubShortName:'MLS',valueText:'3,412',seasonText:'2012'}],
   actions:[{type:'RETURN_HOME'},{type:'OPEN_PLAYER_DOSSIER',playerId:40},
     {type:'OPEN_PLAYER_DOSSIER',playerId:41},{type:'OPEN_PLAYER_DOSSIER',playerId:42},
     {type:'OPEN_PLAYER_DOSSIER',playerId:43},{type:'OPEN_PLAYER_DOSSIER',playerId:97}]}),
 title:S.renderTitle({primaryCta:'CONTINUE_CAREER',
   saveInfo:{saved:true,clubName:'MLS',seasonLabel:'2012',resumeNote:'Resume T20'},
   storageWarning:'Storage full',actions:[{type:'CONTINUE_CAREER'},{type:'NEW_CAREER'}]}),
 choose:S.renderChooseClub({clubs:[{clubId:1,clubName:evil,shortName:'MLS',ground:'MCG',traitPill:'Pace'}],
   actions:[{type:'SELECT_CLUB',clubId:1},{type:'CONFIRM_CLUB',clubId:1}]}),
};
for(const [name,html] of Object.entries(screens)){
  assert(!html.includes('<img'),name+' unescaped');
  assert(html.includes('&lt;img')||name==='signing'||name==='trades'||name==='finals'
    ||name==='offseason'||name==='legacy'||name==='title',name+' escape missing');
  assert(!/window\.|localStorage/.test(html),name+' global leak');
}
const hubStandings=S.renderHub({...hubData,activeTab:'standings'});
assert(hubStandings.includes('Qualified')&&hubStandings.includes('—'),'nullable ladder');
assert(screens.hub.includes('XI incomplete'),'next match blocker');
assert(screens.hub.includes('<th scope="col">')&&screens.hub.includes('<table aria-label="'),
  'tables have scoped column headers and accessible names');
assert(screens.hub.includes('S. Abbott'),'hub bowling stats');
assert(screens.hub.includes('<td>412</td><td>41.20</td><td>132.90</td><td>—</td><td>—</td>')
  && screens.hub.includes('<td>22</td><td>—</td><td>7.45</td>'), 'hub nullable statistics');
assert(screens.hub.includes('aria-label="View dossier S. Abbott"'),'hub row dossier');
assert(screens.hub.includes('aria-label="View dossier &lt;img src=x onerror=alert(1)&gt;"'),'hub row dossier escaped');
assert((screens.hub.match(/data-action="OPEN_PLAYER_DOSSIER" data-player-id="10"/g)||[]).length===2,
  'hub reuses dossier action across matching player rows');
const hubControls=controlsOf(screens.hub);
assert(!hubControls.includes('data-player-id="10"')&&!hubControls.includes('data-player-id="11"'),'hub handled row dossiers excluded from footer');
assert(hubControls.includes('data-action="OPEN_SCORECARD" data-match-id="m1"'),'hub unmatched scorecard fallback');
assert(hubControls.includes('data-player-id="12"'),'hub unmatched dossier fallback');
const hubFixtures=S.renderHub({...hubData,activeTab:'fixtures'});
assert(hubFixtures.includes('aria-label="View MLS v SYS scorecard"'),'hub fixture row scorecard');
assert(!controlsOf(hubFixtures).includes('OPEN_SCORECARD'),'hub handled scorecard excluded from footer');
const hubOverview=S.renderHub({...hubData,activeTab:'overview'});
assert(hubOverview.includes('XI unchanged')&&hubOverview.includes('MLS won'),'hub overview content');
assert(hubOverview.includes('aria-label="View MLS v SYS scorecard"'),'hub last-result scorecard row');
assert(!controlsOf(hubOverview).includes('OPEN_SCORECARD'),'hub last-result scorecard excluded');
const hubSquad=S.renderHub({...hubData,activeTab:'squad-info'});
assert(hubSquad.includes('K. Keeper')&&hubSquad.includes('MCG')
  &&hubSquad.includes('Balanced T20 Surface')&&hubSquad.includes('Derby week'),'hub squad-info tab');
assert(hubSquad.includes('aria-label="View dossier K. Keeper"'),'hub squad row dossier');
assert(hubSquad.includes('&lt;img src=x onerror=alert(2)&gt;Hamstring')
  &&!hubSquad.includes('<img src=x onerror=alert(2)>'),'hub squad injury label escaped');
assert(!controlsOf(hubSquad).includes('data-player-id="12"'),'hub squad handled dossier excluded');
assert(hubSquad!==hubOverview,'hub activeTab changes content');
const hubPartialYear=S.renderHub({year:2012});
assert(!hubPartialYear.includes('undefined'),'hub year-only no undefined');
const hubPartialMatch=S.renderHub({nextMatch:{round:9}});
assert(!hubPartialMatch.includes('undefined')&&hubPartialMatch.includes('Next round 9'),'hub partial next match');
const hubPartialOpponent=S.renderHub({nextMatch:{opponent:club('SYS')}});
assert(!hubPartialOpponent.includes('undefined')&&hubPartialOpponent.includes('Next v SYS'),'hub partial opponent');
const hubEmptyNext=S.renderHub({nextMatch:{}});
assert(!hubEmptyNext.includes('Next'),'hub empty next match suppressed');
assert(screens.draft.includes('data-action="DRAFT_PLAYER"'),'draft action');
assert(screens.draft.includes('aria-label="Draft &lt;img'),'unique draft name');
assert(screens.draft.includes('aria-label="View dossier &lt;img src=x onerror=alert(1)&gt;"'),'draft row dossier');
assert(!controlsOf(screens.draft).includes('data-player-id="1"'),'draft handled dossier excluded');
assert(controlsOf(screens.draft).includes('data-player-id="99"'),'draft unmatched dossier fallback');
assert(screens.draft.includes('<h3>Board</h3>')&&screens.draft.includes('onTheClock'),'draft board open');
const boardHidden=S.renderDraft({boardOpen:false,pool:[player(1,'P')],
  board:[{overall:1,club:club('MLS'),status:'onTheClock'}],
  actions:[{type:'TOGGLE_DRAFT_BOARD'}]});
assert(boardHidden.includes('Draft board hidden.')&&!boardHidden.includes('<h3>Board</h3>')
  &&!boardHidden.includes('onTheClock'),'draft boardOpen false');
assert(screens.signing.includes('G. Maxwell')&&screens.signing.includes('Signed'),'signing wire');
assert(screens.signing.includes('data-speed="1"')&&screens.signing.includes('data-speed="4"'),'action payload');
assert(screens.signing.includes('Set speed: speed 1')&&screens.signing.includes('Set speed: speed 4'),'distinct action labels');
assert(screens.trades.includes('Stars')&&screens.trades.includes('S. Abbott'),'trade builder');
assert(screens.trades.includes('data-side="user"'),'action params');
assert(screens.trades.includes('data-action="SET_TRADE_PLAYER" data-side="user" data-slot="1" data-player-id="4"'),'trade selector payload');
assert(screens.trades.includes('aria-label="Slot 1 S. Abbott"'),'unique trade names');
assert(screens.trades.includes('data-action="SELECT_TRADE_PARTNER" data-club-id="3"'),'partner selector');
assert(screens.trades.includes('data-action="REVIEW_TRADE_OFFER"'),'trade review');
assert(screens.trades.includes('data-action="SET_TRADE_PLAYER" data-side="user" data-slot="1" data-player-id="null"'),'null player sentinel');
assert(screens.trades.includes('data-action="SET_TRADE_PICK" data-side="partner" data-round="1" data-pick-id="null"'),'null pick sentinel');
assert(!screens.trades.includes('data-player-id=""')&&!screens.trades.includes('data-pick-id=""'),'null not empty attr');
assert(screens.trades.includes('data-action="SET_TRADE_PICK" data-side="user" data-round="1" data-pick-id="u1" aria-label="Round 1 MLS R1"'),'round1 pick action');
assert(screens.trades.includes('data-action="SET_TRADE_PICK" data-side="user" data-round="2" data-pick-id="u2" aria-label="Round 2 MLS R2"'),'round2 pick action');
assert(screens.trades.includes('data-action="SET_TRADE_PICK" data-side="partner" data-round="2" data-pick-id="p3"'),'partner round2 pick action');
assert(!screens.trades.includes('data-round="2" data-pick-id="u1"'),'no wrong-round action for u1');
assert(!screens.trades.includes('data-round="1" data-pick-id="u2"'),'no wrong-round action for u2');
assert(!screens.trades.includes('data-round="2" data-pick-id="p2"'),'no wrong-round action for p2');
const tradeNoClear=S.renderTrades({mode:'trade',trade:{partnerOptions:[],
  userSide:{availablePicks:[{pickId:'x1',round:1,label:'R1'}]},
  partnerSide:{availablePicks:[]},evaluation:null},actions:[]});
assert(!tradeNoClear.includes('data-action="SET_TRADE_PICK"'),'pick action requires pickAllowed');
assert(screens.scorecard.includes('MLS won')&&screens.scorecard.includes('Archive only')
  &&screens.scorecard.includes('MLS won the super over'),'scorecard extras');
assert(screens.scorecard.includes('data-innings-number="1"'),'scorecard action params');
assert(screens.scorecard.includes('aria-label="View dossier S. Abbott"'),'scorecard row dossier');
assert(screens.scorecard.includes('aria-label="View dossier S. Bowler"'),'scorecard super-over dossier');
assert(screens.scorecard.includes('aria-label="View dossier S. Other"'),'scorecard super-over second dossier');
const scorecardControls=controlsOf(screens.scorecard.split('</details>')[1]);
assert(!scorecardControls.includes('data-player-id="20"')&&!scorecardControls.includes('data-player-id="21"')
  &&!scorecardControls.includes('data-player-id="23"')&&!scorecardControls.includes('data-player-id="24"'),
  'scorecard handled dossiers excluded');
assert(scorecardControls.includes('data-player-id="99"')&&!scorecardControls.includes('SELECT_INNINGS')
  &&scorecardControls.includes('data-action="CLOSE_SCORECARD"'),'scorecard fallback controls');
global.window={};
require(root+'/src/adapters/fullScorecard.js');
const scorecardAdapter=window.GCCFullScorecardAdapter;
delete global.window;
const scorecardState={fullScorecard:{innings:[
  {inningsNumber:1,teamName:'Stars',batting:[{name:'First batter'}]},
  {inningsNumber:2,teamName:'Sixers',batting:[{name:'Second batter'}]},
]}};
const renderSelectedInnings=()=>S.renderScorecard(scorecardAdapter.model(scorecardState));
const firstInnings=renderSelectedInnings();
assert(firstInnings.includes('First batter')&&!firstInnings.includes('Second batter'),
  'scorecard initially shows the first innings');
assert(firstInnings.includes('data-action="SELECT_INNINGS" data-innings-number="2"'),
  'scorecard offers the second innings');
assert(scorecardAdapter.dispatch({type:'SELECT_INNINGS',inningsNumber:2},{state:scorecardState}).ok);
const secondInnings=renderSelectedInnings();
assert(secondInnings.includes('Second batter')&&!secondInnings.includes('First batter'),
  'scorecard shows the selected innings after dispatch');
assert(secondInnings.includes('data-action="SELECT_INNINGS" data-innings-number="1"'),
  'scorecard can return to the first innings');
assert(screens.result.includes('84*')&&screens.result.includes('175/3'),'result contract');
assert(!S.renderResult({resultHeadline:'Drawn'}).includes('Player of the match'),'invented POTM');
assert(screens.result.includes('aria-label="View dossier &lt;img src=x onerror=alert(1)&gt;"'),'result potm dossier row');
assert(screens.result.includes('aria-label="View dossier S. Abbott"'),'result award dossier row');
const resultControls=controlsOf(screens.result);
assert(!resultControls.includes('data-player-id="30"')&&!resultControls.includes('data-player-id="31"'),
  'result handled dossiers excluded');
assert(resultControls.includes('data-action="CONTINUE_SEASON_HUB"')
  &&resultControls.includes('data-action="OPEN_FULL_SCORECARD"')
  &&resultControls.includes('data-player-id="98"'),'result fallback controls');
assert(screens.finals.includes('To play'),'finals pending');
assert(screens.finals.includes('MLS — v SYS —'),'finals missing scores');
assert(screens.finals.includes('MLS 175/3 v SYS 170/8'),'finals scores without scorecard');
const partialFinal=S.renderFinals({status:'ready',bracket:[{stage:'final',homeClubId:'a',awayClubId:'b',
  homeScore:'',awayScore:evil}]});
assert(partialFinal.includes('a — v b &lt;img src=x onerror=alert(1)&gt;')
  &&!partialFinal.includes(evil),'finals partial scores are escaped');
assert(screens.finals.includes('SYS')&&screens.finals.includes('data-action="PLAY_FINALS" data-stage="ready"'),'finals action');
assert(screens.finals.includes('data-action="EDIT_FINALS_XI">Edit Playing XI</button>'),
  'finals offers a secondary edit with a valid XI');
const finalsEditPrimary=S.renderFinals({status:'ready',canEditXI:true,xiProblem:'Keeper required',
  primaryAction:{label:'Edit Playing XI',action:{type:'EDIT_FINALS_XI'}}});
assert((finalsEditPrimary.match(/data-action="EDIT_FINALS_XI"/g)||[]).length===1
  &&finalsEditPrimary.includes('data-action="EDIT_FINALS_XI" class="bc-primary"'),
  'finals shows only one edit when editing is primary');
assert(!S.renderFinals({status:'ready',canEditXI:false,
  primaryAction:{label:'Watch',action:{type:'PLAY_FINALS',stage:'ready'}}}).includes('EDIT_FINALS_XI'),
  'finals hides edit when unavailable');
assert(screens.offseason.includes('data-action="REQUEST_RELEASE"'),'release action');
assert(screens.offseason.includes('R. New')&&screens.offseason.includes('Final roster'),'offseason collections');
assert(screens.offseason.includes('T. Trade')&&screens.offseason.includes('I. In'),'offseason movements');
assert(screens.offseason.includes('aria-label="View dossier Prospect"'),'offseason row dossier');
const disabledRow=(screens.offseason.match(/<tr\b[^>]*>[\s\S]*?<\/tr>/g)||[])
  .find((row)=>row.includes('<td>Cover Keeper</td>'));
assert(disabledRow&&disabledRow.includes('aria-label="View dossier Cover Keeper"')
  &&disabledRow.includes('Injury-cover replacement cannot be released in market')
  &&!disabledRow.includes('data-action="REQUEST_RELEASE"'),
  'disabled release reason shown beside dossier button');
assert(!controlsOf(screens.offseason).includes('data-player-id="3"')
  &&!controlsOf(screens.offseason).includes('data-player-id="7"')
  &&controlsOf(screens.offseason).includes('data-player-id="96"'),'offseason dossier placement');
assert(screens.dossier.includes('width:91%'),'rating bar/null');
assert(screens.dossier.includes('data-action="SELECT_TAB" data-tab="career"')
  &&screens.dossier.includes('Select tab: Career'),'dossier tab payloads');
assert(screens.dossier.includes('Batting order: slot 3 of 11'),'batting order stepper');
assert((screens.dossier.match(/data-action="CLOSE_DOSSIER"/g)||[]).length===1,'dossier primary not duplicated');
const dossierPhases=S.renderDossier({...dossierBase,activeTab:'phases'});
assert(dossierPhases.includes('Powerplay')&&dossierPhases.includes('Death')
  &&!dossierPhases.includes('width:91%'),'dossier phases tab');
const dossierCareer=S.renderDossier({...dossierBase,activeTab:'career'});
assert(dossierCareer.includes('Season 2012')&&dossierCareer.includes('2400')
  &&dossierCareer.includes('43.00')&&dossierCareer.includes('7.10')
  &&!dossierCareer.includes('width:91%'),'dossier career tab');
const dossierMgmt=S.renderDossier({...dossierBase,activeTab:'management'});
assert(dossierMgmt.includes('$120k')&&dossierMgmt.includes('94%')&&dossierMgmt.includes('Fresh')
  &&dossierMgmt.includes('Renew soon')&&!dossierMgmt.includes('width:91%'),'dossier management tab');
const dossierEmpty=S.renderDossier({...dossierBase,activeTab:'management',management:null});
assert(dossierEmpty.includes('Nothing to show yet')&&!dossierEmpty.includes('width:91%'),'dossier empty tab');
assert(dossierPhases!==dossierCareer&&dossierCareer!==dossierMgmt,'dossier activeTab changes content');
assert(screens.legacy.includes('S. Abbott')&&screens.legacy.includes('1,200 runs')
  &&screens.legacy.includes('Most runs'),'legacy collections');
assert(screens.legacy.includes('aria-label="View dossier A. Finch"')
  &&screens.legacy.includes('aria-label="View dossier S. Abbott"'),'legacy row dossiers');
const legacyControls=controlsOf(screens.legacy);
assert(legacyControls.includes('data-action="RETURN_HOME"')&&legacyControls.includes('data-player-id="97"'),
  'legacy fallback controls');
for(const id of [40,41,42,43]) assert(!legacyControls.includes(`data-player-id="${id}"`),'legacy handled dossier '+id);
assert(screens.title.includes('Resume T20')&&screens.title.includes('Storage full'),'title save info');
assert(screens.choose.includes('data-club-id="1"'),'choose action');
assert(screens.choose.includes('aria-label="Choose &lt;img'),'unique choose name');
assert(!S.renderChooseClub({clubs:[{clubId:1,clubName:'MLS',shortName:'MLS'}]}).includes('data-action="SELECT_CLUB"'),'choose uses supplied action');
assert(screens.offseason.includes('aria-label="Release Prospect"'),'unique release name');
assert(screens.hub.includes('class="bc-scroll" tabindex="0" role="region"'),'scroll region');
const cuts=S.renderOffseason({year:2012,phase:'cuts',
  managedRoster:[{playerId:3,name:'Prospect',role:'BAT',ovr:60,releaseDisabled:false}],
  finalRoster:{locked:false,players:[{name:'Prospect',role:'BAT',ovr:60}],overfullBy:1},
  actions:[{type:'REQUEST_FINAL_CUT',playerId:3}]});
assert(cuts.includes('data-action="REQUEST_FINAL_CUT"')&&cuts.includes('aria-label="Cut Prospect"'),'cut action');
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
              const cardOverflow=[...document.querySelectorAll('.bc-card,.bc-scroll')]
                .filter(x=>x.scrollWidth>x.clientWidth)
                .map(x=>({cls:x.className,sw:x.scrollWidth,cw:x.clientWidth}));
              const pairs=[];
              for(const el of document.querySelectorAll('.bc h2,.bc h3,.bc td,.bc th,.bc-sub,.bc-note,.bc-alert,.bc-good,.bc-pill,summary,button')){
                if(!el.textContent.trim()) continue;
                let bg='rgba(0, 0, 0, 0)',n=el;
                while(n&&bg==='rgba(0, 0, 0, 0)'){bg=getComputedStyle(n).backgroundColor;n=n.parentElement;}
                pairs.push([el.tagName,getComputedStyle(el).color,bg]);
              }
              return {overflow:d.scrollWidth>d.clientWidth,cardOverflow,
                minBtn:btns.length?Math.min(...btns.map(r=>Math.min(r.width,r.height))):44,
                minFont:Math.min(...fonts),pairs}}""")
            assert not errs and not m['overflow'] and not m['cardOverflow'] \
                and m['minBtn'] >= 44 and m['minFont'] >= 11, (name, w, m, errs)
            worst = 99
            for tag, fg, bg in m['pairs']:
                ratio = (max(lum(fg), lum(bg)) + .05) / (min(lum(fg), lum(bg)) + .05)
                worst = min(worst, ratio)
                assert ratio >= (7 if tag == 'TH' else 4.5), (name, w, tag, fg, bg, ratio)
            print(f"screens {name} {w}px OK overflow=0 cardOverflow=0 minBtn={m['minBtn']} "
                  f"minFont={m['minFont']} minContrast={worst:.2f}")
            pg.emulate_media(reduced_motion='reduce')
            active_motion = pg.evaluate("""() => [...document.querySelectorAll('.bc, .bc *')]
              .filter(el => {
                const s = getComputedStyle(el);
                return s.animationName !== 'none' ||
                  (s.transitionProperty !== 'none' &&
                    s.transitionDuration.split(',').some(duration => parseFloat(duration) > 0));
              }).map(el => el.outerHTML.slice(0, 120))""")
            assert not active_motion, (name, w, active_motion)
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
    motion_css = (".bc .motion-probe{animation:probe-spin 1s linear infinite;"
                  "transition:opacity 1s ease}"
                  "@keyframes probe-spin{to{transform:rotate(360deg)}}")
    motion_js = """()=>{
      const b=document.querySelector('.bc');
      const probe=document.createElement('button');
      probe.className='motion-probe';probe.textContent='Motion probe';b.appendChild(probe);
      const cs=getComputedStyle(probe);
      const active=[...document.querySelectorAll('.bc *')].map(el=>{
        const s=getComputedStyle(el);
        return {tag:el.tagName,cls:el.className,animationName:s.animationName,
          animationDuration:s.animationDuration,transitionProperty:s.transitionProperty,
          transitionDuration:s.transitionDuration};}).filter(x=>
        x.animationName!=='none'||
        x.animationDuration.split(',').some(v=>parseFloat(v)!==0)||
        x.transitionProperty!=='none'||
        x.transitionDuration.split(',').some(v=>parseFloat(v)!==0));
      return {probe:{animationName:cs.animationName,animationDuration:cs.animationDuration,
        transitionProperty:cs.transitionProperty,transitionDuration:cs.transitionDuration},active};}"""
    pg.add_style_tag(content=motion_css)
    rm = pg.evaluate(motion_js)
    assert rm['probe']['animationName'] == 'none' and rm['probe']['transitionProperty'] == 'none' \
        and not rm['active'], rm
    normal = b.new_page(viewport={'width': 390, 'height': 900}, reduced_motion='no-preference')
    normal.goto(f.as_uri()); normal.add_style_tag(content=motion_css)
    motion = normal.evaluate(motion_js)['probe']
    assert motion['animationName'] == 'probe-spin' and motion['animationDuration'] == '1s' \
        and motion['transitionProperty'] == 'opacity' and motion['transitionDuration'] == '1s', motion
    normal.close()
    print(f"screens focus/reduced-motion OK {focus} probe={motion}")
    pg.close(); b.close()
print('broadcast_screens OK screens=12 widths=320,390,1280')
