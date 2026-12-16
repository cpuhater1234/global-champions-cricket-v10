type Immutable<T> = { readonly [K in keyof T]: Immutable<T[K]> }
type Club = {abbr:string; name:string}
export type SuperOverInnings = Immutable<{club:Club; total:number; wickets:number; balls:number; bowler:{name:string}}>
export type SuperOverRound = Immutable<{innings:SuperOverInnings[]}>
export type ScorecardBatter = Immutable<{name:string; captain:boolean|null; keeper:boolean|null; dismissal:string; runs:number; balls:number; fours:number; sixes:number; sr:string|null}>
export type ScorecardBowler = Immutable<{name:string; overs:string; maidens:number|null; runs:number; wickets:number; econ:string|null}>
export type ScorecardWicket = Immutable<{wicket:number; score:number; batter:string|null; over:string}>
export type ScorecardInnings = Immutable<{
 club:Club; opposition:string; ink:string
 display:{score:string; overs:string; allOut:boolean; reached:boolean; closed:boolean}
 extras:number; extrasBreakdown:{byes:number;legByes:number;wides:number;noBalls:number;penalty:number|null}|null
 batting:ScorecardBatter[]; bowling:ScorecardBowler[]; dnb:string[]; fall:ScorecardWicket[]|null
}>
export type ScorecardViewModel = Immutable<{
 status:'ready'|'loading'|'empty'|'error';errorMessage:string|null
 roundLabel:string|null;matchTitle:string;resultHeadline:string|null
 potm:{name:string;reason:string|null}|null
 authoritative:boolean|null; displayOnly:boolean; historyMode:'ballByBall'|'summaryOnly'
 innings:ScorecardInnings[]; tieBreak:{rounds:SuperOverRound[];legacy:boolean}|null
}>
export type OpenScorecard = {readonly type:'OPEN_SCORECARD';readonly matchId:string}
declare global {
 interface Window {
  GCCScorecards:{dispatch(action:OpenScorecard):{ok:boolean;error?:string};resolve(id:string):ScorecardViewModel|null}
  GCCFullScorecard:{
    FullScorecardModal(props:{model:ScorecardViewModel}):string
    mountFullScorecard(root:HTMLElement,props:{model:ScorecardViewModel;onClose:()=>void}):{destroy():void;update(props:{model:ScorecardViewModel}):void}
  }
 }
}
