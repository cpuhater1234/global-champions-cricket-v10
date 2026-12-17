import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "confirmationsGuides.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "confirmationsGuidesMount.js"
CONTRACT_PATH = ROOT / "contracts" / "ConfirmationsGuidesViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1016.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  confirmationsGuides: {
    dialogType: 'handbook',
    handbook: {
      activeSection: 'how-to-play',
    },
    clubConfirm: {
      clubId: 1,
      clubName: 'Melbourne Stars',
      shortName: 'MLS',
      homeGround: 'MCG',
      groundRead: 'True bounce with large square boundaries',
      pitchBands: [{ label: 'Pace', value: 'High' }, { label: 'Spin', value: 'Balanced' }],
      summaryText: 'Confirm starting career with Melbourne Stars.',
    },
    saveRecovery: {
      title: 'Save Recovery',
      reasonText: 'Previous session ended unexpectedly.',
      recoverySummary: 'Latest autosave slot is intact.',
      clubName: 'Melbourne Stars',
      seasonLabel: '2012',
    },
    squadBalance: {
      clubName: 'Melbourne Stars',
      coverageSummary: 'Balanced seam and spin attack',
      groups: [
        {
          groupName: 'Keepers',
          coverageText: '2 contracted',
          players: [{ playerId: 3, name: 'S. Harper', role: 'WK', ovr: 76 }],
        },
      ],
    },
    careerSnapshot: {
      clubName: 'Melbourne Stars',
      subtitle: 'Active Career',
      stats: [{ label: 'Titles', value: '2' }, { label: 'Win %', value: '61.5%' }],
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
  fs.readFileSync(process.argv[2], 'utf8') + '\n' + fs.readFileSync(process.argv[3], 'utf8'),
  sandbox
);

const { buildConfirmationsGuidesViewModel, mountConfirmationsGuides } = sandbox.window.GCCConfirmationsGuides;

// 1. 4-section Handbook with Cricsheet attribution
let vmHb = buildConfirmationsGuidesViewModel();
assert.strictEqual(vmHb.dialogType, 'handbook');
assert.strictEqual(vmHb.handbook.sections.length, 4);
assert.ok(vmHb.handbook.sections[3].attribution.label.includes('Cricsheet'));

const container = { dataset: {} };
const mounted = mountConfirmationsGuides(container, {});
mounted.dispatch({ type: 'SELECT_HANDBOOK_SECTION', section: 'stuff-for-nerds' });
assert.strictEqual(mounted.getViewModel().handbook.activeSection, 'stuff-for-nerds');

// 2. Club Confirmation with ground and pitch bands
state.confirmationsGuides.dialogType = 'club-confirm';
let vmClub = mounted.getViewModel();
assert.strictEqual(vmClub.clubConfirm.homeGround, 'MCG');
assert.strictEqual(vmClub.clubConfirm.pitchBands.length, 2);
mounted.dispatch({ type: 'CONFIRM_DIALOG' });
assert.ok(dispatches.some((d) => d[0] === 'confirmDialog'));

// 3. Save Recovery dynamic copy
state.confirmationsGuides.dialogType = 'save-recovery';
let vmRec = mounted.getViewModel();
assert.strictEqual(vmRec.saveRecovery.clubName, 'Melbourne Stars');
mounted.dispatch({ type: 'RECOVER_SAVE' });
assert.ok(dispatches.some((d) => d[0] === 'recoverSave'));

// 4. Squad Balance & Career Snapshot
state.confirmationsGuides.dialogType = 'squad-balance';
assert.strictEqual(mounted.getViewModel().squadBalance.groups.length, 1);

state.confirmationsGuides.dialogType = 'career-snapshot';
assert.strictEqual(mounted.getViewModel().careerSnapshot.stats.length, 2);

console.log('ALL_CONFIRMATIONS_GUIDES_RUNTIME_CHECKS_PASSED');
"""


class ConfirmationsGuidesAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.16 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "export type ConfirmationsGuidesDialogType =",
            "SELECT_HANDBOOK_SECTION",
            "CONTINUE_SAVED_CAREER",
            "START_FRESH_CAREER",
            "RECOVER_SAVE",
            "RESET_SAVE",
            "CONFIRM_DIALOG",
            "CANCEL_DIALOG",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_CONFIRMATIONS_GUIDES_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
