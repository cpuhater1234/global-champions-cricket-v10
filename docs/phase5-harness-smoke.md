# Phase 5 — extended harness + 14-screen smoke (10.55 frozen)

Baseline `develop` `f9202ee`, frozen
`releases/playable/GCC-Unified-10.55.html` SHA-256
`60c1891b989f02653229e3ddefd53064507b45b40cfc78ff4dd1ae486406dc34`
(verified before/after; goldens untouched).

## Extended differential harness

`tests/differential/extended.js` + `extended.py`, wired into
`scripts/check.sh` after `harness.py`. Beyond round 14: finals
(champion), offseason (market → lottery → annual draft → cuts →
ready, retirements, history), trades/recruitment reads (allowance,
cap, XI trade values — no forced trade, roster stays replayable),
second full season + finals. Injury-invalidated XI mid-season is
repaired (stress-test pattern) before each round.

Gate: two full runs per seed byte-identical canonical JSON, zero
pageerrors, per-phase invariants. Smoke tier: alpha twice. Full tier
(`GCC_DIFF_FULL=1`): alpha + beta twice, seeds must differ.

Measured (playwright 1.55.0): full tier exit 0, 41.3s —
alpha champion1=GT champion2=THU retired=3 sha `ac30e729577c6170`;
beta champion1=SRH champion2=HEA retired=3 sha `6b1a9c2c90f0c881`.
Outcome hash excludes the seed field, so differing hashes prove
the outcomes differ; trade allowance/cap/values must be finite
numbers (booleans rejected).

## 14-screen smoke gate

`tests/smoke14.py`, wired into `scripts/check.sh`. Title, Choose
Club, Signing, Draft Pool, Season Hub, Playing XI, Scorecard,
Dossier, Finals, Live Match, Match Result, Offseason, Trades,
Career Legacy × 320/390/1280 = 42 rows. Real button navigation;
offseason via engine+reload sync; Career Legacy is the game's own
finale (fixture career moved to 2026, then closed). Finals are
finished via simulateFinals + stage-gated advanceFinals with a
hard champion assertion before offseason/finale, so a stalled
stage cannot pass vacuously.

Hard-asserted, all 42 rows: horizontal overflow 0, pageerrors 0,
tap targets ≥44px (min 44, including gradient-background text
buttons whose contrast is unmeasurable), font ≥9px, Escape
closes scorecard, reduced-motion emulated
(`reduced_motion='reduce'`) with the media query asserted
matching on every row, and a focus ring on every row: Tab
(max 6 presses) must reach an interactive element, following
`shadowRoot.activeElement` recursively (Playing XI / Scorecard
focus lives inside a shadow root whose host is a DIV) —
solid/auto outline ≥2px or ring-shaped `0 0 0 Npx` shadow
spread, a decorative shadow does not pass. Reported finding:
the shadow-root buttons on Playing XI at 320/390 show no
ring in the frozen game (printed every run, Phase 6 fix); Tab
reachability is still hard-asserted there, and any other
screen missing a ring fails. Dossier and Trades
rows assert their dialog actually opened (visible `<dialog>`
containing CORE RATINGS / TRADE DESK) before measuring, so a
silent no-render cannot count toward the 14 screens. Reported
findings below print on every default `check.sh` run, not only
under `SMOKE14_REPORT=1`.

Reported findings (not asserted, Phase 6 broadcast rollout):
- Sub-11px labels: 10–10.5px on Title/Choose/Signing/Draft/
  Offseason; one 9px div (`Needs wicketkeeper cover`, Offseason).
- Computed contrast minima read ~1.0–1.15 on layered cards
  (solid-background ratio not meaningful there) with recurring
  2.07/2.41 label pairs; clean screens: Title 8.51, Playing XI
  4.85–6.86, Finals 4.7–6.86, Live 5.79, Result 4.7–5.69.
- Dossier/Trades rows include the underlying page behind
  the modal/overlay.

## Logic score (honest)

Coverage now: draft, XI, 14 rounds ×2 seasons, finals ×2,
offseason/retirements/annual draft, trade reads, ball-by-ball
replay (Phase 1/#69), keeper four-state model (source-only).
Not covered: forced trade execution, live UI-driven match
determinism, 19-season in-check (standalone stress only).
Logic: **7/10** measured-coverage basis, up from unscored.
