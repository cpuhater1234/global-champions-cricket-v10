type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type OffseasonPhase = 'market' | 'lottery' | 'draft' | 'cuts' | 'ready';

export type Unavailable = {
  status: 'unavailable';
  reason: 'legacy-save' | 'post-reset';
};

export interface TeamRef {
  id: number;
  name: string;
  shortName: string;
}

export interface PlayerRef {
  playerId: number;
  name: string;
  role: string;
  ovr: number;
  age?: number;
  teamId?: number;
}

export interface PlayerLine {
  playerId: number;
  name: string;
  stat: string;
  role?: string;
}

export interface PlayerRow extends PlayerRef {
  contractYears?: number;
  form?: string;
  injured?: boolean;
}

export type SaveStatusViewModel = Frozen<{
  state: 'error';
  message: string;
  code?: string;
}>;

export interface OffseasonStep {
  id: OffseasonPhase;
  label: string;
  state: 'done' | 'current' | 'upcoming';
  routesTo?: '@04';
}

export interface OffseasonBudget {
  retiredCount: number;
  cutsUsed: number;
  cutsLimit: number;
  voluntaryDeparturesRemaining: number;
  tradesRemaining: number;
  isOverfull: boolean;
}

export interface LastSeasonSnapshot {
  champion: TeamRef | Unavailable;
  userFinishingPosition: number | Unavailable;
  topPerformers: PlayerLine[] | Unavailable;
  keyMoments: string[] | Unavailable;
  strengths: string[] | Unavailable;
}

export interface OffseasonMovements {
  retired: PlayerRef[];
  released: PlayerRef[];
  tradedOut: PlayerRef[];
  incoming: PlayerRef[];
}

export interface DevelopmentEntry {
  playerId: number;
  name: string;
  ovrBefore: number;
  ovrAfter: number;
  ovrDelta: number;
  recordedChanges: string[];
}

export interface ScoutingBrief {
  powerplay: string;
  middle: string;
  death: string;
  recommendations: string[];
}

export interface ManagedRosterRow extends PlayerRow {
  releaseDisabled: boolean;
  releaseDisabledReason?: string;
  isReplacement: boolean;
}

export interface FinalRosterState {
  locked: boolean;
  players: PlayerRef[];
  overfullBy: number;
}

export interface PickGuide {
  allocatedPicks: { round: number; overall: number }[];
  supplementaryNote: string | null;
}

export type OffseasonAction =
  | { type: 'OPEN_TRADE_DESK' }
  | { type: 'REQUEST_RELEASE'; playerId: number }
  | { type: 'CONFIRM_RELEASE'; playerId: number }
  | { type: 'KEEP_SQUAD' }
  | { type: 'REQUEST_DRAFT_DRAW' }
  | { type: 'START_DRAFT_DRAW' }
  | { type: 'START_ANNUAL_DRAFT' }
  | { type: 'REQUEST_FINAL_CUT'; playerId: number }
  | { type: 'CONFIRM_FINAL_CUT'; playerId: number }
  | { type: 'LODGE_FINAL_LIST' }
  | { type: 'ENTER_TEAM_ROOM' }
  | { type: 'OPEN_ARCHIVE' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export type OffseasonViewModel = Frozen<{
  year: number;
  phase: OffseasonPhase;
  steps: OffseasonStep[];
  vacancies: number;
  budget: OffseasonBudget;
  lastSeason: LastSeasonSnapshot;
  movements: OffseasonMovements;
  arrivals: PlayerRef[];
  development: DevelopmentEntry[];
  scoutingBrief: ScoutingBrief | Unavailable;
  managedRoster: ManagedRosterRow[];
  finalRoster: FinalRosterState;
  pickGuide: PickGuide | null;
  saveStatus: SaveStatusViewModel | null;
  actions: OffseasonAction[];
}>;
