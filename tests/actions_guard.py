"""Actions storage/minutes guard.

Account Actions storage hit 100% of the Free 0.5 GB allowance
(2026-12-28). This repo's verify workflow uploads no artifacts, so
the blowout cannot come from here today; this guard keeps it that
way: any future actions/upload-artifact step must set
retention-days <= 7, workflow permissions stay read-only, a
timeout stays set, and superseded PR runs are cancelled instead
of burning minutes/logs to completion.
"""
import re
from pathlib import Path

wf = Path('.github/workflows/verify.yml').read_text(encoding='utf-8')

assert 'permissions:' in wf and 'contents: read' in wf, \
    'workflow permissions must stay contents: read'
assert re.search(r'timeout-minutes:\s*\d+', wf), 'timeout-minutes missing'
assert 'concurrency:' in wf and 'cancel-in-progress:' in wf, \
    'concurrency cancel for superseded runs missing'

uploads = [m.start() for m in re.finditer(r'actions/upload-artifact', wf)]
for pos in uploads:
    window = wf[pos:pos + 600]
    m = re.search(r'retention-days:\s*(\d+)', window)
    assert m, 'upload-artifact without retention-days'
    assert int(m.group(1)) <= 7, \
        f'artifact retention {m.group(1)}d exceeds 7d guard'

print(f'actions_guard OK (upload-artifact steps: {len(uploads)})')
