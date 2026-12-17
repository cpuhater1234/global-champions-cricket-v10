type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
export type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type ScorecardPotm = Frozen<{
  name: string;
  reason?: string;
  playerId?: number;
}>;

export type BattingScorecardRow = Frozen<{
  playerId?: number;
  name: string;
  dismissal: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  strikeRate: string | null;
}>;

export type BowlingScorecardRow = Frozen<{
  playerId?: number;
  name: string;
  overs: string;
  maidens: number | null;
  runs: number;
  wickets: number;
  economy: string | null;
}>;

export type FallOfWicketEntry = Frozen<{
  wicket: number;
  score: number;
  overs: string;
  batterName?: string;
}>;

export type SuperOverDelivery = Frozen<{
  ballLabel: string;
  outcome: string;
  runs: number;
  isWicket: boolean;
}>;

export type SuperOverInningsBreakdown = Frozen<{
  teamName: string;
  shortName: string;
  bowlerName: string;
  bowlerId?: number;
  deliveries: SuperOverDelivery[];
  totalText: string;
}>;

export type SuperOverRoundView = Frozen<{
  roundNumber: number;
  firstInnings: SuperOverInningsBreakdown;
  secondInnings: SuperOverInningsBreakdown;
  outcomeText: string;
}>;

export type ScorecardInningsView = Frozen<{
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
}>;

export type FullScorecardAction = Frozen<
  | { type: 'SELECT_INNINGS'; inningsNumber: number }
  | { type: 'CLOSE_SCORECARD' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number }
>;

export type FullScorecardViewModel = Frozen<{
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
}>;
