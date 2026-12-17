export interface TitleSaveInfo {
  saved: boolean;
  saveKey: string;
  clubName: string | null;
  seasonLabel: string | null;
  resumeNote: string | null;
  storageBlocked: boolean;
  hasSilentRecoveryCheckpoint: boolean;
}

export type TitleAction =
  | { type: 'CONTINUE_CAREER' }
  | { type: 'NEW_CAREER' }
  | { type: 'OPEN_GUIDE' };

export interface TitleViewModel {
  title: string;
  subtitle: string;
  saveInfo: TitleSaveInfo;
  primaryCta: 'CONTINUE_CAREER' | 'NEW_CAREER';
  continueDisabled: boolean;
  storageWarning: string | null;
  actions: TitleAction[];
}
