# GCC Build Reconciliation and Handoff

> **Historical document (16 December, build-14 era).** Superseded by the current README and `contracts/integration.md`; kept for provenance only.

Written after testing all the builds side by side on 16 December. Purpose: one clear answer to "which build is the real one", what is wrong with each, and exactly what each team or session should do next.

## 1. The short answer

There are **two separate lines of work** that have drifted apart, and the build described as "unified and up to date" (`global_champions_cricket (6).html`) is **not** safe to use.

- **Line A (the one to keep): `global_champions_cricket-v10-2 (14).html`.** Newest UI work: updated modals, tab guard, fan-project notice, club confirmation flow, visible club floodlight, three-button title screen, invisible saving. It saves and resumes correctly.
- **Line B: `global_champions_cricket (5)` and `(6).html`.** Contains useful new engine work (canonical delivery ledger, save migrations) but sits on an **older UI**, an older save key, and **re-adds the backup and import screens you decided against.**

Verdict: use Line A as the base and bring over only the useful engine parts from Line B, with the fix in section 4 and without the backup and import features.

## 2. What each build is

| Build | Size | What it is |
| --- | --- | --- |
| `v10-2 (14)` | about 5.0 MB | Line A, newest. Modal work from this week. |
| `v10-2 (7)` | about 5.0 MB | Line A, 13 December. Superseded by (14). |
| `gcc (6)` | about 2.3 MB | Line B, called "unified". Older UI plus new engine modules. |
| `gcc (5)` | about 2.3 MB | Line B, before the engine modules were added. |

## 3. What I tested (Chromium, 1440 and 390 px, files and served over HTTP)

| Check | Build (14) | Build (6) |
| --- | --- | --- |
| Resume a career after reload (served over HTTP) | **Works** (returned to the same draft screen) | **Fails.** Lands back on the title screen. Console: `GCC save migration error VERSION_MISSING` then `Invalid GCC save` |
| Resume an older saved career | Works, old save key deleted afterwards | Does nothing visible |
| Title screen | New career, Continue career, How to play | Continue, New career, **Import backup**, How to play |
| Backup, export or import wording in dialogs | None | **Present** (Career Backup panel, Export Backup, import loader, error messages that tell the player to import a file) |
| Save key | `gcc-save-v10` | `gcc_dynasty_v8` (the old key) |
| One-tab guard ("open in another tab") | Present | **Missing** |
| Unofficial fan-project notice | Present | **Missing** |
| Modal work (Trade Desk, Founding Club, Start new career danger dialog, Current save chip) | Present | Missing, older dialogs ("Choose This Club") |
| Club floodlight visible in the page margin | Yes, red tint measured | No tint measured |
| Console errors during play | None | None while playing, errors on resume |

## 4. The release-blocking bug in build (6), and the fix

**Cause.** The app writes its save version as the text `"7.2.0"`. The new migration module reads it with `Number(value)`, which gives `NaN` for that text, so it rejects **every save the app itself writes** with `VERSION_MISSING`. Result: **Continue career cannot work in build (6)**, and a player loses their career on every reload.

**Fix (one line).** Treat a semver text as its major number (7.2.0 means 7) so the existing 7 to 10 migrations run. The patch is `gcc-fix-save-version-semver.patch`.

**Evidence.** With the fix, `detectVersion("7.2.0")` returns 7, genuine bad values ("abc", empty) are still rejected, the bundle's own 33 tests still pass, and two real saves (one written by build 6, one from the older line) both migrate to version 10. Without it, both are rejected.

**Also required:** a test that writes a save with the real writer and resumes it, so the writer and the migrations can never disagree again. The existing 33 tests missed this because they feed the migrations hand-made integer versions.

## 5. Decisions already made (so every session builds the same thing)

