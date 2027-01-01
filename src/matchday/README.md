# Match-day slice (step 1: extraction, no visual change)

`viewModel.js` + `dispatch.js` are extracted verbatim from
`src/adapters/liveMatchday1038.js` (the adapter inside frozen
10.55), with window globals replaced by injected deps
(`resolveClub`, `getState`, `host` bundle/function — the GameHost
shape). `index.js` composes them into the route-`match` surface
(`getViewModel`, `dispatch`, `hostDispatch` with GameHost result
normalisation).

Not yet wired into the playable: the 10.55 patch chain is frozen,
so the game still runs the adapter. Gates:

- `tests/matchday_slice.py` (in `check.sh`): view-model deep-equal
  vs the adapter across 11 synthetic states; dispatch parity
  (engine/GCC8/mutation paths, illegal-action throw, host
  normalisation).
- `tests/differential/ballbyball.py`: ball-by-ball stream vs the
  frozen 10.55 reference, byte-identical across same-seed runs and
  replay-reproducing the golden final state.

Next step (after freeze lifts): build script swapping the adapter
text for these three files at the same script position, screenshot
diff expected identical, then the broadcast redesign on this slice.

## Broadcast renderer (Phase 3 prep)

`broadcast.js`: pure `renderMatchdayBroadcast(vm, extras)` — permanent
scorebug, wicket/boundary/milestone moment (aria-live), batting table,
current partnership only when host supplies the stand (never pair
innings totals), this-over pills, run-worm SVG scaled by over with target
line, speed 1/2/4/8 + surge/bowler/play controls emitting dispatch
`data-action`s, result banner with POTM/ladder impact only when host
supplies them (never invented). No globals, no engine rules.
Gate: `tests/matchday_broadcast.py` (in `check.sh`) — units through
the real view-model + Playwright 320/390/1280 overflow/pageerror/
44px/font-floor. Asset plan measured: 3 PNGs 3,421,868 b64 chars ->
WebP 768px q80 combined 182,068 b64 chars (target <=450,000);
projected HTML raw ~3.27MB vs 6,505,665 (measure on clean build).
