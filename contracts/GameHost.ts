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
  | { type: 'action'; route: GameHostRoute | null; action: GameAction; ok: boolean };

export type GameHostListener = (event: GameHostEvent) => void;

/** Raw game-state snapshot, as read by getViewModel. */
export type GameHostStateSnapshot = Record<string, unknown>;

/**
 * Engine bundle screen dispatchers accept: the snapshot under
 * `state`, plus optional engine/host/apply hooks. Distinct from a
 * raw snapshot — dispatch() accepts either form and wraps a raw
 * snapshot as `{state: snapshot}` before delegating.
 */
export interface GameHostEngineOverride {
  state?: GameHostStateSnapshot;
  GCC?: unknown;
  GCC8?: unknown;
  [key: string]: unknown;
}

export type GameHostDispatchContext =
  | GameHostStateSnapshot
  | GameHostEngineOverride;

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
   * `context` is a raw snapshot (wrapped as `{state: snapshot}`)
   * or an engine bundle forwarded as-is. Omitting it dispatches
   * against the live career.
   */
  dispatch(route: GameHostRoute, action: GameAction, context?: GameHostDispatchContext): GameHostDispatchResult;
  dispatch(action: GameAction, context?: GameHostDispatchContext): GameHostDispatchResult;
  /** Returns an idempotent unsubscribe function. */
  subscribe(listener: GameHostListener): () => void;
}
