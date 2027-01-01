# Match-day slice spec (GameHost v2)

Baseline: develop `cba251a`, frozen `GCC-Unified-10.55.html`
6,505,665 B, SHA-256
`60c1891b989f02653229e3ddefd53064507b45b40cfc78ff4dd1ae486406dc34`,
gzip-9 3,570,467 B. Verified by stat/sha256sum/gzip on repo files.

## GameHost v2 lifecycle
Existing contract (`contracts/GameHost.ts`, 2,754 B): routes(),
resolveRoute, hasRoute, currentRoute, getViewModel, dispatch
(2 overloads), subscribe. Adapter `src/adapters/gameHost1047.js`
(6,661 B) delegates to GCCRoutes bridge, holds no rules/state.
15 routes: title, chooseClub, signingWindow, offseason, draft,
season, team, match, result, finals, legacy, dossier, scorecard,
trade, dialogs; 6 aliases home/story/leagueDraw/clubs/recruit/dynasty.

V2 adds, non-breaking: `init(deps)`, `mount(route, el)`,
`unmount(route)`, `ready(route) -> Promise`, error boundary:
mount/dispatch throws become `{ok:false,error}` + `error` event,
never blank screen; unmount removes listeners (subscribe
unsubscribe already idempotent). Dispatch context rule preserved:
omitted = live career; supplied must be full {state,GCC,GCC8}.

## Asset replacement
3 oversized base64 PNGs in 10.55 (decoded / base64 chars):
1,462,161/1,949,548 (1024x768), 554,889/739,852 (1104x1104
finalsLogo), 549,349/732,468 (1104x1104). Combined base64
3,421,868 = 52.60% of file. Remaining PNGs are favicons.
Plan: re-encode at display size as WebP (fallback PNG-8),
single-file data URI preserved. Targets: each <=150,000 base64
chars; combined <=450,000; HTML raw <=3,600,000 B; gzip-9
<=2,200,000 B. Measure actual before/after raw+gzip-9; gate is
measured, not estimated.

## Match-day judge checklist -> Playwright assertions
- Permanent scorebug visible 320/390/1280, 0 overflow, >=11px.
- Wicket/boundary/milestone moments: event stream drives banner,
  aria-live polite, reduced-motion disables animation.
- Run worm + partnerships render from view-model, no NaN/undefined.
- Speed controls 1/2/4/8, >=44px targets, keyboard focus visible.
- Result banner + POTM + live ladder impact after completion.
- 0 pageerror/console errors; contrast >=4.5 body, >=7 headers
  (computed styles); Escape closes overlays, focus returns.

## Deterministic fixtures
Seeds alpha/beta/gamma (tests/differential/seeds.json), goldens
byte-identical unless documented root cause. Extend scenario:
finals, offseason/retirements, trades/recruitment, multi-season;
two passes per seed identical; ball-by-ball stream byte-identical
and replay consumer reproduces final state (PR #69: 3,165 events).
