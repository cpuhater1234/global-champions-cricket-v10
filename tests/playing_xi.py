import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "playingXi.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "playingXiMount.js"
CONTRACT_PATH = ROOT / "contracts" / "PlayingXIViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build108.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

function makePlayer(id, role = 'BAT', ovr = 80, extra = {}) {
  return {
    id,
    name: `Player ${id}`,
    role,
    ovr,
    battingScore: role === 'BOWL' ? 40 : ovr,
    bowlingScore: role === 'BOWL' || role === 'AR' ? ovr : 30,
    keeping: role === 'WK' ? 75 : 20,
    ...extra,
  };
}

const roster = [
  ...Array.from({ length: 11 }, (_, i) =>
    makePlayer(i + 1, i === 0 ? 'WK' : i < 6 ? 'BAT' : i < 8 ? 'AR' : 'BOWL', 80 + (i % 4))
  ),
  makePlayer(12, 'BAT', 76),
  makePlayer(13, 'BOWL', 75),
  makePlayer(14, 'AR', 74, { injuryStatus: 'OUT', injuryLabel: 'Hamstring (2 rounds)' }),
  makePlayer(15, 'WK', 72),
];

const state = {
  year: 2012,
  userRoster: roster,
  playingXIIds: roster.slice(0, 11).map((p) => p.id),
  schedule: [{ round: 4, homeAway: 'HOME', opponentName: 'Sydney Sixers', opponentShortName: 'SYS', ground: 'MCG', pitchTrait: 'Bouncy', weather: 'Clear', played: false }],
  finals: { stage: 'sf' },
  teamReturn: '@09',
  teamRoom: {},
};

// Inject an injured OUT player into the XI to test hard-block injury-replacement flow
roster[2].injuryStatus = 'OUT';

const sandbox = {
  console,
  window: {
    GCC: {
      state,
      autoXI() { state.playingXIIds = roster.filter((p) => p.injuryStatus !== 'OUT').slice(0, 11).map((p) => p.id); },
      confirmPlayingXI() {},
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

const { buildPlayingXIViewModel, dispatchPlayingXIAction, mountPlayingXI } = sandbox.window.GCCPlayingXI;

// 1. Injury-replacement hard block + @09 return route
let vm0 = buildPlayingXIViewModel();
assert.strictEqual(vm0.context, 'injury-replacement');
assert.strictEqual(vm0.returnRoute, '@09');
assert.strictEqual(vm0.eligibility.injuredOutInXI, 1);
assert.strictEqual(vm0.eligibility.canConfirm, false);
assert.throws(() => dispatchPlayingXIAction({ type: 'CONFIRM_PLAYING_XI' }), /Illegal Playing XI action/);

// Injured bench player (#14) must be disabled
const bench14 = vm0.bench.find((b) => b.playerId === 14);
assert.strictEqual(bench14.injured, true);
assert.strictEqual(bench14.canSwap, false);

// 2. Two-step BEGIN_SWAP -> CANCEL_SWAP -> BEGIN_SWAP -> REPLACE_XI
let returnedRoute = null;
const container = { dataset: {} };
const mounted = mountPlayingXI(container, {
  onReturn(route) { returnedRoute = route; },
});

mounted.dispatch({ type: 'BEGIN_SWAP', playerId: 12 });
assert.strictEqual(mounted.getViewModel().pendingSwapIn.playerId, 12);
assert.ok(mounted.getViewModel().xi.every((p) => p.isSwapOutTarget));

mounted.dispatch({ type: 'CANCEL_SWAP' });
assert.strictEqual(mounted.getViewModel().pendingSwapIn, null);

mounted.dispatch({ type: 'BEGIN_SWAP', playerId: 12 });
mounted.dispatch({ type: 'REPLACE_XI', outPlayerId: 3, inPlayerId: 12 });
let vm1 = mounted.getViewModel();
assert.strictEqual(vm1.eligibility.injuredOutInXI, 0);
assert.strictEqual(vm1.eligibility.canConfirm, true);

// 3. Batting slot move up
mounted.dispatch({ type: 'MOVE_BATTING_SLOT', playerId: 12, direction: 'up' });
assert.strictEqual(mounted.getViewModel().xi[1].playerId, 12);

// 4. Confirm routes back to @09
mounted.dispatch({ type: 'CONFIRM_PLAYING_XI' });
assert.strictEqual(returnedRoute, '@09');

// 5. Advisory warning (no keeper, <5 bowlers) does NOT block confirmation
const advisoryState = {
  year: 2008,
  userRoster: Array.from({ length: 11 }, (_, i) => makePlayer(50 + i, 'BAT', 79)),
  playingXIIds: Array.from({ length: 11 }, (_, i) => 50 + i),
};
const advVm = buildPlayingXIViewModel(advisoryState);
assert.strictEqual(advVm.context, 'pre-season');
assert.strictEqual(advVm.returnRoute, '@06');
assert.strictEqual(advVm.eligibility.canConfirm, true, 'Advisory warnings must not block confirm');
assert.strictEqual(advVm.pitchRail.recognisedKeeper, false);
assert.ok(advVm.pitchRail.advisoryWarnings.length >= 2);

console.log('ALL_PLAYING_XI_RUNTIME_CHECKS_PASSED');
"""


class PlayingXIAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.8 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type PlayingXIContext = 'pre-season' | 'mid-season' | 'injury-replacement';",
            "BEGIN_SWAP",
            "CANCEL_SWAP",
            "REPLACE_XI",
            "MOVE_BATTING_SLOT",
            "OPEN_TEAM_ANALYSIS",
            "CONFIRM_PLAYING_XI",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_PLAYING_XI_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
