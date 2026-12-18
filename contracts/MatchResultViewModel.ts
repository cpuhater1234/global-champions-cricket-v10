type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type MatchContinuationRoute = '@05' | '@06' | '@09';

export interface ResultClubRef {
  id: number;
  name: string;
  shortName: string;
  isUser?: boolean;
}

export interface InningsSummaryCard {
  club: ResultClubRef;
  runs: number;
  wickets: number;
  oversText: string;
  runRate: string;
}

export interface AwardStatBox {
  label: string;
  value: string;
}

export interface MatchAwardEntry {
  title: string;
  playerId: number;
  playerName: string;
  clubShortName: string;
  summaryText: string;
  statStrip: AwardStatBox[];
  isPrimaryPotm: boolean;
}

export interface SuperOverRoundSummary {
  roundNumber: number;
  firstBattingClub: ResultClubRef;
  firstScoreText: string;
  secondBattingClub: ResultClubRef;
  secondScoreText: string;
  outcomeText: string;
}

export interface UpNextPreview {
  roundLabel: string;
  opponentName: string;
  opponentShortName: string;
  homeAway: 'HOME' | 'AWAY';
  venue: string;
  xiBlockingReason: string | null;
}

export type MatchResultAction =
  | { type: 'CONTINUE_SET_NEXT_XI' }
  | { type: 'CONTINUE_SEASON_HUB' }
  | { type: 'CONTINUE_BACK_TO_FINALS' }
  | { type: 'OPEN_FULL_SCORECARD'; matchId: string }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export type MatchResultViewModel = Frozen<{
  year: number;
  round: number;
  stageLabel: string;
  matchId: string;
  venue: string;
  resultHeadline: string;
  marginText: string;
  winnerClub: ResultClubRef | null;
  winnerClubDetails: ResultClubRef | null;
  isNoResult: boolean;
  noScorebook: boolean;
  noResultReason: string | null;
  homeInnings: InningsSummaryCard | null;
  awayInnings: InningsSummaryCard | null;
  superOver: SuperOverRoundSummary[];
  potm: MatchAwardEntry | null;
  secondaryAwards: MatchAwardEntry[];
  upNext: UpNextPreview | null;
  continuationRoute: MatchContinuationRoute;
  continuationLabel: string;
  primaryAction: MatchResultAction;
  actions: MatchResultAction[];
}>;
