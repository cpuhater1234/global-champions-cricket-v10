import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "tradePreMatch.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "tradePreMatchMount.js"
CONTRACT_PATH = ROOT / "contracts" / "TradePreMatchViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1015.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  userClubId: 1,
  userClub: { id: 1, name: 'Melbourne Stars', shortName: 'MLS' },
  tradePreMatch: {
    mode: 'trade',
    trade: {
      tradesRemaining: 2,
      tradesLimit: 2,
      departuresRemaining: 2,
      draftLotteryActive: true,
      partnerOptions: [{ clubId: 2, clubName: 'Sydney Sixers', shortName: 'SYS' }],
      userSide: {
        clubId: 1,
        clubName: 'Melbourne Stars',
        shortName: 'MLS',
        playerSlot1Id: 10,
        playerSlot2Id: null,
        pickRound1Id: null,
        pickRound2Id: null,
        availablePlayers: [{ id: 10, label: 'M. Stoinis', role: 'AR', ovr: 82 }],
        availablePicks: [{ pickId: 'MLS-R1', round: 1, label: '2012 Round 1 (#3)' }],
      },
      partnerSide: {
        clubId: 2,
        clubName: 'Sydney Sixers',
        shortName: 'SYS',
        playerSlot1Id: 20,
        playerSlot2Id: null,
        pickRound1Id: null,
        pickRound2Id: null,
        availablePlayers: [{ id: 20, label: 'M. Henriques', role: 'AR', ovr: 81 }],
        availablePicks: [{ pickId: 'SYS-R1', round: 1, label: '2012 Round 1 (#5)' }],
      },
      evaluation: {
        keeperWarning: true,
        canReviewOffer: true,
      },
    },
    preview: {
      fixtureId: '2012/r1/MLS/SYS',
      roundLabel: 'Round 1 • 2012',
      homeTeam: { name: 'Melbourne Stars', shortName: 'MLS', recordText: '0-0' },
      awayTeam: { name: 'Sydney Sixers', shortName: 'SYS', recordText: '0-0' },
      venue: 'MCG',
      weatherForecast: 'Clear, 22°C',
      pitchSummary: 'True bounce, good carry',
      pitchTraits: [{ key: 'pace', label: 'Pace', value: 78 }],
    },
    toss: {
      fixtureId: '2012/r1/MLS/SYS',
      venue: 'MCG',
      winnerClubName: 'Melbourne Stars',
      winnerShortName: 'MLS',
      userWonToss: true,
      pitchSummary: 'True bounce, good carry',
      conditionsText: 'Clear, 22°C',
      rainRiskText: '5% rain risk',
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
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[1], 'utf8') + '\n' + fs.readFileSync(process.argv[2], 'utf8'),
  sandbox
);

const { buildTradePreMatchViewModel, mountTradePreMatch } = sandbox.window.GCCTradePreMatch;

// 1. Trade Builder with 2 player slots + conditional draft picks + keeper warning
let vmTrade = buildTradePreMatchViewModel();
assert.strictEqual(vmTrade.mode, 'trade');
assert.strictEqual(vmTrade.trade.draftLotteryActive, true);
assert.strictEqual(vmTrade.trade.evaluation.keeperWarning, true);
assert.strictEqual(vmTrade.trade.evaluation.canReviewOffer, true);

const container = { dataset: {} };
const mounted = mountTradePreMatch(container, {});

mounted.dispatch({ type: 'SET_TRADE_PICK', side: 'user', round: 1, pickId: 'MLS-R1' });
assert.strictEqual(state.tradePreMatch.trade.userSide.pickRound1Id, 'MLS-R1');

mounted.dispatch({ type: 'REVIEW_TRADE_OFFER' });
assert.ok(dispatches.some((d) => d[0] === 'reviewTrade'));

// 2. Match Preview -> Toss -> Bat First
state.tradePreMatch.mode = 'preview';
let vmPreview = mounted.getViewModel();
assert.strictEqual(vmPreview.preview.venue, 'MCG');
mounted.dispatch({ type: 'GO_TO_TOSS' });
assert.strictEqual(state.tradePreMatch.mode, 'toss');

mounted.dispatch({ type: 'CHOOSE_TOSS_DECISION', decision: 'bat' });
assert.ok(dispatches.some((d) => d[0] === 'tossDecision' && d[1][0] === 'bat'));

console.log('ALL_TRADE_PREMATCH_RUNTIME_CHECKS_PASSED');
"""


class TradePreMatchAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.15 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type TradePreMatchMode = 'trade' | 'preview' | 'toss';",
            "SELECT_TRADE_PARTNER",
            "SET_TRADE_PLAYER",
            "SET_TRADE_PICK",
            "REVIEW_TRADE_OFFER",
            "GO_TO_TOSS",
            "EDIT_PLAYING_XI",
            "CHOOSE_TOSS_DECISION",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_TRADE_PREMATCH_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
