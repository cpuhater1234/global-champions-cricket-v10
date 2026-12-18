import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "playerDossier.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "playerDossierMount.js"
CONTRACT_PATH = ROOT / "contracts" / "PlayerDossierViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1013.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  year: 2012,
  playingXIIds: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20],
  playerDossier: {
    context: 'playing-xi',
    activeTab: 'skills',
    player: {
      playerId: 12,
      name: 'G. Maxwell',
      clubShortName: 'MLS',
      role: 'AR',
      country: 'AUS',
      age: 28,
      careerStage: 'Peak',
      ovr: 89,
      form: 'Hot',
      injuryStatus: 'FIT',
    },
    playerSkillsData: [
      { key: 'pwr', label: 'Power', value: 94, group: 'batting' },
      { key: 'off', label: 'Off-Spin', value: 78, group: 'bowling' },
    ],
    playerPhasesData: {
      batting: [
        { phase: 'Powerplay', primaryValue: 'SR 148', secondaryValue: 'Avg 31', rating: 84 },
        { phase: 'Death', primaryValue: 'SR 189', secondaryValue: 'Avg 28', rating: 95 },
      ],
      bowling: [
        { phase: 'New Ball', primaryValue: 'Econ 6.4', secondaryValue: '12 wkts', rating: 79 },
      ],
    },
    playerRecordData: {
      latestSeason: { matches: 14, runs: 512, battingAvg: 42.67, strikeRate: 162.5, wickets: 11, economy: 7.1, bowlingAvg: 24.5 },
      careerTotals: { matches: 98, runs: 3120, battingAvg: 36.7, strikeRate: 154.2, wickets: 64, economy: 7.45, bowlingAvg: 27.1 },
    },
    managementPlayerData: {
      contractYearsRemaining: 3,
      salaryText: '$220k',
      morale: 'Delighted',
      fitnessPct: 98,
      workloadStatus: 'Fresh',
      tradeValueText: 'Franchise Cornerstone',
      notes: ['Captaincy candidate'],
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
    GCCPlayingXI: {
      dispatch(act) { dispatches.push(['playingXI', act]); },
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[1], 'utf8') + '\n' + fs.readFileSync(process.argv[2], 'utf8'),
  sandbox
);

const { buildPlayerDossierViewModel, dispatchPlayerDossierAction, mountPlayerDossier } = sandbox.window.GCCPlayerDossier;

// 1. Own-squad player -> 4 tabs including management, Elite tier badge, batting-order stepper
let vm0 = buildPlayerDossierViewModel();
assert.deepStrictEqual(Array.from(vm0.availableTabs), ['skills', 'phases', 'career', 'management']);
assert.strictEqual(vm0.identity.ovrTier, 'Elite');
assert.strictEqual(vm0.identity.country, 'AUS');
assert.strictEqual(vm0.battingOrderStepper.currentSlot, 3);
assert.strictEqual(vm0.battingOrderStepper.canMoveUp, true);

let closed = false;
const container = { dataset: {} };
const mounted = mountPlayerDossier(container, {
  onClose() { closed = true; },
});

mounted.dispatch({ type: 'SELECT_TAB', tab: 'management' });
assert.strictEqual(mounted.getViewModel().activeTab, 'management');

mounted.dispatch({ type: 'MOVE_BATTING_SLOT', playerId: 12, direction: 'up' });
assert.ok(dispatches.some((d) => d[0] === 'playingXI' && d[1].type === 'MOVE_BATTING_SLOT'));

// 2. Rival player without managementPlayerData -> 3 tabs only, illegal to select management
delete state.playerDossier.managementPlayerData;
state.playerDossier.activeTab = 'skills';
let vmRival = mounted.getViewModel();
assert.deepStrictEqual(Array.from(vmRival.availableTabs), ['skills', 'phases', 'career']);
assert.throws(() => dispatchPlayerDossierAction({ type: 'SELECT_TAB', tab: 'management' }), /Illegal Player Dossier action/);

// 3. Draft context -> Pick <Name> footer action
state.playerDossier.context = 'draft';
let vmDraft = mounted.getViewModel();
assert.strictEqual(vmDraft.primaryFooterAction.type, 'DRAFT_PLAYER');
assert.strictEqual(vmDraft.primaryFooterLabel, 'Pick G. Maxwell');

mounted.dispatch({ type: 'CLOSE_DOSSIER' });
assert.strictEqual(closed, true);

console.log('ALL_PLAYER_DOSSIER_RUNTIME_CHECKS_PASSED');
"""


class PlayerDossierAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.13 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type PlayerDossierTab = 'skills' | 'phases' | 'career' | 'management';",
            "DRAFT_PLAYER",
            "ADD_TO_XI",
            "BEGIN_SWAP",
            "OPEN_INJURY_COVER",
            "MOVE_BATTING_SLOT",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_PLAYER_DOSSIER_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
