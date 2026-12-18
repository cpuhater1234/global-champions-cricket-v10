export type SigningWireFilter = 'all' | 'signed' | 'declined';

export interface SigningWireEntry {
  id: string;
  day: number;
  playerName: string;
  clubShortName: string;
  status: 'signed' | 'declined';
  headline: string;
}

export type SigningWindowAction =
  | { type: 'SET_WIRE_FILTER'; filter: SigningWireFilter }
  | { type: 'SET_SPEED'; speed: 1 | 2 | 4 }
  | { type: 'START_WINDOW' }
  | { type: 'PAUSE_RESUME' }
  | { type: 'ADVANCE_DAY' }
  | { type: 'ENTER_DRAFT_LOTTERY' };

export interface SigningWindowViewModel {
  day: number;
  totalDays: number;
  started: boolean;
  running: boolean;
  complete: boolean;
  speed: 1 | 2 | 4;
  joinedCount: number;
  declinedCount: number;
  activeFilter: SigningWireFilter;
  wireEntries: SigningWireEntry[];
  filteredWire: SigningWireEntry[];
  actions: SigningWindowAction[];
}
