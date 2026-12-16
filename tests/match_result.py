import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "matchResult.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "matchResultMount.js"
CONTRACT_PATH = ROOT / "contracts" / "MatchResultViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1011.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  year: 2012,
  userClubId: 1,
  matchResult: {
    round: 6,
    matchId: '2012/r6/MLS/SYS',
    venue: 'MCG',
    resultHeadline: 'Melbourne Stars won in Super Over',
    marginText: 'Scores level (178/6) — MLS won Super Over 14/0 to 11/1',
    winnerClub: { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true },
    homeInnings: { club: { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true }, runs: 178, wickets: 6, oversText: '20.0', runRate: '8.90' },
    awayInnings: { club: { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false }, runs: 178, wickets: 7, oversText: '20.0', runRate: '8.90' },
    superOver: [
      {
        roundNumber: 1,
        firstBattingClub: { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false },
        firstScoreText: '11/1 (1.0)',
        secondBattingClub: { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true },
        secondScoreText: '14/0 (0.5)',
        outcomeText: 'Melbourne Stars won by 3 runs in Super Over',
      },
    ],
    awards: [
      { title: 'Player of the Match', playerId: 21, playerName: 'A. Zampa', clubShortName: 'MLS', wickets: 4, runsConceded: 22, economy: 5.5, summaryText: '4/22 (4.0) & Super Over' },
      { title: 'Impact Batter', playerId: 12, playerName: 'G. Maxwell', clubShortName: 'MLS', runs: 64, balls: 33, strikeRate: 193.9, summaryText: '64 (33)' },
    ],
    upNext: {
      round: 7,
      opponentName: 'Perth Scorchers',
      opponentShortName: 'PRS',
      homeAway: 'AWAY',
      venue: 'Optus Stadium',
    },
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
    GCCScorecards: {
      dispatch(act) { dispatches.push(['scorecard', act.matchId]); },
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[2], 'utf8') + '\n' + fs.readFileSync(process.argv[3], 'utf8'),
  sandbox
);

const { buildMatchResultViewModel, dispatchMatchResultAction, mountMatchResult } = sandbox.window.GCCMatchResult;

// 1. Regular-season Super Over result with bowler POTM figures + secondary award -> @06
let vm0 = buildMatchResultViewModel();
assert.strictEqual(vm0.continuationRoute, '@06');
assert.strictEqual(vm0.superOver.length, 1);
assert.strictEqual(vm0.potm.statStrip[0].label, 'WICKETS');
assert.strictEqual(vm0.potm.statStrip[0].value, '4');
assert.strictEqual(vm0.secondaryAwards.length, 1);
assert.strictEqual(vm0.upNext.roundLabel, 'UP NEXT • ROUND 7');

const routed = [];
const container = { dataset: {} };
const mounted = mountMatchResult(container, {
  onContinue(route) { routed.push(route); },
});

mounted.dispatch({ type: 'OPEN_FULL_SCORECARD', matchId: '2012/r6/MLS/SYS' });
assert.ok(dispatches.some((d) => d[0] === 'scorecard'));

mounted.dispatch({ type: 'CONTINUE_SEASON_HUB' });
assert.strictEqual(routed[routed.length - 1], '@06');

// 2. Finals match -> Back to Finals (@09)
state.matchResult.isFinals = true;
let vmFinals = mounted.getViewModel();
assert.strictEqual(vmFinals.continuationRoute, '@09');
assert.strictEqual(vmFinals.continuationLabel, 'Back to Finals');
mounted.dispatch({ type: 'CONTINUE_BACK_TO_FINALS' });
assert.strictEqual(routed[routed.length - 1], '@09');

// 3. Injured XI for next fixture overrides to Set Next XI (@05)
state.nextXIBlocked = true;
state.nextXIBlockingReason = '1 injured OUT player(s) in XI';
let vmInj = mounted.getViewModel();
assert.strictEqual(vmInj.continuationRoute, '@05');
assert.strictEqual(vmInj.continuationLabel, 'Set Next XI');
mounted.dispatch({ type: 'CONTINUE_SET_NEXT_XI' });
assert.strictEqual(routed[routed.length - 1], '@05');
delete state.nextXIBlocked;

// 4. Rain-abandoned noResult -> disables Full Scorecard
state.matchResult.isNoResult = true;
state.matchResult.noResultReason = 'Heavy rain at MCG — 1 pt each';
let vmWashout = mounted.getViewModel();
assert.strictEqual(vmWashout.isNoResult, true);
assert.strictEqual(vmWashout.noScorebook, true);
assert.throws(() => dispatchMatchResultAction({ type: 'OPEN_FULL_SCORECARD', matchId: '2012/r6/MLS/SYS' }), /Illegal Match Result action/);

console.log('ALL_MATCH_RESULT_RUNTIME_CHECKS_PASSED');
"""


class MatchResultAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.11 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type MatchContinuationRoute = '@05' | '@06' | '@09';",
            "CONTINUE_SET_NEXT_XI",
            "CONTINUE_SEASON_HUB",
            "CONTINUE_BACK_TO_FINALS",
            "isNoResult: boolean;",
            "noScorebook: boolean;",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_MATCH_RESULT_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
