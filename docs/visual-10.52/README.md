# v10.52 stats and leaders

Bolt pass on shared tables (stats/leaders/ladder): paper header text on navy
(was ~2.4:1 slate-on-navy, now >12:1) with cyan header rule, cyan rank
column, semibold names, zebra rows. Toast is tap-through
(`pointer-events:none`; informational only, auto-dismiss and aria-live
unchanged) so it no longer blocks draft controls/dialog footers.
Test: tests/visual_1052.py widths 320/360/390/393/412/430/1280.

Correction to the 10.52 `no layout widths changed` comment: at <=520px
the table width is `calc(100% - 12px) !important` (leaving a 12px blank
strip inside the card), and at <=360px first-column names are capped at
64px/56px with ellipsis. v10.53 restores full-width fill and keeps that
truncation.

Screenshots: `SAVE_SHOTS=1 python tests/visual_1052.py` generates the
my-players/leaders JPGs locally in this folder at each width; they are not
committed.
