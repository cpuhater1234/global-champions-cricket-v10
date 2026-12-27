"""v10.45 Phase 6 slice 1 + PR #25 pill remainder."""
import os
from playwright.sync_api import sync_playwright
URL='file://'+os.path.abspath('releases/playable/GCC-Unified-10.45.html')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1280,'height':900})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(URL,wait_until='domcontentloaded');page.wait_for_timeout(800)
    out=page.evaluate("""()=>{const r=window.GCC_ROUTE_REGISTRY,g=window.GCCRoutes;
      return {routes:g.list(),alias:g.resolveRoute('dynasty'),
        unknown:g.dispatch('nope',{}),frozen:Object.isFrozen(r.routes),
        season:g.has('season'),team:g.has('team')}}""")
    assert len(out['routes'])==15,out
    assert out['alias']=='season' and out['frozen'],out
    assert out['unknown']['ok'] is False,out
    # pill: computed border on probe inside XI shadow if present, else static
    html=open('releases/playable/GCC-Unified-10.45.html',encoding='utf-8').read()
    assert 'border:1px solid var(--gcc-semantic-positive);border-radius:999px' in html
    assert not errs,errs
    b.close()
print('phase6_1045 OK',out)
