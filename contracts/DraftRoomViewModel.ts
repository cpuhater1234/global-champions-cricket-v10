type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type DraftRoomMode = 'lottery' | 'foundation' | 'annual';

export type PlayerRole = 'BAT' | 'WK' | 'AR' | 'BOWL';

export interface DraftClubRef {
  id: number;
  name: string;
  shortName: string;
  isUser?: boolean;
}

export interface DraftPoolPlayer {
  playerId: number;
  name: string;
  role: PlayerRole;
  ovr: number;
  age?: number;
  battingStyle?: string;
  bowlingStyle?: string;
  nationality?: string;
  tag?: string;
}

export interface LotterySlot {
  pickOrder: number;
  club: DraftClubRef;
  previousStanding?: number;
  lotteryOddsPct?: number;
  allocatedRounds: { round: number; overall: number }[];
}

export interface DraftBoardCell {
  overall: number;
  round: number;
  pickInRound: number;
  club: DraftClubRef;
  status: 'picked' | 'onTheClock' | 'upcoming';
  player?: DraftPoolPlayer;
}

export interface DraftSelectionEntry {
  overall: number;
  round: number;
  club: DraftClubRef;
  player: DraftPoolPlayer;
}

export interface AllocatedPickSlot {
  round: number;
  overall: number;
  status: 'used' | 'current' | 'upcoming';
  pickedPlayer?: DraftPoolPlayer;
}

export interface SquadCompositionSummary {
  totalPicked: number;
  squadLimit: number;
  vacanciesRemaining: number;
  byRole: Record<PlayerRole, number>;
  roster: DraftPoolPlayer[];
}

export type DraftRoomCompletionRoute = '@05' | '@10';

export type DraftRoomAction =
  | { type: 'START_DRAFT' }
  | { type: 'DRAFT_PLAYER'; playerId: number }
  | { type: 'SIM_NEXT_PICK' }
  | { type: 'SIM_TO_USER_PICK' }
  | { type: 'AUTO_PICK_REMAINING' }
  | { type: 'TOGGLE_DRAFT_BOARD' }
  | { type: 'ENTER_TEAM_ROOM' }
  | { type: 'RETURN_TO_OFFSEASON' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export type DraftRoomViewModel = Frozen<{
  year: number;
  mode: DraftRoomMode;
  isComplete: boolean;
  completionRoute: DraftRoomCompletionRoute | null;
  currentRound: number;
  totalRounds: number;
  currentOverallPick: number;
  totalPicks: number;
  onTheClock: DraftClubRef | null;
  canUserPick: boolean;
  isSimulating: boolean;
  boardOpen: boolean;
  lotteryOrder: LotterySlot[];
  pool: DraftPoolPlayer[];
  board: DraftBoardCell[];
  recentSelections: DraftSelectionEntry[];
  squad: SquadCompositionSummary;
  allocatedPicks: AllocatedPickSlot[];
  actions: DraftRoomAction[];
}>;
