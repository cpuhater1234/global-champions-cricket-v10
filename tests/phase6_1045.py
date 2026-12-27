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
    # automatic route tracking: real host navigation (button clicks,
    # no manual sync()) must move lastRoute title -> chooseClub
    # (home -> story alias title -> leagueDraw alias chooseClub).
    page.wait_for_function("window.GCC8 && window.GCC8._routeBridge1045_dispatch")
    before=page.evaluate("window.GCCRoutes.lastRoute")
    assert before=='title',before
    page.get_by_role('button',name='New career').first.click(timeout=10000)
    page.get_by_role('button',name='Meet the franchises').first.click(timeout=10000)
    page.wait_for_function("window.GCCRoutes.lastRoute==='chooseClub'",timeout=10000)
    after=page.evaluate("""()=>({route:window.GCCRoutes.lastRoute,
      view:window.GCC8.ui.view,
      vm:window.GCCRoutes.lastViewModel!==undefined})""")
    assert after['route']=='chooseClub' and after['route']!=before,after
    # registry entries deep-frozen (validation cannot be mutated)
    mut=page.evaluate("""()=>{const e=window.GCC_ROUTE_REGISTRY.routes.season;
      try{e[0]='Hacked';}catch(_){}
      return {frozen:Object.isFrozen(e),first:e[0],
        proto:window.GCCRoutes.resolveRoute('constructor'),
        hasProto:window.GCCRoutes.has('constructor')}}""")
    assert mut=={'frozen':True,'first':'GCCSeasonHub','proto':'constructor','hasProto':False},mut
    # pill: rendered computed style inside a shadow root using shipped CSS
    pill=page.evaluate("""()=>{const host=document.createElement('div');
      document.body.appendChild(host);const sh=host.attachShadow({mode:'open'});
      sh.innerHTML='<style>'+(window.playingXiCSS||'')+'</style>'+
        '<span class="gxi-form-positive">In form</span>';
      const cs=getComputedStyle(sh.querySelector('.gxi-form-positive'));
      return {w:cs.borderTopWidth,style:cs.borderTopStyle,
        radius:cs.borderTopLeftRadius,pad:cs.paddingLeft}}""")
    assert pill['w']=='1px' and pill['style']=='solid',pill
    assert pill['radius']=='999px' and pill['pad']=='8px',pill
    assert not errs,errs
    b.close()
print('phase6_1045 OK',out)
