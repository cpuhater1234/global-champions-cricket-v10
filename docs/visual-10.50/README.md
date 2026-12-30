# v10.50 before/after visuals

Base: `releases/playable/GCC-Unified-10.49.html` (before).
New build: `releases/playable/GCC-Unified-10.50.html` (after), which injects
`src/styles/shell1050.css` before `</head>`.

All screenshots are 844px tall and were captured by `tests/visual_1050.py`
with `SAVE_SHOTS=1` (`SHOT_PREFIX=before` / `after`; the before pass used
`GCC_FILE=releases/playable/GCC-Unified-10.49.html`). Phone widths are
`320`, `360`, `390`, `393`, `412`, and `430`; the 1280px desktop layout is
checked by the test and intentionally has no screenshot pair because the
v10.50 CSS is confined to `@media (max-width: 520px)`.

## Pairs

Each scene has `*-before-<width>x844.png` and `*-after-<width>x844.png`:

- **`ladder-*`** — League Ladder. Before: table content overflows the
  `<table>` clipping box and columns are cut off at the right (at 320px
  `scrollWidth 333 > clientWidth 260`; the PTS cell sits at x 333–363 while
  the table box ends at x 290). After: 11px table text, tighter side padding,
  wrapping headers and `min-width: 0` on the first column keep all visible
  columns inside the table box (`scrollWidth == clientWidth`) with no columns
  hidden. The 104px first-column `min-width` rule came from
  `src/styles/shell1042.css`; the computed value at 320px is now `0px`.
  NRR is hidden below 641px by the existing `_hideNarrow_` rule and is only
  visible at 1280px, so there is no phone NRR change.
- **`stats-*`** — Stats / My Players. Before: PTS-adjacent numeric columns
  (ECON on the first table, BEST BOWLING columns on the second) overflow the
  table clipping box at phone widths. After: all columns fit inside the
  table box (`scrollWidth == clientWidth`) and player names wrap at spaces
  and hyphens. No mid-word breaks were measured at 320px.
- **`draft-pool-*`** — Draft Room / Draft Pool after skipping to the user's
  pick. Before: `_name_1ykhy_41` uses `white-space: nowrap`, `overflow:
  hidden`, and `text-overflow: ellipsis`, so long names truncate (at 320px
  53 of 168 names measured `scrollWidth > clientWidth` with an active
  ellipsis). After: names wrap at spaces and hyphens (`text-overflow: clip`,
  `overflow: visible`, no `overflow-wrap: anywhere` needed) so every name
  satisfies `scrollWidth <= clientWidth` with no active ellipsis. The last row
  remains fully inside the pool scroll container after scrolling to the
  bottom at every width. At 1280px the desktop name style is unchanged
  (computed `text-overflow: ellipsis` remains, with no clipping).

## Verification

`tests/visual_1050.py` runs the width matrix
`(320, 360, 390, 393, 412, 430, 1280)` and:

- asserts at `scrollLeft 0` that `table.scrollWidth <= table.clientWidth` and
  every visible cell sits inside the `<table>` bounds (the `<table>` is the
  clipping container at ≤520px via `shell1042.css`);
- asserts PTS/NRR/ECON header and data cells satisfy
  `scrollWidth <= clientWidth`; NRR is reported as visible only at `[1280]`
  (10 NRR cells checked) and there is no phone NRR claim;
- asserts the computed `min-width` of the first `th` and `td` at 320px is
  `0px`;
- requires Draft Pool names to satisfy both `scrollWidth <= clientWidth` and
  no active ellipsis (plus no computed ellipsis below 520px), and reports
  mid-word breaks at 320px (none);
- asserts the last Draft Pool row's bounding box is inside the scroll
  container after scrolling to the bottom;
- asserts `document.documentElement.scrollWidth <= window.innerWidth` at every
  width;
- asserts Playing XI shadow-root `.gxi-th` labels stay `10px` (baseline
  recorded from 10.49; the shell 11px floor is not applied to the shadow
  root).

The test fails on 10.49 (overflowing ladder/stats tables, 104px first-column
min-width, truncated/ellipsis Draft Pool names) and passes on 10.50.
