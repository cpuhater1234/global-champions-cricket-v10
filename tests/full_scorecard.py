import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "fullScorecard.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "fullScorecardMount.js"
CONTRACT_PATH = ROOT / "contracts" / "ScorecardViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1014.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  fullScorecard: {
    matchId: '2012/r6/MLS/SYS',
    title: 'MLS vs SYS',
    subtitle: 'Round 6 • 2012',
    venue: 'MCG',
    resultHeadline: 'Melbourne Stars won in Super Over',
    displayOnly: true,
    potm: 'A. Zampa (4/22)',
    innings: [
      {
        inningsNumber: 1,
        teamName: 'Sydney Sixers',
        shortName: 'SYS',
        totalRuns: 178,
        wickets: 7,
        oversText: '20.0',
        runRate: '8.90',
        extrasText: '6 (w 4, lb 2)',
        batting: [
          { playerId: 51, name: 'J. Philippe', dismissal: 'b Zampa', runs: 60, balls: 40, fours: 6, sixes: 2 },
        ],
        bowling: [
          { playerId: 21, name: 'A. Zampa', overs: '4.0', maidens: 0, runs: 22, wickets: 4 },
        ],
        fallOfWickets: [
          { wicket: 1, runs: 42, over: '5.3' },
        ],
      },
      {
        inningsNumber: 2,
        teamName: 'Melbourne Stars',
        shortName: 'MLS',
        totalRuns: 178,
        wickets: 6,
        oversText: '20.0',
        runRate: '8.90',
        extrasText: '5 (w 5)',
        batting: [
          { playerId: 12, name: 'G. Maxwell', dismissal: 'not out', runs: 64, balls: 32, fours: 5, sixes: 4 },
        ],
        bowling: [
          { playerId: 55, name: 'S. Abbott', overs: '4.0', maidens: 0, runs: 36, wickets: 2 },
        ],
        fallOfWickets: [
          { wicket: 1, score: 25, overs: '3.1' },
        ],
      },
    ],
    superOverRounds: [
      {
        roundNumber: 1,
        firstInnings: {
          teamName: 'Sydney Sixers',
          shortName: 'SYS',
          bowlerName: 'A. Zampa',
          bowlerId: 21,
          deliveries: [{ ballLabel: '0.1', outcome: '4', runs: 4 }],
          totalText: '11/1',
        },
        secondInnings: {
          teamName: 'Melbourne Stars',
          shortName: 'MLS',
          bowlerName: 'S. Abbott',
          bowlerId: 55,
          deliveries: [{ ballLabel: '0.1', outcome: '6', runs: 6 }],
          totalText: '14/0',
        },
        outcomeText: 'MLS won Super Over',
      },
    ],
  },
};

const dispatches = [];
const sandbox = {
  console,
  window: {
    GCC: { state },
    GCC8: {
      dispatch(name, args) { dispatches.push([name, args]); },
      render() {},
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[2], 'utf8') + '\n' + fs.readFileSync(process.argv[3], 'utf8'),
  sandbox
);

const { buildFullScorecardViewModel, mountFullScorecard } = sandbox.window.GCCScorecards;

// 1. String POTM, displayOnly legacy notice, fallback SR/Econ, normalized FOW
let vm0 = buildFullScorecardViewModel();
assert.strictEqual(vm0.displayOnly, true);
assert.ok(vm0.legacyNotice.includes('Display only'));
assert.strictEqual(vm0.potm.name, 'A. Zampa (4/22)');
assert.strictEqual(vm0.innings[0].batting[0].strikeRate, '150.0');
assert.strictEqual(vm0.innings[0].bowling[0].economy, '5.50');
assert.strictEqual(vm0.innings[0].fallOfWickets[0].score, 42);
assert.strictEqual(vm0.innings[0].fallOfWickets[0].overs, '5.3');
assert.strictEqual(vm0.superOverRounds.length, 1);

// 2. Structured POTM + typed SELECT_INNINGS, OPEN_PLAYER_DOSSIER, CLOSE_SCORECARD
state.fullScorecard.potm = { name: 'A. Zampa', reason: '4/22', playerId: 21 };
let closed = false;
const container = { dataset: {} };
const mounted = mountFullScorecard(container, {
  onClose() { closed = true; },
});

assert.strictEqual(mounted.getViewModel().potm.playerId, 21);
mounted.dispatch({ type: 'SELECT_INNINGS', inningsNumber: 2 });
assert.strictEqual(mounted.getViewModel().activeInningsNumber, 2);

mounted.dispatch({ type: 'OPEN_PLAYER_DOSSIER', playerId: 12 });
assert.ok(dispatches.some((d) => d[0] === 'player' && d[1][0] === 12));

mounted.dispatch({ type: 'CLOSE_SCORECARD' });
assert.strictEqual(closed, true);

console.log('ALL_FULL_SCORECARD_RUNTIME_CHECKS_PASSED');
"""


class FullScorecardAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.14 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "displayOnly: boolean;",
            "SELECT_INNINGS",
            "CLOSE_SCORECARD",
            "OPEN_PLAYER_DOSSIER",
            "superOverRounds: SuperOverRoundView[];",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_FULL_SCORECARD_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
