type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type ConditionBandLevel = 'low' | 'mid' | 'high';

export interface ConditionBand {
  key: 'pace_carry' | 'spin_grip' | 'boundaries';
  label: 'Pace & carry' | 'Spin & grip' | 'Boundaries';
  level: ConditionBandLevel;
  valueText: string;
}

export interface ClubBrief {
  clubId: number;
  clubName: string;
  shortName: string;
  isExpansion: boolean;
  ground: string;
  traitPill: string;
  groundRead: string;
  plan: string;
  conditionBands: ConditionBand[];
}

export interface FoundationDrawState {
  active: boolean;
  revealedCount: number;
  totalCount: number;
  paused: boolean;
  speed: 1 | 2 | 4;
  complete: boolean;
}

export type ChooseClubAction =
  | { type: 'SELECT_CLUB'; clubId: number }
  | { type: 'CONFIRM_CLUB'; clubId: number }
  | { type: 'TOGGLE_DRAW_PAUSE' }
  | { type: 'SET_DRAW_SPEED'; speed: 1 | 2 | 4 }
  | { type: 'REVEAL_ALL_CLUBS' }
  | { type: 'PROCEED_FROM_DRAW' };

export type ChooseClubViewModel = Frozen<{
  mode: 'draw' | 'select';
  draw: FoundationDrawState;
  clubs: ClubBrief[];
  selectedClubId: number | null;
  selectedClub: ClubBrief | null;
  actions: ChooseClubAction[];
}>;
