type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type PlayerDossierTab = 'skills' | 'phases' | 'career' | 'management';

export type PlayerRole = 'BAT' | 'WK' | 'AR' | 'BOWL';

export type OvrTierBand = 'Elite' | 'Star' | 'Core' | 'Squad' | 'Fringe';

export interface PlayerIdentityHeader {
  playerId: number;
  name: string;
  clubShortName: string;
  role: PlayerRole;
  country: string;
  age: number;
  careerStage: string;
  ovr: number;
  ovrTier: OvrTierBand | string;
  form: string;
  injured: boolean;
  injuryStatus: 'FIT' | 'OUT';
  injuryLabel: string | null;
}

export interface PlayerSkillAttribute {
  key: string;
  label: string;
  value: number;
  group: 'core' | 'batting' | 'bowling' | 'fielding';
}

export interface BattingOrderStepper {
  currentSlot: number;
  totalSlots: number;
  canMoveUp: boolean;
  canMoveDown: boolean;
}

export interface PhaseSplitRow {
  phase: 'Powerplay' | 'Middle' | 'Death' | 'New Ball';
  primaryValue: string;
  secondaryValue: string;
  rating: number;
}

export interface CareerStatLine {
  label: string;
  matches: number;
  runs: number;
  battingAvg: string | null;
  strikeRate: string | null;
  wickets: number;
  economy: string | null;
  bowlingAvg: string | null;
}

export interface ManagementSummary {
  contractYearsRemaining: number;
  salaryText: string;
  morale: string;
  fitnessPct: number;
  workloadStatus: string;
  tradeValueText: string;
  notes: string[];
}

export type PlayerDossierAction =
  | { type: 'SELECT_TAB'; tab: PlayerDossierTab }
  | { type: 'CLOSE_DOSSIER' }
  | { type: 'DRAFT_PLAYER'; playerId: number }
  | { type: 'ADD_TO_XI'; playerId: number }
  | { type: 'BEGIN_SWAP'; playerId: number }
  | { type: 'OPEN_INJURY_COVER'; playerId: number }
  | { type: 'MOVE_BATTING_SLOT'; playerId: number; direction: 'up' | 'down' };

export type PlayerDossierViewModel = Frozen<{
  activeTab: PlayerDossierTab;
  availableTabs: PlayerDossierTab[];
  identity: PlayerIdentityHeader;
  skills: PlayerSkillAttribute[];
  battingOrderStepper: BattingOrderStepper | null;
  battingPhases: PhaseSplitRow[];
  bowlingPhases: PhaseSplitRow[];
  latestSeason: CareerStatLine | null;
  careerTotals: CareerStatLine | null;
  management: ManagementSummary | null;
  primaryFooterAction: PlayerDossierAction | null;
  primaryFooterLabel: string | null;
  actions: PlayerDossierAction[];
}>;
