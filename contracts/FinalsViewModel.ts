type Frozen<T> = {readonly [K in keyof T]: Frozen<T[K]>}
type Seed = 1|2|3|4
type Stage = 'ready'|'semis'|'gf-ready'|'done'
export type FinalsAction =
 | {type:'PLAY_FINALS';stage:'ready'|'gf-ready'}
 | {type:'ADVANCE_FINALS'}
 | {type:'EDIT_FINALS_XI'}
 | {type:'OPEN_SEASON_REVIEW'}
export type ScorecardAction = {type:'OPEN_SCORECARD';matchId:string}
export type FinalsViewModel = Frozen<
 | {status:'loading'|'empty'; errorMessage:null}
 | {status:'error';errorCode:'NON_LIVE_STATE';errorMessage:string}
 | {
 status:'ready';errorMessage:null;year:number;stage:Stage
 qualified:boolean;userSeed:Seed|null
 userOutcome:'active'|'eliminated_sf'|'runner_up'|'champion'|'non_qualifier'
 championClubId:string|null
 xiProblem:string|null;canEditXI:boolean
 primaryAction:{label:string;action:FinalsAction}
 clubsMap:Record<string,{name:string;abbreviation:string}>
 roadToFinal:{clubId:string;text:string}[]
 bracket:{
   stage:'semiFinal'|'final';matchId:string
   homeClubId:string;awayClubId:string;winnerClubId:string|null
   homeSeed:Seed;awaySeed:Seed;venue:string|null
   homeScore:string|null;awayScore:string|null;marginText:string|null
   scorecardAvailable:boolean
 }[]
}>
declare global {
 interface Window {
  GCCFinals:{
   getViewModel(state?:Record<string,unknown>):FinalsViewModel
   dispatch(
    action:FinalsAction|ScorecardAction,
    context?:{
     state:Record<string,unknown>
     GCC:Record<string,unknown>
     GCC8:Record<string,unknown>
     GCCScorecards?:Record<string,unknown>
     [key:string]:unknown
    }
   ):{ok:boolean;error?:string}
  }
 }
}
