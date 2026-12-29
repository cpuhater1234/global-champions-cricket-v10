import os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
HTML=ROOT/'releases/playable/GCC-Unified-10.37.html'
s=HTML.read_text()
assert 'r?.inningsNumber>=2||r?.target>0?["CRR","REQ","SR"]:["CRR","SR"]' in s
assert s.count('icon:"stumps"')==1 and 'title:"Fall of Wickets",icon:"stumps"' in s
assert 'name:"stumps",size:18' in s  # moment banner kept
assert 'function safeStorageSet' in s
assert '#g8icon-' not in s and 'gxi-metric-strip' in s
assert 'stroke-width="1.25" stroke-linecap="butt" stroke-linejoin="miter" class="gxi-arrow"' in s
out=ROOT/'docs/quick-10.37'; out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    kw={'executable_path':os.environ['CHROMIUM']} if os.environ.get('CHROMIUM') else {}
    b=p.chromium.launch(**kw); page=b.new_page(viewport={'width':1280,'height':900})
    errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(HTML.as_uri()); page.wait_for_timeout(1200)
    page.screenshot(path=str(out/'01-title.jpg'),type='jpeg',quality=85)
    assert not errs,errs
    b.close()
print('quick_1037 OK')
