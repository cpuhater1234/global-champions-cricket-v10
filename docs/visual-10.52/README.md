# v10.52 stats and leaders

Bolt pass on shared tables (stats/leaders/ladder): paper header text on navy
(was ~2.4:1 slate-on-navy, now >12:1) with cyan header rule, cyan rank
column, semibold names, zebra rows. Toast is tap-through
(`pointer-events:none`; informational only, auto-dismiss and aria-live
unchanged) so it no longer blocks draft controls/dialog footers.
Test: tests/visual_1052.py widths 320/360/390/393/412/430/1280.
Screenshots: my-players/leaders JPGs at each width are generated locally with SAVE_SHOTS=1 and shared as a zip; they are not committed in this folder.
