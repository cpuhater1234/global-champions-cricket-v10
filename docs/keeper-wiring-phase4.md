# Keeper wiring — Phase 4 (#68)

Source-only wiring on the frozen 10.55 baseline: `src/keeperState.js`
is the one keeper-state model rebuild screens (Playing XI, Team Room,
player dossier) consume. The frozen playable
`releases/playable/GCC-Unified-10.55.html` is not edited, so #68
stays open until the live playable build proves the same matrix.

`keeperSurfaces(input)` returns `{state, pillText, keeperLabel,
rowTag, ariaLiveText, surfaces}` where `surfaces` holds exactly the
10 surfaces enumerated in
`docs/differential-harness/keeper-surfaces-10.55.md`: pill, XI row
tag, Match Sheet rail, Team Room openQ, advisory, balance, legacy
selection brief, player dossier, story fixture, source adapter.
Only `natural` may imply a recognised keeper (bare `WK`, `WK: name`,
`Keeper Covered`); emergency/none/unknown say emergency / none /
unavailable on every surface. `keeping` is a 0–100 rating, always
labelled `WK rating N/100` (or `WK rating unavailable`).

Old saves: `normalizeKeeperInput` accepts legacy
`{xiKeeper, emergency, recognised}` shapes and missing fields.
Missing/non-numeric/out-of-range `keeping` becomes unavailable,
never invented. `recognisedKeeper` is strict-boolean only —
`'false'`, `0`, missing, or contradictory `true` with no keeper
object all resolve to `unknown`, never `none`.

Gate: `tests/keeper_surfaces.py` (wired into `scripts/check.sh`)
asserts the exact 4 states × 10 surfaces = 40-cell matrix,
pillText/keeperLabel per state, old-save normalisation, renderer
escaping, and Playwright visual gates for every state at
320/390/1280 (0 overflow, 0 pageerror/console error, font floor,
44px target, computed contrast, focus, reduced motion).
