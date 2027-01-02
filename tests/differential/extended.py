"""Phase 5 extended differential harness.

Beyond round 14: finals, offseason (retirements/annual draft/cuts),
trades/recruitment reads, and a second full season, under the same
pinned Date.now/Math.random as harness.py against frozen 10.55.

Gate: two full runs per seed byte-identical (canonical JSON), zero
pageerrors, invariants per phase. Smoke tier (check.sh): seed alpha
twice. Full tier (GCC_DIFF_FULL=1): alpha + beta, each twice, and the
two seeds must differ. Goldens are untouched — this harness records
no golden; it proves determinism of the extended path itself.
"""
import hashlib, http.server, json, math, os, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from normalize import canonical  # noqa: E402

CFG = json.loads((HERE / 'seeds.json').read_text())
GAME = ROOT / CFG['reference']
digest = hashlib.sha256(GAME.read_bytes()).hexdigest()
assert digest == CFG['reference_sha256'], f'reference hash differs: {digest}'


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        body = GAME.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(body)


def is_number(v):
    # bool is a subclass of int: True/False must not pass as a
    # trade allowance/cap/value, and NaN/inf are not real values.
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def outcome_hash(out):
    # Exclude the seed itself: cross-seed hashes must prove the
    # outcomes differ, not merely that the seed field differs.
    return hashlib.sha256(canonical(
        {k: v for k, v in out.items() if k != 'seed'})).hexdigest()


def check_invariants(out):
    s1, off, s2 = out['season1'], out['offseason'], out['season2']
    assert not out['xiProblem'], out['xiProblem']
    assert s1['schedule'] == 14 and len(s1['results']) == 14, s1['round']
    assert all(r['winner'] for r in s1['results']), 'season1 winner missing'
    assert len(s1['table']) == 8, s1['table']
    assert s1['finals']['champion'], s1['finals']
    assert off['phases'][:4] == ['market', 'lottery', 'draft', 'cuts'], off
    assert off['phases'][-1] == 'ready', off['phases']
    assert off['history'] and off['history'][0]['year'] == s1['year'], off
    assert off['history'][0]['champion'] == s1['finals']['champion'], off
    assert off['year'] == s1['year'] + 1, off
    assert off['roster'] >= 11, off
    assert s2['year'] == off['year'] and len(s2['xi']) == 11, s2['year']
    assert not s2['xiProblem'], s2['xiProblem']
    assert s2['schedule'] == 14 and len(s2['results']) == 14, s2['round']
    assert all(r['winner'] for r in s2['results']), 'season2 winner missing'
    assert s2['finals']['champion'], s2['finals']
    assert is_number(out['trade']['allowance']), out['trade']
    assert is_number(out['trade']['cap']), out['trade']
    assert len(out['trade']['values']) == 11, out['trade']
    assert all(is_number(v) for v in out['trade']['values']), out['trade']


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
    for t in ['New career', 'Meet the franchises', 'Reveal All',
              'Choose your club']:
        page.get_by_role('button', name=t).first.click(timeout=10000)
        page.wait_for_timeout(240)
    out = page.evaluate((HERE / 'extended.js').read_text())
    page.close()
    assert not errors, errors
    assert out['seed'] is not None, out['seed']
    check_invariants(out)
    return out


def main():
    from playwright.sync_api import sync_playwright
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    seeds = CFG['seeds'][:2] if os.environ.get('GCC_DIFF_FULL') \
        else CFG['seeds'][:1]
    t0 = time.time()
    hashes = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                              args=['--no-sandbox'])
        for seed in seeds:
            first = run_seed(b, url, seed)
            second = run_seed(b, url, seed)
            assert canonical(first) == canonical(second), \
                f"extended same-seed rerun differs: {seed['name']}"
            hashes[seed['name']] = outcome_hash(first)
            print(f"extended {seed['name']} champion1="
                  f"{first['season1']['finals']['champion']} champion2="
                  f"{first['season2']['finals']['champion']} "
                  f"retired={first['offseason']['retired']} "
                  f"sha={hashes[seed['name']][:16]}")
        b.close()
    if len(hashes) > 1:
        assert len(set(hashes.values())) == len(hashes), \
            'different seeds produced identical extended output'
    print(f"extended OK seeds={[s['name'] for s in seeds]} "
          f"{time.time()-t0:.1f}s")


if __name__ == '__main__':
    main()
