# v10.46 Phase 6 slice 2 + Actions guard

## Trivial PR #34 architecture note — closed

Note: engine qualification snapshot authority over the Season Hub
recommendation left a gap. On inspection the gap was real and wider:

- `finishRegularSeason()` (UI) wrote `state.qualifiedTopFour` from its
  own position comparison; the engine read then trusted that recorded
  value, so the "engine snapshot" was UI-authored.
- Engine `GCC8.read.finalsQualification()` returned
  `Boolean(recorded)` for any non-null recorded value, so a crafted
  save with `qualifiedTopFour: "false"` / `1` / `{}` counted as
  qualified (same truthiness class as the PR #38 `dynastyRetired` P2).
- UI `qualifiedForFinals()` and the Season Hub adapter fallback
  repeated the truthiness read.

Fix (`scripts/build1046.py`, exact-once anchors on 10.45):

- Engine read: recorded decision counts only when
  `typeof recorded === "boolean"`; otherwise fall through to recorded
  regular-season position vs `finalsQualifierCount()`. Unknown
  position returns `null` — no invented decision.
- UI `qualifiedForFinals()` delegates to the engine read first;
  fallback is strict-boolean recorded, then legacy position compare.
- `finishRegularSeason()` deletes any stale snapshot, then records
  the engine decision; position comparison only if the engine
  returns null (position unknown, legacy behaviour preserved).
- Season Hub fallback: strict boolean or `null`.

No save-format change: legitimate saves already store a boolean
(comparison result). Test: `tests/phase6_1046.py` (recorded true/false
win over position; crafted `"false"`/`1`/`{}` decide by position;
finals snapshot precedence; unknown → null; zero page errors).
PR #46 review added live-state checks to the same test: the fixture
career resumes on the Season Hub route (`lastRoute`/`view` `season`,
view-model standings and `qualifiedTopFour` matching the engine),
a crafted live `"false"` snapshot decides by position in engine and
hub model, and replaying round 14 through `finishRegularSeason()`
records a real boolean decision.

## Actions storage guard

Account Actions storage hit 100% of the Free 0.5 GB allowance on
2026-12-28. This repo's verify workflow uploads **no artifacts**
(checked: no `upload-artifact` step), so the blowout cannot come
from this workflow today — likely logs/other repos/account-level
usage, and cleanup/reset is an account action. Guard added so it
stays that way:

- `verify.yml`: concurrency group cancels superseded PR runs
  (pushes never cancelled), saving full ~11-minute verifies.
- `tests/actions_guard.py` in `check.sh` (PR #46 review: parse, don't
  regex): the workflow is parsed as YAML (`pyyaml` pinned in CI) and
  *effective* per-job settings are validated — job permissions /
  concurrency replace workflow-level ones, so effective permissions
  must be exactly `contents: read`, `timeout-minutes` an int in
  1..25, concurrency keyed on PR number/ref cancelling PR runs only,
  and every `upload-artifact` step must carry its own `with` block
  with integer `retention-days` in 1..7. Negative mutations of the
  parsed workflow (write override, missing/oversized timeout,
  cancel-pushes, borrowed/missing/out-of-range retention) are
  asserted to fail.

## Phase 6 remainder

GameHost conversion and monolith split remain. Next safe step is a
read-only GameHost boundary inventory (which globals/adapters the
playable actually consumes) before any conversion; not attempted
here to keep this slice reviewable.
