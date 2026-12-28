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

export interface GameHost {
  routes(): GameHostRoute[];
  resolveRoute(route: string): GameHostRoute | null;
  hasRoute(route: string): boolean;
  currentRoute(): GameHostRoute | null;
  /** View-model for a route (default: current route); null if unknown. */
  getViewModel(route?: GameHostRoute, state?: unknown): unknown;
  dispatch(route: GameHostRoute, action: GameAction, state?: unknown): GameHostDispatchResult;
  dispatch(action: GameAction, state?: unknown): GameHostDispatchResult;
  /** Returns an idempotent unsubscribe function. */
  subscribe(listener: GameHostListener): () => void;
}
