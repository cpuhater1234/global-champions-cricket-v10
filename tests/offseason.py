import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "src" / "adapters" / "offseason.js"
CONTRACT_PATH = ROOT / "contracts" / "OffseasonViewModel.ts"


class OffseasonAdapterContractTests(unittest.TestCase):
    def test_contract_and_adapter_exist(self):
        self.assertTrue(CONTRACT_PATH.exists(), "contracts/OffseasonViewModel.ts missing")
        self.assertTrue(ADAPTER_PATH.exists(), "src/adapters/offseason.js missing")

    def test_contract_rules_enforced_in_adapter(self):
        src = ADAPTER_PATH.read_text(encoding="utf-8")
        # 5 phases and @04 Draft Room handoff
        for phase in ("'market'", "'lottery'", "'draft'", "'cuts'", "'ready'"):
            self.assertIn(phase, src)
        self.assertIn("routesTo: '@04'", src)

        # Departure & cut rules (uncapped retirements, 4 voluntary departures, 2 cuts, 15 squad)
        self.assertIn("MAX_VOLUNTARY_DEPARTURES = 4", src)
        self.assertIn("MAX_VOLUNTARY_CUTS = 2", src)
        self.assertIn("SQUAD_LIMIT = 15", src)

        # Explicit rejection of ADVANCE_SEASON and confirmation gate for draft draw
        self.assertIn("ADVANCE_SEASON", src)
        self.assertIn("REQUEST_DRAFT_DRAW", src)
        self.assertIn("KEEP_SQUAD", src)

        # Unavailable fallbacks and error-only saveStatus
        self.assertIn("'legacy-save'", src)
        self.assertIn("'post-reset'", src)
        self.assertIn("saveStatus", src)

    def test_typescript_contract_declarations(self):
        ts = CONTRACT_PATH.read_text(encoding="utf-8")
        self.assertIn("playerId: number;", ts)
        self.assertIn("pickGuide: PickGuide | null;", ts)
        self.assertIn("powerplay: string;", ts)
        self.assertIn("middle: string;", ts)
        self.assertIn("death: string;", ts)
        self.assertIn("recordedChanges: string[];", ts)
        self.assertNotIn("ADVANCE_SEASON", ts)


if __name__ == "__main__":
    unittest.main()
