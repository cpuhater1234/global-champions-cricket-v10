# v10.31 shell verification evidence

Captured 2026-12-24 with Playwright Chromium on `tests/fixtures/sav.json` (synthetic 2008 season), 1280x900 viewport, reduced motion, full-page screenshots. Before = `releases/playable/GCC-Unified-10.30.html`; After = `releases/playable/GCC-Unified-10.31.html`.

## Before / after screenshots

| Screen | Before (10.30) | After (10.31) |
|---|---|---|
| Season Hub (regular season complete) | ![before: Season Hub (regular season complete)](before/01-season-hub.png) | ![after: Season Hub (regular season complete)](after/01-season-hub.png) |
| Matchday (Round 14 pending) | ![before: Matchday (Round 14 pending)](before/02-matchday.png) | ![after: Matchday (Round 14 pending)](after/02-matchday.png) |
| Playing XI (Match Sheet) | ![before: Playing XI (Match Sheet)](before/03-playing-xi.png) | ![after: Playing XI (Match Sheet)](after/03-playing-xi.png) |
| Ladder | ![before: Ladder](before/04-ladder.png) | ![after: Ladder](after/04-ladder.png) |
| Fixtures | ![before: Fixtures](before/05-fixtures.png) | ![after: Fixtures](after/05-fixtures.png) |
| My XI (Playing XI sheet via nav) | ![before: My XI (Playing XI sheet via nav)](before/06-my-xi.png) | ![after: My XI (Playing XI sheet via nav)](after/06-my-xi.png) |

Notes:

- The Matchday hub was captured from the same synthetic save adjusted in memory to round 13 with the Round 14 result removed, so the next Round 14 fixture is pending. No fixture or save file was modified.
- The header `MY XI` navigation and the `Edit Playing XI` button both open the Playing XI sheet (`#gcc-playing-xi`); the two entries show the same screen through each entry point.
- Screens were driven through real navigation (header nav, Edit Playing XI, season tabs, in-memory pending fixture) and the screenshots are unretouched.

## Header overflow

Measured on all six screens at desktop (1280px), 390px and 320px for both builds. Each cell is document overflow / header self-scroll overflow / header child overhang beyond the viewport, in CSS pixels. At 390px and 320px the nav collapses behind the `Nav` disclosure (0 visible nav buttons).

| Screen | 10.30 1280 | 10.30 390 | 10.30 320 | 10.31 1280 | 10.31 390 | 10.31 320 |
|---|---:|---:|---:|---:|---:|---:|
| season-hub | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| matchday | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| playing-xi | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| ladder | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| fixtures | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| my-xi | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

All 36 combinations (2 builds x 3 widths x 6 screens) reported 0px document overflow, 0px header self-scroll overflow, 0px child overhang beyond the viewport and no page errors. Header heights were 57px (10.30) / 65px (10.31) at 1280px, 109px / 117px at 390px, and 109-121.5px / 117-129.5px at 320px depending on screen.

## All-club contrast sweep

All 36 clubs in `GCC_DATA.clubs`. Ratios use WCAG relative luminance. Header stripe/crest background is `--gcc-surface-raised` `#162338`; paper/Match Sheet stripe background is `--gcc-paper` `#f3efe5`. Non-text stripe target is 3:1; crest initials use the `Wn` ink choice and text target is 4.5:1. Header/paper ratios are the clamped stripe colours as rendered in the built game.

Stripe lightness clamp (CodeRabbit Verify follow-up): stripe colours only — crest colours, `--club` and saved data are untouched. Header stripe is lifted with `oklch(from var(--club) max(l, 0.58) c h)`; Match Sheet stripe is capped with `oklch(from <colour> min(l, 0.60) c h)`. Measured in the built game for all 36 clubs (`tests/shell_1031.py` asserts both stripes are 4px solid and at least 3:1): **all 36 pass on both surfaces**. Lowest header ratio is Sydney Sixers 3.27:1; lowest Match Sheet ratio is Brisbane Heat 3.22:1. Yorkshire header rises 1.06:1 to 3.68:1; Hampshire Hawks Match Sheet rises 1.29:1 to 3.38:1. The stage accent (`--club-accent`) is not covered by this clamp.

| Club | Before | After |
|---|---|---|
| Yorkshire (dark navy header stripe) | ![before: Yorkshire](stripes/before/yorkshire.jpg) | ![after: Yorkshire](stripes/after/yorkshire.jpg) |
| Hampshire Hawks (yellow Match Sheet stripe) | ![before: Hampshire Hawks](stripes/before/hampshire-hawks.jpg) | ![after: Hampshire Hawks](stripes/after/hampshire-hawks.jpg) |

Callouts:

- Crest ink: the dark-ink branch now uses pure black `#000000` and the crest overlays keep the dark-ink branch; Rajasthan Royals `#ea1a85` rises from 4.37:1 to 4.98:1, so all 36 clubs pass the 4.5:1 text target (lowest is Rajasthan Royals at 4.98:1).
- Table ratios below are the clamped stripe ratios; crest ink contrast is unchanged.