1. **No backup, export or import for players.** Saving is invisible and automatic. This removes: the **Import backup** button on the title screen, the **Career Backup** panel, **Export Backup**, the import file loader, and any message telling a player to export or import.
2. **Automatic recovery stays, but silently.** If a save is damaged, restore the last good checkpoint without asking the player to handle files. If nothing can be restored, show one plain message with a single button (Start new career).
3. **Browser storage first, email profile later.** Cloud profile is a future project.
4. **Real names stay, with the fan-project notice.** The club and player data stays in one swappable pack.
5. **Desktop first, phone supported.**

## 6. Things in the Stitch 11 designs that conflict

| Where | Problem | Change |
| --- | --- | --- |
| Screen 01, title | Still has **Import backup** (the file I received contains it) | Remove, leaving three buttons |
| Screen 15, confirmations | Still has **Export Backup** and a line about importing a backup file | Remove the panel and the wording |
| Screen 13, scorecard | Badges say **Authoritative** and **Display only**, which are internal data terms | Use plain player wording such as "Ball-by-ball" and "Summary only", or show nothing for ball-by-ball matches |
| Header | A **Saved** pill is always shown | Suggest: show nothing normally, and a small warning only if saving fails. This matches click-and-play. Owner to confirm. |

## 7. What each team does next

**Engineering (merge).**

1. Take Line A (build 14 source) as the base. Do **not** merge Line B's UI files.
2. Add Line B's engine modules (`canonical-delivery-ledger.cjs`, `save-migrations-v10.cjs`) with the section 4 fix.
3. Do **not** apply the bundle's `Dialogs.jsx` diff as written. It adds the backup panel, the import loader and the recovery messages. Port only the recovery logic, rewritten to be silent.
4. Keep Line A's save key (`gcc-save-v10`) and its cleanup of the old key.
5. Add the tests in section 8.

**Design (Stitch).**

1. Apply section 6.
2. Keep the centred title layout from Stitch 11 only if it matches Line A's current title. Confirm which title layout is intended.
3. Re-export and name the zip with the date so builds and designs can be matched.

**Everyone.** Name every build with a version and date inside the file (for example in the footer or the console), and keep a single "current build" file name. The confusion this week came from builds named only by a number in brackets.

## 8. Checks the merged build must pass

- Create a career, reload, press Continue: returns to the same screen (served over HTTP, not only as a file).
- An older save migrates, the old key is deleted, the career continues.
- A damaged save restores silently or shows one plain message with one button.
- Search the built file for the words Import, Export and Backup in player-facing text: none.
- Tab guard, fan-project notice, injury cover cap, trade review reasons, awards text: all still present (these are in build 14 today).
- Typecheck, stylelint, the unit tests, and the lifecycle and stress tests green on a fixed random seed, then on three further seeds.
- The one failing stress test in the other session (injury replacement sending finals to the team screen) needs a fixed seed so it can be reproduced and fixed, not re-run until it passes.

## 9. Messages you can paste to the other sessions

**To the engineering session:**\
"Base the unified build on the v10-2 (14) source, not on build (6). Port only canonical-delivery-ledger and save-migrations-v10. Apply this fix first: in detectVersion, convert a semver string like 7.2.0 to its major number before the integer check. Do not add any Export Backup, Import backup, Career Backup panel, import file loader, or messages that ask the player to import a file. Recovery must be automatic and silent. Add a test that saves with the real writer and resumes it. Keep the gcc-save-v10 key, the tab guard and the fan-project notice."

**To the design session:**\
"Remove Import backup from screen 01 and the Export Backup panel and import wording from screen 15. Replace the Authoritative and Display only badges with plain wording, or hide them. Show a save status only when saving fails. Confirm the intended title layout against build 14."

## 10. What I could not check

- I do not have the source for build 14 or build 6, only the built files, so I cannot make the merge myself. If you upload both source folders, I can do it and re-run section 8.
- Firefox, Safari and real devices.
- Whether the 5 MB file size of Line A comes from an embedded photo; worth a look, because Line B is 2.3 MB.
