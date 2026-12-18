type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export type ConfirmationsGuidesDialogType =
  | 'club-confirm'
  | 'release-review'
  | 'final-squad-cut'
  | 'draw-review'
  | 'career-choice'
  | 'trade-review'
  | 'trade-outcome'
  | 'save-recovery'
  | 'handbook'
  | 'squad-balance'
  | 'career-snapshot';

export type HandbookSectionId =
  | 'how-to-play'
  | 'how-it-works'
  | 'breakaway-story'
  | 'stuff-for-nerds';

export interface ClubConfirmationData {
  clubId: number;
  clubName: string;
  shortName: string;
  homeGround: string;
  groundRead: string;
  pitchBands: Array<{ label: string; value: string }>;
  summaryText: string;
}

export interface GenericConfirmationData {
  title: string;
  subtitle: string;
  bodyText: string;
  highlights: string[];
  confirmLabel: string;
  cancelLabel: string;
  tone?: 'default' | 'warning' | 'danger' | 'success';
}

export interface CareerChoiceData {
  savedClubName: string;
  savedSeasonLabel: string;
  savedSummary: string;
  continueLabel: string;
  startFreshLabel: string;
}

export interface SaveRecoveryData {
  title: string;
  reasonText: string;
  recoverySummary: string;
  clubName?: string;
  seasonLabel?: string;
  recoverLabel: string;
  resetLabel: string;
}

export interface HandbookSection {
  id: HandbookSectionId;
  title: string;
  paragraphs: string[];
  attribution?: {
    label: string;
    detail: string;
    url?: string;
  };
}

export interface HandbookData {
  activeSection: HandbookSectionId;
  sections: HandbookSection[];
}

export interface SquadBalanceGroup {
  groupName: string;
  coverageText: string;
  players: Array<{ playerId?: number; name: string; role: string; ovr?: number }>;
}

export interface SquadBalanceData {
  clubName: string;
  coverageSummary: string;
  groups: SquadBalanceGroup[];
}

export interface CareerSnapshotData {
  clubName: string;
  subtitle: string;
  stats: Array<{ label: string; value: string }>;
}

export type ConfirmationsGuidesAction =
  | { type: 'CONFIRM_DIALOG' }
  | { type: 'CANCEL_DIALOG' }
  | { type: 'CLOSE_MODAL' }
  | { type: 'CONTINUE_SAVED_CAREER' }
  | { type: 'START_FRESH_CAREER' }
  | { type: 'RECOVER_SAVE' }
  | { type: 'RESET_SAVE' }
  | { type: 'SELECT_HANDBOOK_SECTION'; section: HandbookSectionId };

export type ConfirmationsGuidesViewModel = Frozen<{
  dialogType: ConfirmationsGuidesDialogType;
  clubConfirm: ClubConfirmationData | null;
  confirmation: GenericConfirmationData | null;
  careerChoice: CareerChoiceData | null;
  saveRecovery: SaveRecoveryData | null;
  handbook: HandbookData | null;
  squadBalance: SquadBalanceData | null;
  careerSnapshot: CareerSnapshotData | null;
  actions: ConfirmationsGuidesAction[];
}>;
