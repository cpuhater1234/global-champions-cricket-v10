"""Normalization: canonical key order, NRR rounded to 3dp, volatile
fields stripped per allowlist.json. Output is byte-stable JSON."""
import json
from pathlib import Path

ALLOW = json.loads((Path(__file__).parent / 'allowlist.json').read_text())


def normalize(obj):
    if isinstance(obj, dict):
        return {k: normalize(v) for k, v in sorted(obj.items())
                if k not in ALLOW['strip_fields']}
    if isinstance(obj, list):
        return [normalize(v) for v in obj]
    if isinstance(obj, float):
        return round(obj, ALLOW['float_round_dp'])
    return obj


def canonical(obj) -> bytes:
    return (json.dumps(normalize(obj), sort_keys=True,
                       separators=(',', ':')) + '\n').encode()
