import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "earlyScreens.js"
TITLE_CONTRACT = ROOT / "contracts" / "TitleViewModel.ts"
CLUB_CONTRACT = ROOT / "contracts" / "ChooseClubViewModel.ts"
SIGNING_CONTRACT = ROOT / "contracts" / "SigningWindowViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1017.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  titleScreen: {
    saved: true,
    saveKey: 'gcc-save-v10',
    clubName: 'Melbourne Stars',
    seasonLabel: '2012',
    resumeNote: 'Autosaved after Round 4',
    storageBlocked: false,
    hasSilentRecoveryCheckpoint: true,
  },
  chooseClub: {
    mode: 'draw',
    draw: { active: true, revealedCount: 4, totalCount: 8, paused: false, speed: 2, complete: false },
    clubs: [
      {
        clubId: 1,
        clubName: 'Melbourne Stars',
        shortName: 'MLS',
        ground: 'MCG',
        traitPill: 'Seam Friendly',
        groundRead: 'True bounce',
        plan: 'Build around pace and death hitters',
        paceCarry: { level: 'high', valueText: 'High' },
        spinGrip: { level: 'mid', valueText: 'Medium' },
        boundaries: { level: 'high', valueText: 'Large' },
      },
    ],
  },
  signingWindow: {
    day: 4,
    totalDays: 5,
    started: true,
    running: true,
    complete: false,
    speed: 2,
    wireEntries: [
      { id: 'w1', day: 1, playerName: 'R. Khan', clubShortName: 'MLS', status: 'signed', headline: 'Signed for $180k' },
      { id: 'w2', day: 2, playerName: 'J. Buttler', clubShortName: 'SYS', status: 'declined', headline: 'Declined offer' },
    ],
  },
};

const dispatches = [];
let silentRecovered = false;
let revealCalls = 0;
let rejectRecruit = false;
const sandbox = {
  console,
  window: {
    GCC: {
      state,
      recoverSaveSilently() { silentRecovered = true; },
      continueCareer() { dispatches.push(['continueCareer']); },
    },
    GCC8: {
      dispatch(name, args) {
        dispatches.push([name, args]);
        if (name === 'revealClub') revealCalls += 1;
        if (name === 'recruit' && args?.[0] === 'next') {
          if (rejectRecruit) return false;
          state.signingWindow.day += 1;
          if (state.signingWindow.day >= state.signingWindow.totalDays) state.signingWindow.complete = true;
        }
      },
      render() {},
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), sandbox);

const { title, chooseClub, signingWindow } = sandbox.window.GCCEarlyScreens;

// 1. Title Screen: Continue primary, silent recovery on continue, Career Choice on new career
let vmT = title.buildTitleViewModel();
assert.strictEqual(vmT.primaryCta, 'CONTINUE_CAREER');
assert.strictEqual(vmT.continueDisabled, false);
title.dispatchTitleAction({ type: 'CONTINUE_CAREER' });
assert.strictEqual(silentRecovered, true);
title.dispatchTitleAction({ type: 'NEW_CAREER' });
assert.strictEqual(state.confirmationsGuides.dialogType, 'career-choice');

// 2. Choose Founding Club: Draw reveal -> Select mode -> 3 condition bands -> Club Confirmation
let vmC = chooseClub.buildChooseClubViewModel();
assert.strictEqual(vmC.mode, 'draw');
assert.strictEqual(vmC.clubs[0].conditionBands.length, 3);
chooseClub.dispatchChooseClubAction({ type: 'REVEAL_ALL_CLUBS' });
chooseClub.dispatchChooseClubAction({ type: 'PROCEED_FROM_DRAW' });
assert.strictEqual(chooseClub.buildChooseClubViewModel().mode, 'select');
chooseClub.dispatchChooseClubAction({ type: 'CONFIRM_CLUB', clubId: 1 });
assert.strictEqual(state.confirmationsGuides.dialogType, 'club-confirm');

// A hostile save cannot make REVEAL_ALL_CLUBS loop beyond the rendered clubs.
state.chooseClub.mode = 'draw';
state.chooseClub.draw = { active: true, revealedCount: 0, totalCount: 1e9, paused: false, speed: 1, complete: false };
revealCalls = 0;
chooseClub.dispatchChooseClubAction({ type: 'REVEAL_ALL_CLUBS' });
assert.strictEqual(revealCalls, state.chooseClub.clubs.length);

// 3. 5-Day Signing Window: wire filter, advance to day 5, enter draft lottery
signingWindow.dispatchSigningWindowAction({ type: 'SET_WIRE_FILTER', filter: 'signed' });
assert.strictEqual(signingWindow.buildSigningWindowViewModel().filteredWire.length, 1);
rejectRecruit = true;
const rejectedDay = state.signingWindow.day;
const rejected = signingWindow.dispatchSigningWindowAction({ type: 'ADVANCE_DAY' });
assert.strictEqual(rejected.ok, false);
assert.strictEqual(state.signingWindow.day, rejectedDay);
rejectRecruit = false;
signingWindow.dispatchSigningWindowAction({ type: 'ADVANCE_DAY' });
assert.strictEqual(signingWindow.buildSigningWindowViewModel().complete, true);
signingWindow.dispatchSigningWindowAction({ type: 'ENTER_DRAFT_LOTTERY' });
assert.ok(dispatches.some((d) => d[0] === 'draft'));

console.log('ALL_EARLY_SCREENS_RUNTIME_CHECKS_PASSED');
"""


class EarlyScreensAdapterContractTests(unittest.TestCase):
    def test_contracts_and_build_script_exist(self):
        for p in (TITLE_CONTRACT, CLUB_CONTRACT, SIGNING_CONTRACT, ADAPTER_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.17 file: {p}")

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_EARLY_SCREENS_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
