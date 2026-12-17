import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "liveMatchday.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "liveMatchdayMount.js"
CONTRACT_PATH = ROOT / "contracts" / "LiveMatchdayViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1010.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  year: 2012,
  userClubId: 1,
  liveMatch: {
    round: 3,
    venue: 'MCG',
    pitchTrait: 'True Bounce',
    weather: 'Clear',
    inningsNumber: 2,
    firstInningsRuns: 174,
    firstInningsSummary: 'SYS 174/6 (20.0)',
    battingTeam: { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true },
    bowlingTeam: { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false },
    runs: 82,
    wickets: 2,
    balls: 54, // Over 9.0 -> pre-Over-11 Power Surge reserve
    maxOvers: 20,
    simSpeed: 1,
    strikers: [
      { playerId: 11, name: 'A. Finch', runs: 44, balls: 28, fours: 4, sixes: 2, onStrike: true },
      { playerId: 12, name: 'G. Maxwell', runs: 22, balls: 14, fours: 2, sixes: 1, onStrike: false },
    ],
    currentBowler: { playerId: 51, name: 'S. Abbott', balls: 12, maidens: 0, runs: 18, wickets: 1 },
    thisOver: [
      { ballInOver: 1, label: '1', runs: 1 },
      { ballInOver: 2, label: '4', runs: 4, isBoundary: true },
    ],
    runWorm: [
      { over: 1, firstInningsRuns: 8, secondInningsRuns: 9, inPowerplay: true },
      { over: 9, firstInningsRuns: 76, secondInningsRuns: 82, inPowerplay: false },
    ],
    events: [
      { id: 'e1', overBall: '8.6', bowlerName: 'S. Abbott', batterName: 'A. Finch', outcomeLabel: '4', text: 'Cracked through cover for four', isBoundary: true },
    ],
  },
};

const dispatches = [];
const sandbox = {
  console,
  window: {
    GCC: {
      state,
      activatePowerSurge() {
        state.liveMatch.surgeActive = true;
        state.liveMatch.surgeStartOver = 10;
        state.liveMatch.surgeEndOver = 12;
      },
      playNextBall() {
        state.liveMatch.balls += 1;
        state.liveMatch.runs += 6;
      },
      simMatch() {
        state.liveMatch.completed = true;
        state.liveMatch.resultHeadline = 'Melbourne Stars won by 6 wickets';
      },
    },
    GCC8: {
      dispatch(name, args) { dispatches.push([name, args]); },
      render() {},
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[1], 'utf8') + '\n' + fs.readFileSync(process.argv[2], 'utf8'),
  sandbox
);

const { buildLiveMatchdayViewModel, dispatchLiveMatchdayAction, mountLiveMatchday } = sandbox.window.GCCLiveMatchday;

// 1. Over 9.0 -> Power Surge visible as reserve ("Available from Over 11"), target preserved
let vm0 = buildLiveMatchdayViewModel();
assert.strictEqual(vm0.stage, 'second-innings');
assert.strictEqual(vm0.target, 175);
assert.strictEqual(vm0.runsNeeded, 93);
assert.strictEqual(vm0.powerplay.canActivateSurge, false);
assert.strictEqual(vm0.powerplay.reserveMessage, 'Available from Over 11');
assert.throws(() => dispatchLiveMatchdayAction({ type: 'ACTIVATE_POWER_SURGE' }), /Illegal Live Matchday action/);

// 2. Advance to Over 10.0 (11th over) -> ACTIVATE_POWER_SURGE unlocks
state.liveMatch.balls = 60;
let vm1 = buildLiveMatchdayViewModel();
assert.strictEqual(vm1.powerplay.status, 'surge-available');
assert.strictEqual(vm1.powerplay.canActivateSurge, true);

let resultMatchId = null;
const container = { dataset: {} };
const mounted = mountLiveMatchday(container, {
  onViewResult(id) { resultMatchId = id; },
});

mounted.dispatch({ type: 'ACTIVATE_POWER_SURGE' });
assert.strictEqual(mounted.getViewModel().powerplay.status, 'surge-active');

// 3. Bowling change gate when user is bowling at over break
state.liveMatch.battingTeam = { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false };
state.liveMatch.bowlingTeam = { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true };
state.liveMatch.currentBowler = null;
state.liveMatch.lastBowlerId = 21;
state.liveMatch.bowlerOptions = [
  { playerId: 21, name: 'A. Zampa', balls: 12, runs: 14, wickets: 1 },
  { playerId: 22, name: 'H. Rauf', balls: 12, runs: 16, wickets: 0 },
];
let vmBowl = mounted.getViewModel();
assert.strictEqual(vmBowl.pendingBowlerSelection, true);
assert.throws(() => dispatchLiveMatchdayAction({ type: 'PLAY_NEXT_BALL' }), /Illegal Live Matchday action/);
assert.throws(() => dispatchLiveMatchdayAction({ type: 'SELECT_BOWLER', playerId: 21 }), /Illegal Live Matchday action/);
mounted.dispatch({ type: 'SELECT_BOWLER', playerId: 22 });
assert.strictEqual(mounted.getViewModel().pendingBowlerSelection, false);

// 4. Super Over + completion -> VIEW_MATCH_RESULT routes to @08
state.liveMatch.isSuperOver = true;
state.liveMatch.superOverRound = 1;
assert.strictEqual(mounted.getViewModel().stage, 'super-over');

mounted.dispatch({ type: 'SIM_MATCH' });
let vmDone = mounted.getViewModel();
assert.strictEqual(vmDone.stage, 'completed');
assert.ok(vmDone.actions.some((a) => a.type === 'VIEW_MATCH_RESULT'));
mounted.dispatch({ type: 'VIEW_MATCH_RESULT' });
assert.strictEqual(resultMatchId, vmDone.matchId);

console.log('ALL_LIVE_MATCHDAY_RUNTIME_CHECKS_PASSED');
"""


class LiveMatchdayAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.10 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type PowerplayStatus = 'opening' | 'standard' | 'surge-available' | 'surge-active' | 'used';",
            "export type MatchPhaseStage = 'first-innings' | 'innings-break' | 'second-innings' | 'super-over' | 'completed';",
            "ACTIVATE_POWER_SURGE",
            "SELECT_BOWLER",
            "VIEW_MATCH_RESULT",
            "pendingBowlerSelection: boolean;",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_LIVE_MATCHDAY_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
