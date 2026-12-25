type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type PowerplayStatus = 'opening' | 'standard' | 'surge-available' | 'surge-active' | 'used';

export type MatchPhaseStage = 'first-innings' | 'innings-break' | 'second-innings' | 'super-over' | 'completed';

export type SimulationSpeed = 1 | 2 | 4 | 8;

export interface MatchClubRef {
  id: number;
  abbr?: string;
  name: string;
  shortName: string;
  isUser?: boolean;
}

export interface PowerplayState {
  status: PowerplayStatus;
  label: string;
  oversRemaining: number;
  surgeStartOver: number | null;
  surgeEndOver: number | null;
  canActivateSurge: boolean;
  reserveMessage: string | null;
}

export interface RunWormPoint {
  over: number;
  firstInningsRuns: number | null;
  secondInningsRuns: number | null;
  wicket: boolean;
  inPowerplay: boolean;
  inPowerSurge: boolean;
}

export interface BatterAtCrease {
  playerId: number;
  name: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  strikeRate: string;
  onStrike: boolean;
}

export interface BowlerSpellSummary {
  playerId: number;
  name: string;
  overs: string;
  maidens: number;
  runs: number;
  wickets: number;
  economy: string;
  maxOvers: number;
  eligibleNextOver: boolean;
  ineligibleReason: string | null;
}

export interface BallOutcomePill {
  ballInOver: number;
  label: string;
  runs: number;
  isWicket: boolean;
  isBoundary: boolean;
  isExtra: boolean;
  isSurge: boolean;
}

export interface CommentaryEventRow {
  id: string;
  overBall: string;
  bowlerName: string;
  batterName: string;
  outcomeLabel: string;
  text: string;
  isWicket: boolean;
  isBoundary: boolean;
  isSurge: boolean;
}

export interface MatchConditionBanner {
  isSuperOver: boolean;
  superOverRound: number;
  rainInterrupted: boolean;
  rainBannerText: string | null;
  revisedTarget: number | null;
  revisedOvers: number | null;
}

export type LiveMatchdayAction =
  | { type: 'PLAY_NEXT_BALL' }
  | { type: 'SIM_OVER' }
  | { type: 'SIM_INNINGS' }
  | { type: 'SIM_MATCH' }
  | { type: 'SET_SIM_SPEED'; speed: SimulationSpeed }
  | { type: 'ACTIVATE_POWER_SURGE' }
  | { type: 'SELECT_BOWLER'; playerId: number }
  | { type: 'OPEN_FULL_SCORECARD' }
  | { type: 'VIEW_MATCH_RESULT' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export type LiveMatchdayViewModel = Frozen<{
  year: number;
  round: number;
  matchId: string;
  venue: string;
  pitchTrait: string;
  weather: string;
  stage: MatchPhaseStage;
  isUserBatting: boolean;
  isUserBowling: boolean;
  isSimulating: boolean;
  simSpeed: SimulationSpeed;
  battingClub: MatchClubRef;
  bowlingClub: MatchClubRef;
  runs: number;
  wickets: number;
  oversText: string;
  maxOvers: number;
  crr: string;
  target: number | null;
  runsNeeded: number | null;
  ballsRemaining: number | null;
  rrr: string | null;
  firstInningsSummary: string | null;
  resultHeadline: string | null;
  powerplay: PowerplayState;
  conditions: MatchConditionBanner;
  pendingBowlerSelection: boolean;
  bowlerOptions: BowlerSpellSummary[];
  strikers: BatterAtCrease[];
  currentBowler: BowlerSpellSummary | null;
  thisOver: BallOutcomePill[];
  runWorm: RunWormPoint[];
  commentary: CommentaryEventRow[];
  actions: LiveMatchdayAction[];
}>;
