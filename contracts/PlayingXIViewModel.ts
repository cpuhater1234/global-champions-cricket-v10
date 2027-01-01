type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
export type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type PlayingXIContext = 'pre-season' | 'mid-season' | 'injury-replacement';

export type PlayingXIReturnRoute = '@06' | '@09' | '@season' | '@finals';

export type PlayerRole = 'BAT' | 'WK' | 'AR' | 'BOWL';

export type PlayingXIStatusTag = Frozen<{
  text: string;
  tone?: string;
}>;

export type PlayingXIRating = Frozen<{
  value: number;
  band: string | null;
  tone: string | null;
}>;

export type PlayingXIPlayerRow = Frozen<{
  playerId: number;
  name: string;
  role: PlayerRole;
  ovr: number;
  battingScore?: number;
  bowlingScore?: number;
  keeping?: number;
  injured: boolean;
  injuryStatus: 'FIT' | 'OUT';
  injuryState?: 'FIT' | 'MANAGING' | 'OUT';
  injuryLabel?: string;
  battingOrder?: number;
  canPick: boolean;
  canSwap: boolean;
  isPendingSwapIn: boolean;
  isSwapOutTarget: boolean;
  roleRaw?: string;
  roleLabel?: string;
  overall?: number;
  age?: number | null;
  bat?: number | null;
  bowl?: number | null;
  fielding?: number | null;
  form?: number | null;
  formLabel?: string | null;
  formTone?: 'positive' | 'neutral' | 'negative';
  status?: PlayingXIStatusTag[];
  slot?: number | null;
  keeper?: boolean | null; // null: engine keeper read unavailable
  outOfRole?: boolean;
  rating?: PlayingXIRating | null;
  coverAvailable?: boolean;
  isResolvedKeeper?: boolean;
  meta?: string;
}>;

export type NextFixtureContext = Frozen<{
  round: number;
  homeAway: 'HOME' | 'AWAY';
  opponentName: string;
  opponentShortName: string;
  ground: string;
  pitchTrait: string;
  weather: string;
  groundReport?: string;
}>;

export type PitchRailSummary = Frozen<{
  xiRating: number;
  battingScore: number;
  bowlingScore: number;
  oversCapacity: number | null;
  groundReport: string | null;
  recognisedKeeper: boolean | null; // null: unknown, not a negative
  keeperState?: 'natural' | 'emergency' | 'none' | 'unknown';
  bowlingOptions: number | null;
  advisoryWarnings: string[];
  keeperName?: string | null;
  keeperLabel?: string;
  ground?: Frozen<{ name: string; description: string }>;
  conditions?: string | null;
  balanceTitle?: string;
  balanceText?: string;
  balanceTone?: 'ok' | 'advisory' | 'blocker';
  paceAttack?: number | null;
  spinAttack?: number | null;
  fielding?: number | null;
  chemistry?: number | null;
}>;

export type HardBlockStatus = Frozen<{
  selectedCount: number;
  injuredOutInXI: number;
  canConfirm: boolean;
  confirmLabel: string;
  blockingReasons: string[];
}>;

export type PlayingXIDesk = Frozen<{
  kicker: string;
  count: number;
  rating: PlayingXIRating | null;
  returnLabel: string;
  problem: string;
  openQuestion: string;
  advisoryTitle?: string;
  swapping: boolean;
  incomingName: string;
}>;

export type PlayingXIClub = Frozen<{
  name: string;
  abbr: string;
  ground: string;
  trait: string;
  color: string | null;
  accent: string | null;
  ink: string | null;
  presentation?: Frozen<{ color: string | null; accent: string | null; ink: string | null }>;
}>;

export type PlayingXIAction = Frozen<
  | { type: 'SELECT_RECOMMENDED_XI' }
  | { type: 'RESET_NATURAL_ORDER' }
  | { type: 'CLEAR_XI' }
  | { type: 'ADD_TO_XI'; playerId: number }
  | { type: 'REMOVE_FROM_XI'; playerId: number }
  | { type: 'BEGIN_SWAP'; playerId: number }
  | { type: 'CANCEL_SWAP' }
  | { type: 'REPLACE_XI'; outPlayerId: number; inPlayerId: number }
  | { type: 'MOVE_BATTING_SLOT'; playerId: number; direction: 'up' | 'down' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number }
  | { type: 'OPEN_INJURY_COVER'; playerId: number }
  | { type: 'OPEN_TEAM_ANALYSIS' }
  | { type: 'CONFIRM_PLAYING_XI' }
>;

export type PlayingXIViewModel = Frozen<{
  year: number;
  context: PlayingXIContext;
  returnRoute: PlayingXIReturnRoute;
  returnLabel?: string;
  seasonLabel?: string;
  progress?: 'preseason' | 'league' | 'finals-pending' | 'finals' | 'complete' | 'offseason';
  nextFixture: NextFixtureContext | null;
  club?: PlayingXIClub;
  desk?: PlayingXIDesk;
  xi: PlayingXIPlayerRow[];
  bench: PlayingXIPlayerRow[];
  pendingSwapIn: PlayingXIPlayerRow | null;
  pitchRail: PitchRailSummary;
  eligibility: HardBlockStatus;
  actions: PlayingXIAction[];
}>;
