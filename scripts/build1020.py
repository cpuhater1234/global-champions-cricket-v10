from pathlib import Path as P
import re

s = P('releases/playable/GCC-Unified-10.19.html').read_text(encoding='utf-8')

# Strip the 12 unused embedded templates.
for name in 'Offseason Draft PlayingXI SeasonHub LiveMatchday MatchResult CareerFinale PlayerDossier FullScorecard TradePreMatch ConfirmationsGuides EarlyScreens'.split():
    pat = re.compile(rf'window\.gcc{name}Template="(?:[^"\\]|\\.)*";?')
    assert len(pat.findall(s)) == 1, name
    s = pat.sub('', s)

# The load error is already announced through #g8feedback.
role = re.compile(r"\s*el\.setAttribute\('role','alert'\);")
assert len(role.findall(s)) == 1
s = role.sub('', s)

old = 'Unified 10.19 / Corrupt Save Fix'
assert s.count(old) == 1
s = s.replace(old, 'Unified 10.20 / Slim & Harden')

P('releases/playable/GCC-Unified-10.20.html').write_text(s, encoding='utf-8', newline='\n')
