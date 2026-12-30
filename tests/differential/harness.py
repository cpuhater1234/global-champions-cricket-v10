"""Phase 1 differential replay harness (smoke tier).

Drives the reference build through tests/full.py entry points under
pinned Date.now/Math.random, records normalized outputs, and compares
against immutable goldens in tests/golden/. Regenerating goldens
requires explicit approval: GCC_REGEN_GOLDEN=1.

Smoke tier (check.sh): seed alpha twice (byte-identical) + beta once
(differs only in seeded fields). Full tier: GCC_DIFF_FULL=1 runs all
seeds. Reference hash is verified; refuse to run if it differs.
"""
import hashlib, http.server, json, os, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from normalize import canonical, normalize  # noqa: E402

CFG = json.loads((HERE / 'seeds.json').read_text())
ALLOW = json.loads((HERE / 'allowlist.json').read_text())
GAME = ROOT / CFG['reference']
digest = hashlib.sha256(GAME.read_bytes()).hexdigest()
assert digest == CFG['reference_sha256'], f'reference hash differs: {digest}'


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/':
            self.send_error(404); return
        body = GAME.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers(); self.wfile.write(body)


def run_seed(browser, url, seed):
    inject = (HERE / 'inject.js').read_text() \
        .replace('__EPOCH__', str(seed['epoch'])) \
        .replace('__RNG_SEED__', str(seed['rng_seed']))
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.add_init_script(inject)
    page.goto(url)
    page.wait_for_function(
        "()=>window.GCC&&GCC.state&&"
        "typeof window.GCC8?.read?.storageReady==='function'&&"
        "GCC8.read.storageReady()",
        timeout=15000)
    for t in ['New career', 'Meet the franchises', 'Reveal All', 'Choose your club']:
        page.get_by_role('button', name=t).first.click(timeout=10000)
        page.wait_for_timeout(240)
    out = page.evaluate((HERE / 'scenario.js').read_text())
    page.close()
    assert not errors, errors
    assert out['schedule'] == 14 and out['round'] == 14, out
    assert len(out['results']) == 14 and len(out['xi']) == 11, out
    return out


def main():
    from playwright.sync_api import sync_playwright
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    seeds = CFG['seeds'] if os.environ.get('GCC_DIFF_FULL') else CFG['seeds'][:2]
    t0 = time.time()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                              args=['--no-sandbox'])
        runs = {}
        for seed in seeds:
            runs[seed['name']] = run_seed(b, url, seed)
        # Byte-identical rerun of first seed.
        again = run_seed(b, url, seeds[0])
        assert canonical(again) == canonical(runs[seeds[0]['name']]), \
            'same-seed rerun not byte-identical'
        b.close()
    # Different seeds differ only in seeded fields.
    a, c = normalize(runs[seeds[0]['name']]), normalize(runs[seeds[1]['name']])
    assert a != c, 'different seeds produced identical output'
    for k in a:
        if a[k] != c.get(k):
            assert k in ALLOW['seeded_fields'], f'unseeded field differs: {k}'
    # Goldens (immutable without explicit approval).
    for name, out in runs.items():
        golden = ROOT / 'tests' / 'golden' / f'{name}.json'
        data = canonical(out)
        if os.environ.get('GCC_REGEN_GOLDEN') == '1':
            golden.parent.mkdir(exist_ok=True)
            golden.write_bytes(data)
        else:
            assert golden.exists(), f'missing golden {golden}'
            assert golden.read_bytes() == data, f'golden mismatch: {name}'
    print(f'differential OK seeds={[s["name"] for s in seeds]} '
          f'{time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
