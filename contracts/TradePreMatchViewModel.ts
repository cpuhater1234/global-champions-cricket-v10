type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type TradePreMatchMode = 'trade' | 'preview' | 'toss';

export interface TradeAssetOption {
  id: number;
  label: string;
  role?: 'BAT' | 'WK' | 'AR' | 'BOWL';
  ovr?: number;
  isKeeper?: boolean;
}

export interface TradePickOption {
  pickId: string;
  round: 1 | 2;
  label: string;
  overallPick?: number;
}

export interface TradeSideSelection {
  clubId: number;
  clubName: string;
  shortName: string;
  playerSlot1Id: number | null;
  playerSlot2Id: number | null;
  pickRound1Id: string | null;
  pickRound2Id: string | null;
  availablePlayers: TradeAssetOption[];
  availablePicks: TradePickOption[];
}

export interface TradeEvaluationBanner {
  severity: 'ok' | 'warning' | 'error';
  message: string;
  keeperWarning: boolean;
  canReviewOffer: boolean;
}

export interface TradeBuilderState {
  tradesRemaining: number;
  tradesLimit: number;
  departuresRemaining: number;
  rulesNote: string;
  draftLotteryActive: boolean;
  partnerOptions: Array<{ clubId: number; clubName: string; shortName: string }>;
  userSide: TradeSideSelection;
  partnerSide: TradeSideSelection;
  evaluation: TradeEvaluationBanner;
}

export interface PitchTraitMeter {
  key: string;
  label: string;
  value: number;
}

export interface MatchPreviewState {
  fixtureId: string;
  roundLabel: string;
  homeTeam: { name: string; shortName: string; recordText: string };
  awayTeam: { name: string; shortName: string; recordText: string };
  venue: string;
  weatherForecast: string;
  pitchSummary: string;
  pitchTraits: PitchTraitMeter[];
}

export interface CoinTossState {
  fixtureId: string;
  venue: string;
  winnerClubName: string;
  winnerShortName: string;
  userWonToss: boolean;
  pitchSummary: string;
  conditionsText: string;
  rainRiskText: string;
}

export type TradePreMatchAction =
  | { type: 'SELECT_TRADE_PARTNER'; clubId: number }
  | { type: 'SET_TRADE_PLAYER'; side: 'user' | 'partner'; slot: 1 | 2; playerId: number | null }
  | { type: 'SET_TRADE_PICK'; side: 'user' | 'partner'; round: 1 | 2; pickId: string | null }
  | { type: 'REVIEW_TRADE_OFFER' }
  | { type: 'CANCEL_TRADE' }
  | { type: 'GO_TO_TOSS' }
  | { type: 'EDIT_PLAYING_XI' }
  | { type: 'CHOOSE_TOSS_DECISION'; decision: 'bat' | 'field' }
  | { type: 'CLOSE_MODAL' };

export type TradePreMatchViewModel = Frozen<{
  mode: TradePreMatchMode;
  trade: TradeBuilderState | null;
  preview: MatchPreviewState | null;
  toss: CoinTossState | null;
  actions: TradePreMatchAction[];
}>;
