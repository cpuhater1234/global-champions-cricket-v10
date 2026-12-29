# v10.47 Phase 6 slice 3: GameHost boundary

## Boundary inventory (10.46 playable, measured)

The playable is one ~6.49 MB HTML file (22 inline scripts, 21 inline
styles). Window globals actually consumed, by reference count:

| Global | Refs | Role |
| --- | ---: | --- |
| `GCC8` | 121 | Legacy host/engine: render, dispatch, `read.*`, ui state |
| `GCC` | 51 | Legacy app/state namespace |
| `GCCV9` | 38 | Legacy runtime |
| `GCC_RATINGS` | 17 | Engine ratings/rules (`xiRules`, workload) |
| `GCCPlayingXI` | 15 | Route module: team |
| `GCCScorecards` | 13 | Legacy scorecard fallback |
| `GCCClubResolver` | 12 | Club identity resolution |
| `GCCDraft` / `GCCSeasonHub` | 11 / 10 | Route modules: draft / season |
| `GCCOffseason`, `GCCLiveMatchday`, `GCCMatchResult`, `GCCCareerFinale`, `GCCPlayerDossier`, `GCCFullScorecardAdapter`, `GCCTradePreMatch`, `GCCConfirmationsGuides` | 9 each | Route modules |
| `GCCRoutes` + `GCC_ROUTE_REGISTRY` | 11 + 4 | Slice 1 registry bridge (15 routes, 6 aliases) |
| `GCC8_*` engine modules | 3-11 each | Delivery, ledger, save codec (`GCC8_SAVE_CODEC`), scouting, media, etc. |
| `GCCFinals`, `GCCEarlyScreens` | 4 each | Route modules: finals / title+chooseClub+signingWindow |

Screens still reach these globals directly; that is the conversion
debt. The registry already names every route module, so the host
boundary can delegate without touching any screen.

## First safe extraction

`src/adapters/gameHost1047.js` adds one frozen, pinned
`window.GCCGameHost` (contract: `contracts/GameHost.ts`, typechecked
in `check.sh`):

- `routes()` / `resolveRoute()` / `hasRoute()` / `currentRoute()`
- `getViewModel(route?, state?)` — null for unknown routes;
  `state` is a raw snapshot, read directly
- `dispatch(route, action, context?)` or `dispatch(action, context?)`
  with `action.route` defaulting to the current route. Omitting
  `context` (`undefined`) dispatches against the live career (and
  routes Playing XI actions through `dispatchLive` while the live
  `team` view is active so commands like `CANCEL_SWAP` update
  `state.pendingSwapIn`). Supplying `context` requires a non-array
  object whose `state`, `GCC` and `GCC8` properties are each
  non-null, non-array objects (inherited members count); that exact
  object is forwarded with no copies or stubs. Anything else
  (`null`, `{}`, arrays, raw snapshots, partial bundles) returns
  `{ok:false, error}` and changes nothing. Invalid actions,
  unknown routes, a missing bridge, throwing dispatchers and
  `false`/`undefined`/`{ok:false}` dispatcher results all return
  `{ok:false, error}` (existing error messages preserved) and emit a
  failed `action` event (`action: unknown` when `ok: false`) instead
  of throwing
- `subscribe(listener)` — `route` events observed from
  `GCC8.render`/`GCC8.dispatch` after the slice-1 bridge syncs
  (wrap order enforced via the bridge flags), `action` events for
  host dispatches; idempotent unsubscribe; listener faults isolated

No game rules, state, save format or screen behaviour change. The
engine still owns truth; GameHost holds no state beyond listeners.

Test: `tests/phase6_1047.py` — frozen/pinned host, 15 routes, alias
resolution, prototype-route rejection, unknown/invalid dispatch
shapes, object-form engine-bundle forwarding to a fake engine
(live route untouched), inherited bundle members and hook `this`
receiver preservation, rejection of `null`, `{}`, arrays, raw
snapshots and partial bundles (`state`/`GCC`/`GCC8` null or
undefined), live Playing XI `CANCEL_SWAP` clearing `pendingSwapIn`
with omitted context, throwing/false/undefined/`{ok:false}`
dispatcher normalisation, bridge-unavailable rejection, one action
event per dispatch, real button navigation emitting a `chooseClub`
route event with no manual sync, unsubscribe, zero page errors.

## Remainder

Convert screens one at a time onto GameHost (season hub first, per
`contracts/integration.md`), then monolith split. Tom's offseason
playtest and promotion to `main` remain owner gates; PR #37 parked.
