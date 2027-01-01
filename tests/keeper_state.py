import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "src" / "keeperState.js"

NODE = r"""
const api = require(process.argv[1]);
const cases = JSON.parse(process.argv[2]);
const result = cases.map((c) =>
  api.keeperView(c.natural, c.emergency, c.recognised));
process.stdout.write(JSON.stringify(result));
"""

cases = [
    {"natural": {"name": "Brett Lee"}, "emergency": None,
     "recognised": True},
    {"natural": None, "emergency": {"name": "Brett Lee", "keeping": 11},
     "recognised": False},
    {"natural": None, "emergency": None, "recognised": False},
    {"natural": None, "emergency": None, "recognised": None},
    {"natural": None, "emergency": None, "recognised": True},
]

proc = subprocess.run(
    ["node", "-e", NODE, str(MODULE), json.dumps(cases)],
    check=True,
    capture_output=True,
    text=True,
)
views = json.loads(proc.stdout)

assert views[0]["state"] == "natural"
assert views[0]["pillText"] == "WK: Brett Lee"
assert views[0]["rowTag"] is True
assert views[1]["state"] == "emergency"
assert views[1]["pillText"] == "Emergency WK: Brett Lee"
assert views[1]["keeperLabel"] == "Emergency WK · WK rating 11/100"
assert views[1]["rowTag"] is False
assert views[2]["state"] == "none"
assert views[2]["pillText"] == "No keeper"
assert views[3]["state"] == "unknown"
assert views[3]["pillText"] == "Keeper unavailable"
assert views[3]["keeperLabel"] == "Keeper check unavailable"
assert views[4]["state"] == "unknown"
assert views[4]["pillText"] == "Keeper unavailable"
assert views[4]["keeperLabel"] == "Keeper check unavailable"

print("keeper_state four-state tests OK")
