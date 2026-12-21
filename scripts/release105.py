from pathlib import Path
import json,os,re,subprocess
t=Path('design/stitch/finals.html').read_text(encoding='utf-8')
s=Path('releases/playable/GCC-10.5-XI-preview.html').read_text(encoding='utf-8')
cfg=t.split('id="tailwind-config">')[1].split('</script>')[0]
Path('.cache/finals.cjs').write_text(cfg+"\nmodule.exports.content=['./design/stitch/finals.html'];",encoding='utf-8', newline='\n')
css=subprocess.check_output([str(Path('node_modules/.bin') / ('tailwindcss.cmd' if os.name == 'nt' else 'tailwindcss')),'-c','.cache/finals.cjs','-i','src/styles/base.css','--minify']).decode()
css+=t.split('<style>')[1].split('</style>')[0].replace(':root',':host')+"""
:host{display:block;width:100%;min-width:0;color:#f3efe5;font:15px/1.45 Inter,sans-serif}
button{min-height:44px;min-width:44px}
button:focus-visible{outline:3px solid currentColor;outline-offset:2px}
section,aside,article,main,main div{min-width:0}
article .truncate{white-space:normal;overflow-wrap:anywhere} article .shrink-0.tabular-nums{flex-direction:column;align-items:flex-end;gap:2px} article{height:auto!important}
@media(max-width:600px){main.p-gutter-xl,article,header.px-gutter-xl{padding:12px!important} .broadcast-hero{padding:14px} }
"""
js=t[t.index('(function (global)'):t.index('var DEFAULT_SEED_MODEL')]+t[t.index('global.GCCFinalsBracket ='):t.index("var root = document.getElementById")]+ '})(window);'
logo=re.search('src="(data:image/png;base64,[^"]+)',js)[1]
js=re.sub('src="(?:https://|data:image)[^"]+"','src="\' + global.finalsLogo + \'"',js)
js=js.replace("model.userOutcome || (qualified ? 'active' : 'non_qualifier')","model.userOutcome").replace('Top-4 finals bracket data unavailable from engine adapter.', 'Finals bracket unavailable.').replace('Awaiting engine action','Awaiting next match')
js=js.replace("Road to the final unavailable from engine adapter.","Semi-final results will appear here.").replace("Waiting for engine FinalsViewModel.","Loading the finals bracket…").replace("No FinalsViewModel was provided by the engine host.","Finals fixtures are unavailable.").replace("Semi-final fixtures unavailable from engine.","Semi-final fixtures unavailable.")
assert 'https://' not in js
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep('</head>','<script>window.finalsLogo='+json.dumps(logo)+';window.finalsCSS='+json.dumps(css)+';'+js+'</script></head>')
rep('10.5 engineering preview / Finals XI','Unified 10.5 / Finals')
# Keep CPU resolution intact. Show its completed bracket before review.
rep('G.resolveCpuFinalsOffscreen?.();return G.openSeasonReview()',"""G.resolveCpuFinalsOffscreen?.();if(state.finals){specialGo('finals');return}return G.openSeasonReview()""")
rep("'Enter finals':'Review the season'","'Enter finals':'View finals'")
start=s.index('function k0({props:e})')
s=s[:start]+Path('src/adapters/finalsMount.js').read_text(encoding='utf-8')+s[s.index('function I0(',start):]
Path('releases/playable/GCC-Unified-10.5.html').write_text(s,encoding='utf-8', newline='\n')
