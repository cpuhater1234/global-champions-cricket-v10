# Interaction 10.32

Team Analysis rating palette, button hierarchy tokens, icon audit.
There is **no line-based HTML diff** against 10.31; changes are applied by `scripts/build1032.py` with exact `count == 1` anchors.

## Helmet

Team Analysis already uses `badgeIcon:"stumps"` and `icon:"stumps"` in 10.31.
`build1032.py` removes the dossier helmet beside "Core Ratings" and the illegible batter glyph on the Skills tab (clean text labels), each exact-match count==1.

## Implementation notes

- `playingXi1029.js` does not override `ratingBand` / `ratingTone`; it matches `playingXi1025.js`.
- Shadow DOM: rating tokens are on `:root` and inherit into shadow hosts. No shadow rules use them in v10.32.
- Raw hex: only the token definitions in `shell1032.css` `:root`. Literals carried over in `playingXiSheet1032.js` are exempt. No line-based HTML diff.
- Sheet icons kept: up, down, remove, arrow. Removed: swap, check, shield, bat, ball, gloves, users, pin (no references found in the sheet).
- Helmet beside "Core Ratings" and Skills batter glyph removed in v10.32.
- Tests: `interaction_1032.py` (ticks at 1280px and 320px, focus return, hit targets), `playing_xi_1028.py` and `playing_xi_1030.py` retargeted to 10.32. Run `bash scripts/check.sh`.
- Not verified on screen: draft analysis and squad-list rating chips.

## Scale ticks

Team Analysis and draft analysis bars carry ticks at 65, 80 and 90, drawn above the fill.
Bars are `value / 99` wide (engine meter default `max=99`), so ticks sit at 65/99, 80/99 and 90/99.

## Cyan

Elite uses the same cyan as `--gcc-cyan-500`, which is also the accent (selected nav underline).
Positive form ("In form") on Playing XI uses `--gcc-cyan-300`. No tier colour sits beside it in
v10.32. Revisit this before adding rating colours to Playing XI (v10.34).

## Rating spec

| Tier | Cutoff | Token | Hex |
|------|--------|-------|-----|
| elite | ≥90 | `--gcc-rating-elite` | `#3ec6e0` |
| good | ≥80 | `--gcc-rating-good` | `#8fbd73` |
| fair | ≥65 | `--gcc-rating-fair` | `#c9b896` |
| low | <65 | `--gcc-rating-low` | `#9aadc2` |

Playing XI rating colours (XI Rating and row OVR) are **not** in 10.32; scheduled as **v10.34**.

### Playing XI — no tier colour (checked)

- Sheet row OVR: plain text, uncoloured
- Paper rail `XI Rating` heading: plain text, uncoloured
- `.gxi-rating` class: defined in CSS, never referenced by sheet or adapter
- VM `rating.band` / `rating.tone`: computed, not applied to sheet styles

### Engine dialog badges outside Team Analysis

`ratingTier*` OVR badges also pick up the new palette: player dossier identity, squad/list rows, and draft analysis Overall (shared render case with teamAnalysis).

## Deferred (verbatim)

Existing:

- one club resolver across Season Hub, Matchday and fixtures
- token-based colour maths
- abbreviation mutation handling
- the Match Sheet reading vm.club?.color

PR #20 carry-overs:

1. `color-mix` fallback on the Match Sheet inline club stripe (`playingXiSheet1031.js`; header stripe in `shell1031.css` already has it — confirmed at line 16).
2. Rajasthan Royals diagonal-band ink refinement (4.350:1 over `rgba(12,21,28,0.08)`).
3. Neutral stripe/crest fallback consistency (header clamp `#667d96` vs crest `#3a4f66` — intentional clamp; record as deferred, not a defect).
4. `--club-accent` lightness clamp (stage accent not covered by the header clamp; noted in `docs/shell-10.31/README.md`).
5. `playingXi1029.css` drift cleanup (hardcoded fonts/tracking; `#e8e2d4` vs `--gcc-paper-200` `#e8e2d5`).


## v10.34 (not deferred list)

- Playing XI rating colours (XI Rating and row OVR)
