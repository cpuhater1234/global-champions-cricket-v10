# v10.48 — Bolt visual pass

Base: `develop` (`a252982`, v10.47 GameHost boundary).
Frozen fence respected: `src/styles/shell1044.css`, `src/styles/tokens.css`, and all `10.4–10.47` playable builds and checksums are unchanged.

## Changes

- **Choose Club home-ground blurb (`src/styles/shell1048.css`):** Scoped `aside[class*=_franchiseDetail_] p[class*=_muted_]` to `var(--gcc-on-paper-muted)` (1.81:1 → **6.26:1** on `#f3efe5`). Dark `_franchiseCard_` (`#121f29`) and `_franchiseHead_` (`#0c151c`) muted text stays untouched at **8.07:1+**.
- **Signing Window `DECLINED` count (`src/styles/shell1048.css` + `scripts/build1048.py`):** Added `--gcc-alert-on-paper: #9e331f` in `shell1048.css :root` and rewrote the single inline `style="color: var(--burnt)"` to `var(--gcc-alert-on-paper)` (2.73:1 → **6.21:1** on `#f3efe5`, no `!important`).
- **Draft Room `0/15` Squad Balance badge (`scripts/build1048.py`):** Sets `"--club-ink": Wn(b.colour || b.c || "#e7a842")` on the `[d,"/15"]` badge only so both light and dark club colors pass AA without overriding crests that already call `Wn()`.
- **Draft Room hit targets (`src/styles/shell1048.css`):** Sets `min-height: 44px` on `button[class*=_inspectBtn_]` across all viewports (was `<=768px` only).
- **Explicit 11px shell floor (`src/styles/shell1048.css`):** Sets `font-size: 11px` on `div[class*=_careerStatus_]`, `span[class*=_mastheadSub_]`, `span[class*=_traitPill_]`, `span[class*=_condBand_]`, `span[class*=_statBoxLabel_]`, and `span[class*=_coverageLabel_]`. Playing XI shadow-root 10px meta is untouched.
- **Fixture `Scorecard` alignment (`src/styles/shell1048.css`):** Right-aligns `[class*=_listItem_] > button[class*=_btn_]` into one column at 320/390/1280.
- **Playing XI (`scripts/build1048.py`):**
  - Keeps the locked `10.41` `X.read.xiAdvisory()` (`Emergency XI advisory: ... The match can proceed.`) verbatim on the XI rail, preserving the engine's exact `opts < minBowlingOptions || cover < 20` condition.
  - Skips pushing the redundant adapter keeper sentence when `engineAdvisory` already mentions a keeper.
  - Restores the `Next match` callout using `GCC8.nextCommitment()`.
  - Removes the literal ` +` suffix from the Match Sheet `KEEPER` row.

## Screenshots

1280×900 and 320×700 captures of Title, Choose Club, Signing Window, Draft Room, Fixtures, and Playing XI are saved in `docs/visual-10.48/`.

## Carry-over note

PR #37 (`feat/v10.43-audit-remainders`) was closed unmerged; its `Scorecard` alignment, single keeper advisory (with locked `10.41` `xiAdvisory()` kept verbatim), and restored `Next match` callout are reimplemented here. Recorded in `docs/master-gate-10.45/findings-ledger.md`.
