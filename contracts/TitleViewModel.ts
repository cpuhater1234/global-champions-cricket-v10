type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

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

export type TitleViewModel = Frozen<{
  title: string;
  subtitle: string;
  saveInfo: TitleSaveInfo;
  primaryCta: 'CONTINUE_CAREER' | 'NEW_CAREER';
  continueDisabled: boolean;
  storageWarning: string | null;
  actions: TitleAction[];
}>;
