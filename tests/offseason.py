import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "offseason.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "offseasonMount.js"
CONTRACT_PATH = ROOT / "contracts" / "OffseasonViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build106.py"
RELEASE_SCRIPT = ROOT / "scripts" / "release106.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

function loadModule(filePath) {
  let code = fs.readFileSync(filePath, 'utf8');
  code = code
    .replace(/^import\s+.*$/gm, '')
    .replace(/^export\s+function\s+/gm, 'function ')
    .replace(/^export\s+/gm, '');
  return code;
}

const sandbox = { console, window: {} };
vm.createContext(sandbox);
vm.runInContext(loadModule(process.argv[2]) + '\n' + loadModule(process.argv[3]), sandbox);

const { buildOffseasonViewModel, dispatchOffseasonAction, mountOffseasonHub } = sandbox;

function makePlayer(id, extra = {}) {
  return { id, name: `Player ${id}`, role: 'BAT', ovr: 75 + (id % 10), ...extra };
}

// 1. 5-phase progression + @04 Draft Room handoff
const roster13 = Array.from({ length: 13 }, (_, i) => makePlayer(100 + i, i === 0 ? { isReplacement: true } : {}));
const state = {
  year: 2012,
  userRoster: roster13,
  offseason: {
    phase: 'market',
    retired: [makePlayer(50)],
    released: [makePlayer(51)],
    tradedOut: [],
    incoming: [],
    cutsUsed: 1,
    cutsLimit: 2,
    voluntaryDeparturesUsed: 1,
    arrivals: [makePlayer(201)],
    drawCompleted: false,
  },
  offseasonSnapshot: {
    champion: { id: 3, name: 'Melbourne Stars', shortName: 'MLS' },
    userFinishingPosition: 2,
    topPerformers: [{ playerId: 101, name: 'Player 101', stat: '512 runs' }],
    keyMoments: ['Won Semi Final by 4 wickets'],
    strengths: ['Death bowling economy'],
  },
  offseasonDevelopment: [
    { playerId: 101, name: 'Player 101', ovrBefore: 78, ovrAfter: 81, recordedChanges: ['+3 Timing', '+2 Power'] },
  ],
  offseasonScouting: {
    powerplay: 'Strong top-order strike rate',
    middle: 'Needs wrist-spin control',
    death: 'Top-2 yorker execution',
    recommendations: ['Target middle-overs spinner'],
  },
};

let view = buildOffseasonViewModel(state);
assert.strictEqual(view.phase, 'market');
assert.strictEqual(view.vacancies, 2);
assert.strictEqual(view.pickGuide, null, 'pickGuide must be null before draw');
assert.strictEqual(view.budget.retiredCount, 1);
assert.strictEqual(view.budget.cutsUsed, 1);
assert.strictEqual(view.budget.voluntaryDeparturesRemaining, 3);
assert.strictEqual(view.managedRoster[0].releaseDisabled, true, 'Injury-cover replacement must be locked');
assert.strictEqual(view.managedRoster[0].isReplacement, true);
assert.strictEqual(view.development[0].ovrDelta, 3);
assert.strictEqual(view.scoutingBrief.middle, 'Needs wrist-spin control');
assert.strictEqual(view.saveStatus, null);

// 2. ADVANCE_SEASON explicitly rejected
assert.throws(() => dispatchOffseasonAction({ state, applyOffseasonAction() {} }, { type: 'ADVANCE_SEASON' }), /ADVANCE_SEASON/);

// 3. Draft draw confirmation gate + @04 routing
assert.throws(() => dispatchOffseasonAction({ state, applyOffseasonAction() {} }, { type: 'START_DRAFT_DRAW' }), /Illegal offseason action/);
state.offseason.pendingConfirm = 'DRAFT_DRAW';
view = buildOffseasonViewModel(state);
assert.ok(view.actions.some((a) => a.type === 'START_DRAFT_DRAW'));

let routedPhase = null;
const container = { dataset: {} };
const engine = {
  state,
  applyOffseasonAction(action) {
    if (action.type === 'START_DRAFT_DRAW') {
      state.offseason.phase = 'lottery';
      state.offseason.drawCompleted = true;
      state.offseason.allocatedPicks = [{ round: 1, overall: 4 }, { round: 2, overall: 13 }];
    }
    if (action.type === 'LODGE_FINAL_LIST') {
      state.offseason.phase = 'ready';
    }
  },
};

const mounted = mountOffseasonHub(container, engine, {
  onRouteDraftRoom(phase) { routedPhase = phase; },
});
mounted.dispatch({ type: 'START_DRAFT_DRAW' });
assert.strictEqual(routedPhase, 'lottery');
const lotteryVm = mounted.getViewModel();
assert.strictEqual(lotteryVm.steps.find((s) => s.id === 'lottery').routesTo, '@04');
assert.strictEqual(lotteryVm.steps.find((s) => s.id === 'draft').routesTo, '@04');
assert.strictEqual(lotteryVm.pickGuide.allocatedPicks.length, 2);

// 4. Overfull squad -> cuts -> LODGE_FINAL_LIST -> ready
state.offseason.phase = 'cuts';
state.userRoster = Array.from({ length: 16 }, (_, i) => makePlayer(100 + i));
let cutsVm = buildOffseasonViewModel(state);
assert.strictEqual(cutsVm.budget.isOverfull, true);
assert.strictEqual(cutsVm.finalRoster.overfullBy, 1);
assert.ok(!cutsVm.actions.some((a) => a.type === 'LODGE_FINAL_LIST'), 'Cannot lodge overfull list');

state.userRoster = Array.from({ length: 15 }, (_, i) => makePlayer(100 + i));
cutsVm = buildOffseasonViewModel(state);
assert.strictEqual(cutsVm.budget.isOverfull, false);
assert.ok(cutsVm.actions.some((a) => a.type === 'LODGE_FINAL_LIST'));
mounted.dispatch({ type: 'LODGE_FINAL_LIST' });
assert.strictEqual(mounted.getViewModel().phase, 'ready');
assert.ok(mounted.getViewModel().actions.some((a) => a.type === 'ENTER_TEAM_ROOM'));

// 5. Retained 15-man squad -> KEEP_SQUAD
const retainedState = {
  year: 2013,
  isLegacySave: true,
  userRoster: Array.from({ length: 15 }, (_, i) => makePlayer(300 + i)),
  offseason: { phase: 'market' },
};
const retainedVm = buildOffseasonViewModel(retainedState);
assert.strictEqual(retainedVm.vacancies, 0);
assert.ok(retainedVm.actions.some((a) => a.type === 'KEEP_SQUAD'));
assert.strictEqual(retainedVm.lastSeason.champion.status, 'unavailable');
assert.strictEqual(retainedVm.lastSeason.champion.reason, 'legacy-save');
assert.strictEqual(retainedVm.scoutingBrief.status, 'unavailable');
assert.strictEqual(retainedVm.scoutingBrief.reason, 'legacy-save');

console.log('ALL_OFFSEASON_RUNTIME_CHECKS_PASSED');
"""


class OffseasonAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT, RELEASE_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.6 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "playerId: number;",
            "pickGuide: PickGuide | null;",
            "powerplay: string;",
            "middle: string;",
            "death: string;",
            "recordedChanges: string[];",
            "REQUEST_DRAFT_DRAW",
        ):
            self.assertIn(token, ts)
        self.assertNotIn("ADVANCE_SEASON", ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_OFFSEASON_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
