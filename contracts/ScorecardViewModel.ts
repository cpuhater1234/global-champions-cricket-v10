export interface ScorecardPotm {
  name: string;
  reason?: string;
  playerId?: number;
}

export interface BattingScorecardRow {
  playerId?: number;
  name: string;
  dismissal: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  strikeRate: string;
}

export interface BowlingScorecardRow {
  playerId?: number;
  name: string;
  overs: string;
  maidens: number;
  runs: number;
  wickets: number;
  economy: string;
}

export interface FallOfWicketEntry {
  wicket: number;
  score: number;
  overs: string;
  batterName?: string;
}

export interface SuperOverDelivery {
  ballLabel: string;
  outcome: string;
  runs: number;
  isWicket: boolean;
}

export interface SuperOverInningsBreakdown {
  teamName: string;
  shortName: string;
  bowlerName: string;
  bowlerId?: number;
  deliveries: SuperOverDelivery[];
  totalText: string;
}

export interface SuperOverRoundView {
  roundNumber: number;
  firstInnings: SuperOverInningsBreakdown;
  secondInnings: SuperOverInningsBreakdown;
  outcomeText: string;
}

export interface ScorecardInningsView {
  inningsNumber: number;
  teamName: string;
  shortName: string;
  totalRuns: number;
  wickets: number;
  oversText: string;
  runRate: string;
  extrasText: string;
  batting: BattingScorecardRow[];
  bowling: BowlingScorecardRow[];
  fallOfWickets: FallOfWicketEntry[];
}

export type FullScorecardAction =
  | { type: 'SELECT_INNINGS'; inningsNumber: number }
  | { type: 'CLOSE_SCORECARD' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export interface FullScorecardViewModel {
  matchId: string;
  title: string;
  subtitle: string;
  venue: string;
  resultHeadline: string;
  displayOnly: boolean;
  summaryOnly: boolean;
  legacyNotice: string | null;
  potm: ScorecardPotm | null;
  activeInningsNumber: number;
  innings: ScorecardInningsView[];
  superOverRounds: SuperOverRoundView[];
  actions: FullScorecardAction[];
}
