# v10.33 engine ownership

One club resolver, engine-owned XI thresholds, token colour maths.
No save format or game rules changed; frozen 10.26–10.32 byte-identical.

## What changed

- `src/adapters/clubResolver1033.js` — single resolver for Season Hub,
  Matchday/fixtures (`liveMatchday1033.js`) and Playing XI. Identity is the
  stable abbreviation key; engine display-name renames (Blast names) and a
  mutated/unknown abbreviation resolve via canonical name match without
  mutating state or the reference.
- Engine thresholds: `GCC_RATINGS.xiRules()` exposes the engine's existing
  cutoffs (XI 11, keeper keeping ≥65, 5 bowling options, out-of-role fit
  <88, 4 finals qualifiers). Playing XI reads `xiRules` + profile +
  `GCC8.read.xiProblem/emergencyKeeper`; Season Hub readiness uses
  `xiProblem` on the live state (structural count/injury read only for
  synthetic override models in tests). Adapters omit threshold advisories
  when no engine read exists instead of inventing cutoffs; bowling
  options/overs capacity are `null` without an engine profile.
- Match Sheet reads `vm.club.presentation.color` (resolved once), stripe is
  `color-mix` fallback (50% club / on-paper token, ≥3:1 on paper for all
  36 clubs) overridden by the OKLCH clamp. Sheet club vars read
  paper/paper-subtle/on-paper tokens at render time.
- PR #20 carry-overs: crest diagonal overlay 0.08→0.02 alpha (Rajasthan
  Royals black ink over the band ~4.84:1, plain-pink fallback ~4.98:1;
  Match Sheet stripe fallback is a precomputed dark mix, raw pink alone
  is only ~3.67:1 on paper); one neutral club base
  token `--gcc-club-neutral`; `--gcc-club-accent-safe` clamp token for
  stage accents (`--club-accent` had no consumer); sheet type/tracking
  tokenised in `playingXi1033.css`.

## Evidence

`tests/engine_1033.py`: resolver mutation/rename, unmutated state,
hub/XI/live club consistency, xiRules values, presentation colour,
stripe fallback order + rendered contrast, all-club fallback/accent
contrast ≥3:1, Rajasthan diagonal ≥4.5:1, zero page errors.

Screenshots: `01-season-hub.jpg`, `02-playing-xi.jpg`,
`03-playing-xi-320.jpg` (synthetic save, Playwright Chromium).
