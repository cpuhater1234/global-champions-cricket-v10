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
