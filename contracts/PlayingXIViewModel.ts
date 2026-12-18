type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
export type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type PlayingXIContext = 'pre-season' | 'mid-season' | 'injury-replacement';

export type PlayingXIReturnRoute = '@06' | '@09';

export type PlayerRole = 'BAT' | 'WK' | 'AR' | 'BOWL';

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
  injuryLabel?: string;
  battingOrder?: number;
  canPick: boolean;
  canSwap: boolean;
  isPendingSwapIn: boolean;
  isSwapOutTarget: boolean;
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
  oversCapacity: number;
  groundReport: string | null;
  recognisedKeeper: boolean;
  bowlingOptions: number;
  advisoryWarnings: string[];
}>;

export type HardBlockStatus = Frozen<{
  selectedCount: number;
  injuredOutInXI: number;
  canConfirm: boolean;
  confirmLabel: string;
  blockingReasons: string[];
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
  | { type: 'OPEN_TEAM_ANALYSIS' }
  | { type: 'CONFIRM_PLAYING_XI' }
>;

export type PlayingXIViewModel = Frozen<{
  year: number;
  context: PlayingXIContext;
  returnRoute: PlayingXIReturnRoute;
  nextFixture: NextFixtureContext | null;
  xi: PlayingXIPlayerRow[];
  bench: PlayingXIPlayerRow[];
  pendingSwapIn: PlayingXIPlayerRow | null;
  pitchRail: PitchRailSummary;
  eligibility: HardBlockStatus;
  actions: PlayingXIAction[];
}>;