| Club | Colour | Header `--gcc-surface-raised` | Paper `--gcc-paper` | Crest ink (`Wn`) | Ink contrast |
|---|---|---:|---:|---|---:|
| Adelaide Strikers (STR) | `#00a1df` | 5.38:1 pass | 3.31:1 pass | `#000000` | 7.16:1 pass |
| Brisbane Heat (HEA) | `#00a6b2` | 5.33:1 pass | 3.22:1 pass | `#000000` | 7.10:1 pass |
| Chennai Super Kings (CSK) | `#f6c700` | 9.83:1 pass | 3.41:1 pass | `#000000` | 13.09:1 pass |
| Delhi Capitals (DC) | `#1d5aa6` | 3.68:1 pass | 5.97:1 pass | `#ffffff` | 6.85:1 pass |
| Derbyshire Falcons (DER) | `#5db4e5` | 6.85:1 pass | 3.35:1 pass | `#000000` | 9.13:1 pass |
| Durham (DUR) | `#173b80` | 3.65:1 pass | 9.27:1 pass | `#ffffff` | 10.64:1 pass |
| Essex (ESS) | `#d5212a` | 3.32:1 pass | 4.48:1 pass | `#ffffff` | 5.15:1 pass |
| Glamorgan (GLA) | `#153e72` | 3.68:1 pass | 9.31:1 pass | `#ffffff` | 10.69:1 pass |
| Gloucestershire (GLO) | `#f2ce22` | 10.23:1 pass | 3.40:1 pass | `#000000` | 13.63:1 pass |
| Gujarat Titans (GT) | `#13294b` | 3.67:1 pass | 12.64:1 pass | `#ffffff` | 14.52:1 pass |
| Hampshire Hawks (HAM) | `#f3d400` | 10.68:1 pass | 3.38:1 pass | `#000000` | 14.23:1 pass |
| Hobart Hurricanes (HUR) | `#5b2e91` | 3.44:1 pass | 8.15:1 pass | `#ffffff` | 9.36:1 pass |
| Kent Spitfires (KEN) | `#a51d42` | 3.36:1 pass | 6.41:1 pass | `#ffffff` | 7.36:1 pass |
| Kolkata Knight Riders (KKR) | `#3d2462` | 3.53:1 pass | 11.24:1 pass | `#ffffff` | 12.91:1 pass |
| Lancashire Lightning (LAN) | `#c8102e` | 3.31:1 pass | 5.12:1 pass | `#ffffff` | 5.88:1 pass |
| Leicestershire Foxes (LEI) | `#166641` | 3.88:1 pass | 6.07:1 pass | `#ffffff` | 6.97:1 pass |
| Lucknow Super Giants (LSG) | `#17468b` | 3.66:1 pass | 8.00:1 pass | `#ffffff` | 9.19:1 pass |
| Melbourne Renegades (REN) | `#d8232a` | 3.30:1 pass | 4.36:1 pass | `#ffffff` | 5.01:1 pass |
| Melbourne Stars (STA) | `#18864b` | 3.91:1 pass | 4.02:1 pass | `#ffffff` | 4.61:1 pass |
| Middlesex (MID) | `#e86ca9` | 5.37:1 pass | 3.76:1 pass | `#000000` | 7.15:1 pass |
| Mumbai Indians (MI) | `#004ba0` | 3.63:1 pass | 7.27:1 pass | `#ffffff` | 8.35:1 pass |
| Northamptonshire Steelbacks (NOR) | `#731c36` | 3.44:1 pass | 9.39:1 pass | `#ffffff` | 10.78:1 pass |
| Notts Outlaws (NOT) | `#0d6b45` | 3.89:1 pass | 5.70:1 pass | `#ffffff` | 6.55:1 pass |
| Perth Scorchers (SCO) | `#f36c21` | 5.24:1 pass | 3.70:1 pass | `#000000` | 6.98:1 pass |
| Punjab Kings (PBKS) | `#d71920` | 3.29:1 pass | 4.52:1 pass | `#ffffff` | 5.19:1 pass |
| Rajasthan Royals (RR) | `#ea1a85` | 3.74:1 pass | 3.92:1 pass | `#000000` | 4.98:1 pass |
| Royal Challengers Bengaluru (RCB) | `#d71920` | 3.29:1 pass | 4.52:1 pass | `#ffffff` | 5.19:1 pass |
| Somerset (SOM) | `#111111` | 3.67:1 pass | 16.45:1 pass | `#ffffff` | 18.88:1 pass |
| Sunrisers Hyderabad (SRH) | `#f26522` | 5.00:1 pass | 3.71:1 pass | `#000000` | 6.66:1 pass |
| Surrey (SUR) | `#9adfe7` | 10.58:1 pass | 3.35:1 pass | `#000000` | 14.08:1 pass |
| Sussex Sharks (SUS) | `#133e70` | 3.67:1 pass | 9.38:1 pass | `#ffffff` | 10.77:1 pass |
| Sydney Sixers (SIX) | `#d81e5b` | 3.27:1 pass | 4.30:1 pass | `#ffffff` | 4.93:1 pass |
| Sydney Thunder (THU) | `#80bf3f` | 7.09:1 pass | 3.24:1 pass | `#000000` | 9.44:1 pass |
| Warwickshire Bears (WAR) | `#171c25` | 3.69:1 pass | 14.88:1 pass | `#ffffff` | 17.08:1 pass |
| Worcestershire Rapids (WOR) | `#288fc3` | 4.36:1 pass | 3.36:1 pass | `#000000` | 5.81:1 pass |
| Yorkshire (YOR) | `#102846` | 3.68:1 pass | 12.93:1 pass | `#ffffff` | 14.85:1 pass |

## CI

See PR #20 checks for the head commit that adds this evidence directory. The code commit under test is `e742005`; local `bash scripts/check.sh` exited 0.
