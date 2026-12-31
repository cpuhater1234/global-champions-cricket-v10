"""v10.54 XI jitter inputs regression.

Extracts the recommended-XI jitter snippet from the shipped 10.54 build and
shows that changing each of career seed, weather seed, year, club abbreviation
and player ID changes the jitter score.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.54.html'
html = GAME.read_text(encoding='utf-8')

start = 'const xiCareerSeed='
end = 'const xiScore=p=>(p.overall||70)+xiJitter(p.id);'
assert html.count(start) == 1, 'xiCareerSeed snippet count != 1'
assert html.count(end) == 1, 'xiScore snippet count != 1'
snippet = html[html.index(start):html.index(end) + len(end)]
for token in ('xiCareerSeed', 'xiWeatherSeed', 'xiSeason', 'xiClub',
              'xiJitter', 'xiScore'):
    assert token in snippet, f'missing {token} in 10.54 jitter snippet'

js = """
const snippet = %s;
const make = state => {
  const xiJitter = new Function('state', snippet + '; return xiJitter;')(state);
  return xiJitter;
};
const baseline = {
  dynasty: { careerModel: { seed: 123456789 } },
  weatherSeed: 987654321,
  seed: 555,
  year: 2012,
  userClub: { abbr: 'LON' },
};
const id = 104;
const overall = 82;
const score = (state, playerId) => overall + make(state)(playerId);
const baseJitter = make(baseline)(id);
const baseScore = score(baseline, id);
if (score(baseline, id) !== baseScore) throw new Error('same input unstable');
const clone = () => JSON.parse(JSON.stringify(baseline));
const variants = [];
const add = (field, value, mutate) => {
  const state = clone();
  mutate(state);
  const jitter = make(state)(id);
  const s = score(state, id);
  variants.push({ field, value, jitter, score: s, differs: s !== baseScore });
};
for (const v of [123456788, 1, 42]) {
  add('careerSeed', v, s => { s.dynasty.careerModel.seed = v; });
}
for (const v of [987654320, 1, 42]) {
  add('weatherSeed', v, s => { s.weatherSeed = v; });
}
for (const v of [2013, 2008]) {
  add('year', v, s => { s.year = v; });
}
for (const v of ['SYD', 'MUM']) {
  add('club', v, s => { s.userClub.abbr = v; });
}
for (const v of [105, 63, 209]) {
  const jitter = make(baseline)(v);
  const s = score(baseline, v);
  variants.push({ field: 'playerId', value: v, jitter, score: s,
                  differs: s !== baseScore });
}
process.stdout.write(JSON.stringify({ baseJitter, baseScore, variants }));
""" % json.dumps(snippet)

result = subprocess.run(['node'], input=js, text=True, capture_output=True)
if result.returncode != 0:
    raise SystemExit('node failed: ' + result.stderr.strip())
data = json.loads(result.stdout)
fields = ('careerSeed', 'weatherSeed', 'year', 'club', 'playerId')
failures = []
for field in fields:
    rows = [v for v in data['variants'] if v['field'] == field]
    if not rows:
        failures.append(f'no variants for {field}')
    for row in rows:
        if not row['differs']:
            failures.append(
                f'{field}={row["value"]} kept score {row["score"]}')
if failures:
    print('xi_jitter_fields_1054 FAIL')
    for failure in failures:
        print(' -', failure)
    raise SystemExit(1)
print('xi_jitter_fields_1054 OK')
print(f'base score={data["baseScore"]:.6f} jitter={data["baseJitter"]:.6f}')
for field in fields:
    rows = [v for v in data['variants'] if v['field'] == field]
    print(field, ', '.join(
        f'{row["value"]}:{row["score"]:.6f}' for row in rows))
