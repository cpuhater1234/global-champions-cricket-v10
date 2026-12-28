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
- `finishRegularSeason()` deletes any stale snapshot (both
  `state.qualifiedTopFour` and `state.finals.qualifiedTopFour`),
  then records the engine decision; position comparison only if
  the engine returns null (position unknown, legacy behaviour
  preserved). Stale-boolean replays in both directions are
  asserted live: stale false finishing 1st records true; stale
  true in both snapshot places finishing 6th records false.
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

CodeRabbit Verify (PR #46) then found a real bug in the same flow:
an excluded club clicking "Season Review" was shown the Finals
Bracket first. Reproduced live (fixture club forced to 6th, hub
`primaryRoute` `@10` / label `Season Review`, click landed on view
`finals`). Root cause: the Dynasty `proceedPostSeason` wrapper
resolved the CPU finals offscreen and then `specialGo('finals')`
for non-qualifiers. Fix in `build1046.py`: resolve the CPU finals
(champion/archive still known) and open the Season Review directly.
`tests/phase6_1046.py` now asserts the excluded click lands on
view/route `review`, finals stage `done` with a champion, review
copy present and no "Finals Bracket" heading.

PR #46 final findings then caught the mirror case: that wrapper
keyed off `regularSeasonPosition > 4`, so a restored engine
decision of qualified=true at 6th -- hub adapter label "Enter
Finals" (@09) -- was routed to Season Review and archived, and
the matchday hub view-model / season-complete banner / review
title / campaign race label all derived qualification from
position <= 4 ("Eliminated" / "Season Review"). Routing and all
those displays now read `GCC8.read.finalsQualification()`; the
live test asserts restored qualified=true at 6th shows FINALS
QUALIFIED / Enter Finals, the click enters the Finals (stage
`ready`, view/route `finals`) and no archive/history change
runs. The Greptile supplied-state-only thread is stale against
these live checks.

Greptile then raised a P1 on the same path: bracket seeding took
the first four standings rows, so that recorded qualifier at 6th
entered a Finals Bracket excluding the user club (`finals.top`
without them, seed 0, no semi-final), and a recorded
qualified=false inside the top four would still have played the
CPU finals. `finalsBracketTop()` in `build1046.py` now seeds both
`prepareFinals()` and `resolveCpuFinalsOffscreen()` honouring the
recorded engine decision: a qualifier outside the top four takes
the 4th seed (ladder 4th displaced), a non-qualifier inside it is
removed with the next club promoted as 4th seed, and no recorded
decision keeps the plain top four. The live test asserts
`finals.top` includes the user club at seed 4 in the restored
case and excludes it (5th promoted) in the symmetric excluded
case.

CodeRabbit minors on the same path, fixed in the same build:
`archiveSeason()` `finalsApp`, the season-review outcome/mood/
title and `userFinalsMatchPending()` still derived finals
appearance from position <= 4, so a recorded qualifier at 6th
archived as no-finals and a recorded non-qualifier in the top
four as a finals appearance; they now read the engine decision
(position only as fallback), asserted live (recorded
non-qualifier finishing 1st archives `finals: false`). Finals
copy called the bracket seed the finishing position ("You
finished 4th" for a 6th-place qualifier seeded 4th, seed 0
"0th" for a non-qualifier); `renderFinals()` now says "seeded"
for qualifiers and the real regular-season position for
non-qualifiers, and `finalsSeasonContext()` describes seeds as
seeds. A round-14 Power Surge re-simulation refreshed
`regularSeasonPosition` but left the recorded qualification
snapshot stale; `resimulatePowerSurge()` now clears both
snapshots and re-records the engine decision, asserted live
with stale false in both places.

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
  permissions/concurrency are validated at *both* scopes --
  workflow-level and job-level. Job permissions replace workflow
  permissions wholesale, while workflow and job concurrency
  controls both apply independently (neither replaces the other),
  so validating only one scope would let a bad block hide behind
  a good block at the other scope. Permissions wherever
  declared must be exactly `contents: read`, `timeout-minutes` an
  int in 1..25, concurrency group exactly the whitelisted template
  `verify-${{ github.event.pull_request.number || github.ref }}`
  (a `github.run_id`/`run_attempt` group is unique per run and
  would silently defeat cancellation) cancelling PR runs only, and
  every `upload-artifact` step must carry its own `with` block with
  integer `retention-days` in 1..7. Expression layouts are
  normalised before comparison (whitespace, either
  side of the `github.event_name == 'pull_request'` comparison,
  redundant parentheses); boolean cancel values, double-quoted
  expression strings (GitHub rejects them; no quote conversion),
  the concurrency string shorthand and `!= 'push'` are rejected.
  The job-level group must use the distinct `verify-job-...`
  template: identical workflow/job groups share one namespace
  and deadlock-cancel the job, so that fixture is negative and
  a distinct job group is the positive case. Guard self-tests
  run against a controlled synthetic fixture workflow (positive
  layouts and negative mutations: write override, masked bad
  blocks, missing/oversized timeout, cancel-pushes,
  double-quoted cancel expressions, identical workflow/job
  groups, non-whitelisted group at either scope,
  borrowed/missing/out-of-range retention), then the real workflow is validated
  as-is. README local setup pins `pyyaml==6.0.2` alongside
  Playwright, matching CI.

## Phase 6 remainder

GameHost conversion and monolith split remain. Next safe step is a
read-only GameHost boundary inventory (which globals/adapters the
playable actually consumes) before any conversion; not attempted
here to keep this slice reviewable.
