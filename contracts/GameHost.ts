/**
 * Phase 6 slice 3: GameHost boundary contract.
 *
 * Screens and tests depend on this host surface instead of window
 * globals. The runtime implementation is
 * src/adapters/gameHost1047.js (window.GCCGameHost), delegating to
 * the route registry bridge; the engine still owns game truth.
 */
export type GameHostRoute = string;

export interface GameAction {
  type: string;
  /** Canonical route or legacy alias; defaults to the current route. */
  route?: GameHostRoute;
  [key: string]: unknown;
}

export interface GameHostDispatchResult {
  ok: boolean;
  error?: string;
  [key: string]: unknown;
}

export type GameHostEvent =
  | { type: 'route'; route: GameHostRoute; previous: GameHostRoute | null }
  | { type: 'action'; route: GameHostRoute | null; action: GameAction; ok: true }
  | { type: 'action'; route: GameHostRoute | null; action: unknown; ok: false };

export type GameHostListener = (event: GameHostEvent) => void;

/** Raw game-state snapshot, as read by getViewModel. */
export type GameHostStateSnapshot = Record<string, unknown>;

/**
 * Complete engine bundle required by dispatch() when `context` is
 * supplied. `state`, `GCC` and `GCC8` must each be a non-null,
 * non-array object (read as properties so inherited members count);
 * GameHost forwards the exact bundle object without copying or
 * stubbing.
 */
export interface GameHostEngineOverride {
  state: GameHostStateSnapshot;
  GCC: Record<string, unknown>;
  GCC8: Record<string, unknown>;
  [key: string]: unknown;
}

export type GameHostDispatchContext = GameHostEngineOverride;

export interface GameHost {
  routes(): GameHostRoute[];
  resolveRoute(route: string): GameHostRoute | null;
  hasRoute(route: string): boolean;
  currentRoute(): GameHostRoute | null;
  /**
   * View-model for a route (default: current route); null if
   * unknown. `state` is a raw snapshot, read directly.
   */
  getViewModel(route?: GameHostRoute, state?: GameHostStateSnapshot): unknown;
  /**
   * Omitting `context` (`undefined`) dispatches against the live
   * career (routing Playing XI actions through live mode while the
   * live team view is active). Supplying `context` requires a full
   * `{state, GCC, GCC8}` bundle where all three are non-null,
   * non-array objects (inherited members count); that exact object
   * is forwarded with no copies or stubs. Anything else is rejected
   * with `{ok: false, error}` and changes nothing.
   */
  dispatch(route: GameHostRoute, action: GameAction, context?: GameHostDispatchContext): GameHostDispatchResult;
  dispatch(action: GameAction, context?: GameHostDispatchContext): GameHostDispatchResult;
  /** Returns an idempotent unsubscribe function. */
  subscribe(listener: GameHostListener): () => void;
}
