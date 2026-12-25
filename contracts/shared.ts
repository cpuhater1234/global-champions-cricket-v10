// Shared contract primitives: one definition for every view model.
export type FrozenPrimitive = string | number | boolean | bigint | symbol | null | undefined;
export type Frozen<T> = T extends FrozenPrimitive
  ? T
  : T extends ReadonlyArray<infer U>
    ? ReadonlyArray<Frozen<U>>
    : T extends object
      ? { readonly [K in keyof T]: Frozen<T[K]> }
      : T;

export interface ClubRef {
  id: number;
  abbr?: string;
  name: string;
  shortName: string;
  isUser?: boolean;
}
