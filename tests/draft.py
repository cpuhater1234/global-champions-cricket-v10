import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "draft.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "draftMount.js"
CONTRACT_PATH = ROOT / "contracts" / "DraftRoomViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build107.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

function makeClub(id, name, shortName, isUser = false) {
  return { id, name, shortName, isUser, roster: [] };
}

function makePlayer(id, role = 'BAT', ovr = 78) {
  return { id, name: `Player ${id}`, role, ovr };
}

const clubs = [
  makeClub(1, 'Melbourne Stars', 'MLS', true),
  makeClub(2, 'Sydney Sixers', 'SYS', false),
];
clubs[0].roster = Array.from({ length: 13 }, (_, i) => makePlayer(10 + i, i % 2 === 0 ? 'BAT' : 'BOWL'));
clubs[1].roster = Array.from({ length: 14 }, (_, i) => makePlayer(50 + i, 'AR'));

const pool = [
  makePlayer(201, 'WK', 86),
  makePlayer(202, 'BOWL', 84),
  makePlayer(203, 'AR', 82),
  makePlayer(204, 'BAT', 80),
];

const state = {
  year: 2012,
  userClubId: 1,
  clubs,
  offseason: { phase: 'lottery' },
  draft: {
    stage: 'lottery',
    order: [2, 1],
    picks: [],
    pool: [...pool],
    boardOpen: false,
  },
  draftDrawData: {
    order: [2, 1],
    entries: [
      { clubId: 2, previousStanding: 2, lotteryOddsPct: 60 },
      { clubId: 1, previousStanding: 1, lotteryOddsPct: 40 },
    ],
  },
};

const sandbox = {
  console,
  window: {
    GCC: {
      state,
      startDraftFromLottery() {
        state.draft.stage = 'draft';
        state.draft.mode = 'annual';
        state.offseason.phase = 'draft';
      },
      simNextDraftPick() {
        const picked = state.draft.pool.shift();
        const activeClubId = state.draft.picks.length === 0 ? 2 : 1;
        state.draft.picks.push({ clubId: activeClubId, round: 1, player: picked });
        const club = clubs.find((c) => c.id === activeClubId);
        club.roster.push(picked);
      },
      draftPlayer(playerId) {
        const idx = state.draft.pool.findIndex((p) => p.id === playerId);
        const [picked] = state.draft.pool.splice(idx, 1);
        state.draft.picks.push({ clubId: 1, round: state.draft.picks.length === 1 ? 1 : 2, player: picked });
        clubs[0].roster.push(picked);
      },
      completeAnnualDraft() {
        state.offseason.phase = 'cuts';
      },
    },
    GCC8: {
      dispatch() {},
      render() {},
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[2], 'utf8') + '\n' + fs.readFileSync(process.argv[3], 'utf8'),
  sandbox
);

const { buildDraftRoomViewModel, dispatchDraftRoomAction, mountDraftRoom } = sandbox.window.GCCDraft;

// 1. Lottery mode -> START_DRAFT -> annual vacancy draft
let vm0 = buildDraftRoomViewModel();
assert.strictEqual(vm0.mode, 'lottery');
assert.strictEqual(vm0.canUserPick, false);
assert.strictEqual(vm0.totalPicks, 3, 'Club 2 needs 1 pick, Club 1 needs 2 picks');
assert.strictEqual(vm0.lotteryOrder[0].club.id, 2);
assert.strictEqual(vm0.allocatedPicks.length, 2);

let routedOffseason = false;
const container = { dataset: {} };
const mounted = mountDraftRoom(container, {
  onRouteOffseason() { routedOffseason = true; },
});

mounted.dispatch({ type: 'START_DRAFT' });
let vm1 = mounted.getViewModel();
assert.strictEqual(vm1.mode, 'annual');
assert.strictEqual(vm1.onTheClock.id, 2);
assert.strictEqual(vm1.canUserPick, false);
assert.ok(vm1.actions.some((a) => a.type === 'SIM_TO_USER_PICK'));
assert.throws(() => dispatchDraftRoomAction({ type: 'DRAFT_PLAYER', playerId: 201 }), /Illegal draft action/);

// 2. Toggle draft board & sim AI pick -> user on the clock
mounted.dispatch({ type: 'TOGGLE_DRAFT_BOARD' });
assert.strictEqual(mounted.getViewModel().boardOpen, true);

mounted.dispatch({ type: 'SIM_NEXT_PICK' });
let vm2 = mounted.getViewModel();
assert.strictEqual(vm2.onTheClock.id, 1);
assert.strictEqual(vm2.canUserPick, true);
assert.strictEqual(vm2.recentSelections.length, 1);
assert.strictEqual(vm2.recentSelections[0].player.playerId, 201);

// 3. User drafts remaining 2 vacancies -> completionRoute '@10' -> RETURN_TO_OFFSEASON
mounted.dispatch({ type: 'DRAFT_PLAYER', playerId: 202 });
mounted.dispatch({ type: 'DRAFT_PLAYER', playerId: 203 });
let vmDone = mounted.getViewModel();
assert.strictEqual(vmDone.isComplete, true);
assert.strictEqual(vmDone.completionRoute, '@10');
assert.strictEqual(vmDone.squad.vacanciesRemaining, 0);
assert.ok(vmDone.actions.some((a) => a.type === 'RETURN_TO_OFFSEASON'));

mounted.dispatch({ type: 'RETURN_TO_OFFSEASON' });
assert.strictEqual(routedOffseason, true);
assert.strictEqual(state.offseason.phase, 'cuts');

// 4. Foundation 15-round mode -> completionRoute '@05'
const foundationState = {
  year: 2008,
  seasonNumber: 1,
  userClubId: 1,
  clubs: [makeClub(1, 'Melbourne Stars', 'MLS', true), makeClub(2, 'Sydney Sixers', 'SYS', false)],
  draft: {
    mode: 'foundation',
    isFoundation: true,
    order: [1, 2],
    picks: Array.from({ length: 30 }, (_, i) => ({
      clubId: i % 2 === 0 ? 1 : 2,
      round: Math.floor(i / 2) + 1,
      player: makePlayer(400 + i),
    })),
    pool: [],
  },
};
foundationState.clubs[0].roster = Array.from({ length: 15 }, (_, i) => makePlayer(400 + i * 2));
const fVm = buildDraftRoomViewModel(foundationState);
assert.strictEqual(fVm.mode, 'foundation');
assert.strictEqual(fVm.totalRounds, 15);
assert.strictEqual(fVm.isComplete, true);
assert.strictEqual(fVm.completionRoute, '@05');
assert.ok(fVm.actions.some((a) => a.type === 'ENTER_TEAM_ROOM'));

console.log('ALL_DRAFT_ROOM_RUNTIME_CHECKS_PASSED');
"""


class DraftRoomAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.7 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type DraftRoomMode = 'lottery' | 'foundation' | 'annual';",
            "SIM_TO_USER_PICK",
            "AUTO_PICK_REMAINING",
            "RETURN_TO_OFFSEASON",
            "ENTER_TEAM_ROOM",
            "canUserPick: boolean;",
            "boardOpen: boolean;",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_DRAFT_ROOM_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
