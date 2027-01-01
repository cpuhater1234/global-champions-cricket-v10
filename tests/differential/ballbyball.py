"""Ball-by-ball capture proof against the frozen 10.55 reference.

Proves, for seed alpha on playwright==1.55.0 (CI version):
(a) two same-seed runs produce byte-identical event streams;
(b) a separate replay path consuming only the captured events
    reproduces the final match state of the round-level harness
    (tests/golden/alpha.json), and the capture run's summary equals
    that golden byte-for-byte (instrumentation does not perturb play).

Standalone (not in check.sh): python tests/differential/ballbyball.py
"""
import hashlib, http.server, json, os, sys, threading, time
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
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/':
            self.send_error(404); return
        body = GAME.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers(); self.wfile.write(body)


def run_capture(browser, url, seed):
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
    out = page.evaluate((HERE / 'capture.js').read_text())
    page.close()
    assert not errors, errors
    return out


def replay(events):
    """Separate replay path: events only, no engine. Recompute each
    innings' final [total, wickets, balls] and delivery count."""
    innings = {}
    for e in events:
        key = (e['round'], e['side'])
        st = innings.setdefault(key, {'total': 0, 'wickets': 0,
                                      'balls': 0, 'deliveries': 0})
        st['total'] += e['runs']
        st['wickets'] += 1 if e['wicket'] else 0
        st['balls'] += 1 if e['legal'] else 0
        st['deliveries'] += 1
        # Cumulative fields in the stream must agree with replay so far.
        assert e['total'] == st['total'], (key, e, st)
        assert e['wickets'] == st['wickets'], (key, e, st)
        assert e['balls'] == st['balls'], (key, e, st)
    return innings


def main():
    from importlib.metadata import version as pkg_version
    from playwright.sync_api import sync_playwright
    version = pkg_version('playwright')
    assert version == '1.55.0', f'playwright {version}, need 1.55.0 (CI)'
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    seed = CFG['seeds'][0]
    t0 = time.time()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                              args=['--no-sandbox'])
        first = run_capture(b, url, seed)
        second = run_capture(b, url, seed)
        b.close()
    # (a) Byte-identical event streams.
    stream = canonical(first['events'])
    assert stream == canonical(second['events']), \
        'same-seed event streams differ'
    assert len(first['events']) > 1000, len(first['events'])
    # Instrumentation must not perturb gameplay: summary == golden.
    golden = (ROOT / 'tests' / 'golden' / f"{seed['name']}.json").read_bytes()
    assert canonical(first['summary']) == golden, \
        'capture summary differs from round-level golden'
    # (b) Replay from events reproduces final match state.
    innings = replay(first['events'])
    summary = json.loads(golden)
    for i, r in enumerate(summary['results']):
        for side, field in [('home', 'homeInnings'), ('away', 'awayInnings')]:
            st = innings[(i + 1, side)]
            assert [st['total'], st['wickets'], st['balls']] == r[field], \
                (side, st, r)
        home = innings[(i + 1, 'home')]
        assert home['deliveries'] == r['deliveries'], (home, r)
        # Winner by totals where decisive (ties/super overs excluded).
        away = innings[(i + 1, 'away')]
        if home['total'] != away['total']:
            expect = r['home'] if home['total'] > away['total'] else r['away']
            assert r['winner'] == expect, (r, home, away)
    print(f"ballbyball OK seed={seed['name']} events={len(first['events'])} "
          f"stream_sha256={hashlib.sha256(stream).hexdigest()} "
          f"playwright={version} {time.time()-t0:.1f}s")


if __name__ == '__main__':
    main()
