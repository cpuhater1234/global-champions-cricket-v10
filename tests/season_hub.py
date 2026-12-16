import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "seasonHub.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "seasonHubMount.js"
CONTRACT_PATH = ROOT / "contracts" / "SeasonHubViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build109.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

function makeClub(id, name, shortName, isUser = false) {
  return { id, name, shortName, isUser, ground: `${name} Oval`, pitchProfile: 'Spin-friendly' };
}

function makePlayer(id, role = 'BAT', ovr = 80, extra = {}) {
  return { id, name: `Player ${id}`, role, ovr, ...extra };
}

const clubs = [
  makeClub(1, 'Melbourne Stars', 'MLS', true),
  makeClub(2, 'Sydney Sixers', 'SYS', false),
  makeClub(3, 'Perth Scorchers', 'PRS', false),
  makeClub(4, 'Brisbane Heat', 'BRH', false),
  makeClub(5, 'Adelaide Strikers', 'ADS', false),
];

const roster = Array.from({ length: 15 }, (_, i) =>
  makePlayer(10 + i, i === 0 ? 'WK' : i < 7 ? 'BAT' : i < 10 ? 'AR' : 'BOWL', 80 + (i % 5))
);

const schedule = Array.from({ length: 14 }, (_, i) => ({
  round: i + 1,
  home: clubs[0],
  away: clubs[(i % 4) + 1],
  ground: 'MCG',
  played: i < 1,
  result: i === 0 ? { round: 1, marginText: 'MLS won by 6 wickets', won: true, scorecard: true } : null,
}));

const state = {
  year: 2012,
  userClubId: 1,
  clubs,
  userRoster: roster,
  playingXIIds: roster.slice(0, 11).map((p) => p.id),
  tradesRemaining: 2,
  ladder: clubs.map((c, idx) => ({
    position: idx + 1,
    club: c,
    played: 1,
    won: idx === 0 ? 1 : 0,
    lost: idx === 0 ? 0 : 1,
    tied: 0,
    noResult: 0,
    nrr: idx === 0 ? 1.45 : -0.85,
    points: idx === 0 ? 2 : 0,
  })),
  schedule,
  seasonStats: {
    batting: [
      { playerId: 11, clubId: 1, name: 'Player 11', clubShortName: 'MLS', matches: 1, innings: 1, runs: 82, average: 82.0, strikeRate: 164.0, highScore: '82*', fifties: 1, hundreds: 0 },
      { playerId: 99, clubId: 2, name: 'Rival Opener', clubShortName: 'SYS', matches: 1, innings: 1, runs: 95, average: 95.0, strikeRate: 172.7, highScore: '95', fifties: 1, hundreds: 0 },
    ],
    bowling: [
      { playerId: 20, clubId: 1, name: 'Player 20', clubShortName: 'MLS', matches: 1, overs: '4.0', wickets: 3, economy: 6.25, average: 8.33, bestFigures: '3/25' },
    ],
  },
  seasonStories: ['MLS top-order fires in opening win at MCG'],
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

const { buildSeasonHubViewModel, dispatchSeasonHubAction, mountSeasonHub } = sandbox.window.GCCSeasonHub;

// 1. Mid-season state: Edit XI + Trades active, T & NR columns, 14-round Fixtures + Scorecard
let vm0 = buildSeasonHubViewModel();
assert.strictEqual(vm0.canEditXI, true);
assert.strictEqual(vm0.canOpenTrades, true);
assert.strictEqual(vm0.standings[0].tied, 0);
assert.strictEqual(vm0.standings[0].noResult, 0);
assert.strictEqual(vm0.fixtures.length, 14);
assert.strictEqual(vm0.fixtures[0].scoreAvailable, true);
assert.strictEqual(vm0.battingStats.length, 1, 'Default scope is my-players');
assert.strictEqual(vm0.squadInfo.roster.length, 15);

// 2. Toggle statistics scope to league-leaders & open scorecard
const navCalls = [];
const container = { dataset: {} };
const mounted = mountSeasonHub(container, {
  onNavigate(route) { navCalls.push(route); },
});

mounted.dispatch({ type: 'SET_STATS_SCOPE', scope: 'league-leaders' });
assert.strictEqual(mounted.getViewModel().battingStats.length, 2);

mounted.dispatch({ type: 'OPEN_SCORECARD', matchId: vm0.fixtures[0].matchId });
assert.ok(dispatches.some((d) => d[0] === 'scorecard'));

// 3. XI injury blocks PREPARE_AND_PLAY and redirects to @05
roster[1].injuryStatus = 'OUT';
let vmInj = mounted.getViewModel();
assert.strictEqual(vmInj.nextMatch.xiReady, false);
mounted.dispatch({ type: 'PREPARE_AND_PLAY' });
assert.strictEqual(navCalls[navCalls.length - 1], '@05');
delete roster[1].injuryStatus;

// 4. Season complete -> Top 4 -> Enter Finals (@09)
schedule.forEach((f) => {
  f.played = true;
  f.result = { round: f.round, marginText: 'MLS won', won: true, scorecard: true };
});
let vmEndTop4 = mounted.getViewModel();
assert.strictEqual(vmEndTop4.postSeason.isSeasonComplete, true);
assert.strictEqual(vmEndTop4.postSeason.qualifiedTopFour, true);
assert.strictEqual(vmEndTop4.postSeason.primaryRoute, '@09');
mounted.dispatch({ type: 'ENTER_FINALS' });
assert.strictEqual(navCalls[navCalls.length - 1], '@09');

// 5. Season complete -> Missed Top 4 -> Season Review (@10)
state.ladder[0].position = 5;
state.ladder[0].qualified = false;
let vmEndOut = mounted.getViewModel();
assert.strictEqual(vmEndOut.postSeason.qualifiedTopFour, false);
assert.strictEqual(vmEndOut.postSeason.primaryRoute, '@10');
mounted.dispatch({ type: 'OPEN_SEASON_REVIEW' });
assert.strictEqual(navCalls[navCalls.length - 1], '@10');

console.log('ALL_SEASON_HUB_RUNTIME_CHECKS_PASSED');
"""


class SeasonHubAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.9 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type SeasonHubTab = 'overview' | 'fixtures' | 'standings' | 'statistics' | 'squad-info';",
            "tied: number;",
            "noResult: number;",
            "OPEN_EDIT_XI",
            "OPEN_TRADE_DESK",
            "PREPARE_AND_PLAY",
            "ENTER_FINALS",
            "OPEN_SEASON_REVIEW",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_SEASON_HUB_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
