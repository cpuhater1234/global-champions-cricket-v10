type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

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

export type SigningWindowViewModel = Frozen<{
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
}>;
