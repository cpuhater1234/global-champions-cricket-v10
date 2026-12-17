import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "careerFinale.js"
MOUNT_PATH = ROOT / "src" / "adapters" / "careerFinaleMount.js"
CONTRACT_PATH = ROOT / "contracts" / "CareerLegacyViewModel.ts"
BUILD_SCRIPT = ROOT / "scripts" / "build1012.py"


NODE_HARNESS = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const state = {
  year: 2026,
  userClubId: 1,
  userClub: { id: 1, name: 'Melbourne Stars', shortName: 'MLS' },
  legacy: {
    seasonsCompleted: 19,
    totalSeasons: 19,
    titlesWon: 5,
    wins: 178,
    losses: 88,
    managerScore: 892,
    tierBand: 'Hall of Fame',
    verdictHeadline: 'Five-Time Dynasty Architects',
    verdictNarrative: 'An unmatched 19-season era capped with five championships.',
    canFinishCareer: true,
  },
  historyData: {
    leadingRunScorer: { playerId: 11, name: 'G. Maxwell', clubShortName: 'MLS', valueText: '6,842 runs', subtitle: '192 inns' },
    leadingWicketTaker: { playerId: 21, name: 'A. Zampa', clubShortName: 'MLS', valueText: '248 wkts', subtitle: '188 matches' },
    leagueRecords: Array.from({ length: 8 }, (_, i) => ({
      key: `rec-${i}`,
      label: `Record ${i + 1}`,
      holderName: `Holder ${i + 1}`,
      playerId: 100 + i,
      clubShortName: 'MLS',
      valueText: `${100 + i * 10}`,
      seasonText: '2019',
    })),
    clubHonours: Array.from({ length: 8 }, (_, i) => ({
      clubId: i + 1,
      clubName: `Club ${i + 1}`,
      shortName: `CL${i + 1}`,
      titles: i === 0 ? 5 : Math.max(0, 4 - i),
      finalsAppearances: 12 - i,
      wins: 178 - i * 10,
      isUser: i === 0,
    })),
    clubLegends: Array.from({ length: 5 }, (_, i) => ({
      playerId: 200 + i,
      name: `Legend ${i + 1}`,
      role: i === 0 ? 'AR' : 'BAT',
      seasons: '2008–2024',
      matches: 180 - i * 10,
      primaryStatText: `${5000 - i * 400} runs`,
      secondaryStatText: 'SR 148.2',
    })),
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
    legacyShare: {
      generate() { return 'data:image/png;base64,FAKE_1200X630_PNG'; },
    },
  },
};

vm.createContext(sandbox);
vm.runInContext(
  fs.readFileSync(process.argv[1], 'utf8') + '\n' + fs.readFileSync(process.argv[2], 'utf8'),
  sandbox
);

const { buildCareerLegacyViewModel, mountCareerFinale } = sandbox.window.GCCCareerFinale;

// 1. 0–1000 rating, tier band, and all three historyData ledgers
let vm0 = buildCareerLegacyViewModel();
assert.strictEqual(vm0.verdict.managerScore, 892);
assert.strictEqual(vm0.verdict.maxScore, 1000);
assert.strictEqual(vm0.verdict.tierBand, 'Hall of Fame');
assert.strictEqual(vm0.leagueRecords.length, 8);
assert.strictEqual(vm0.clubHonours.length, 8);
assert.strictEqual(vm0.clubLegends.length, 5);
assert.strictEqual(vm0.shareCard.width, 1200);
assert.strictEqual(vm0.shareCard.height, 630);
assert.strictEqual(vm0.canFinishCareer, true);

// 2. Mount, generate 1200x630 PNG card, open dossier, navigate archive/finish/home
const navs = [];
const container = { dataset: {} };
const mounted = mountCareerFinale(container, {
  onNavigate(route) { navs.push(route); },
});

mounted.dispatch({ type: 'GENERATE_LEGACY_CARD' });
assert.strictEqual(mounted.getViewModel().shareCard.dataUrl, 'data:image/png;base64,FAKE_1200X630_PNG');

mounted.dispatch({ type: 'OPEN_PLAYER_DOSSIER', playerId: 11 });
assert.ok(dispatches.some((d) => d[0] === 'player' && d[1][0] === 11));

mounted.dispatch({ type: 'OPEN_ARCHIVE' });
assert.strictEqual(navs[navs.length - 1], 'archive');

mounted.dispatch({ type: 'FINISH_CAREER' });
assert.strictEqual(navs[navs.length - 1], 'finish');
assert.strictEqual(mounted.getViewModel().canFinishCareer, false);

mounted.dispatch({ type: 'RETURN_HOME' });
assert.strictEqual(navs[navs.length - 1], 'home');

console.log('ALL_CAREER_FINALE_RUNTIME_CHECKS_PASSED');
"""


class CareerFinaleAdapterContractTests(unittest.TestCase):
    def test_contract_adapter_and_build_scripts_exist(self):
        for p in (CONTRACT_PATH, ADAPTER_PATH, MOUNT_PATH, BUILD_SCRIPT):
            self.assertTrue(p.exists(), f"Missing expected 10.12 file: {p}")

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        for token in (
            "maxScore: 1000;",
            "GENERATE_LEGACY_CARD",
            "OPEN_ARCHIVE",
            "FINISH_CAREER",
            "RETURN_HOME",
            "width: 1200;",
            "height: 630;",
        ):
            self.assertIn(token, ts)

    def test_node_runtime_simulation(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS, str(ADAPTER_PATH), str(MOUNT_PATH)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"Node runtime failed:\n{proc.stderr}\n{proc.stdout}")
        self.assertIn("ALL_CAREER_FINALE_RUNTIME_CHECKS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
