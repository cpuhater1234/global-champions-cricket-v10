from pathlib import Path as P
import base64,json
w=P('.')
s=P('releases/playable/GCC-Unified.html').read_text(encoding='utf-8')
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
t=(w/'design/stitch/scorecard.html').read_text(encoding='utf-8')
css=(w/'src/styles/sc.css').read_text(encoding='utf-8')+t.split('<style>')[1].split('</style>')[0].replace(':root',':host')+"""
#root{display:flex;justify-content:center;align-items:center;width:100%;height:100%;padding:clamp(5px,2vw,24px);font:15px Inter,sans-serif;color:#f3efe5}
[role=dialog]{max-height:100%;overflow:auto;overscroll-behavior:contain}
[role=dialog]>*{flex-shrink:0}
[role=dialog]>header{position:sticky;top:0;z-index:3}
.grid-cols-2{grid-template-columns:repeat(2,minmax(0,1fr))}.scorecard-tab{overflow-wrap:anywhere}
button{min-height:44px;min-width:44px}
.material-symbols-outlined{font-family:sans-serif!important;text-align:center}
[role=tabpanel].hidden{display:none}
@media(max-width:600px){[role=dialog]>*{padding-inline:10px}nav{flex-wrap:wrap}nav button{flex:1;white-space:normal!important}h1{font-size:22px!important;line-height:1.1!important}}
"""
fonts=''
for family,weight,path in [('Inter','100 900','@fontsource-variable/inter/files/inter-latin-wght-normal.woff2')]+[('Barlow Condensed',str(i),f'@fontsource/barlow-condensed/files/barlow-condensed-latin-{i}-normal.woff2') for i in [600,700,800]]:
 fonts+='@font-face{font-family:"'+family+'";font-weight:'+weight+';src:url(data:font/woff2;base64,'+base64.b64encode((w/'node_modules'/path).read_bytes()).decode()+') format("woff2")}'
for folder in ['@fontsource-variable/inter','@fontsource/barlow-condensed']:
 fonts+='/*'+(w/'node_modules'/folder/'LICENSE').read_text(encoding='utf-8')+'*/'
js=t.split('<script>')[1].split('var DEFAULT_SEED_MODEL')[0]+"""global.GCCFullScorecard={FullScorecardModal,mountFullScorecard};})(window);"""
js=js.replace('document.activeElement','root.getRootNode().activeElement').replace('document.addEventListener','root.addEventListener').replace('document.removeEventListener','root.removeEventListener').replace('>close</span>','>×</span>').replace('>verified</span>','>✓</span>').replace('>info</span>','>ⓘ</span>').replace('This scorecard is from an earlier season summary without ball-by-ball','This scorecard has no ball-by-ball').replace('No scorecard data was provided by the engine adapter.','This scorecard is unavailable.')
(w/'tests/fixtures/seed.js').write_text('('+t.split('var DEFAULT_SEED_MODEL = ')[1].split(';\n')[0]+')', encoding='utf-8', newline='\n')
rep('</head>','''<style>#gcc104score{padding:0;border:none;background:transparent;margin:0;max-width:none;max-height:none;width:100%;height:100%;overflow:hidden}#gcc104score::backdrop{background:rgba(4,12,19,.8)}'''+fonts+'</style><script>window.gccScoreCSS='+json.dumps(css)+';'+js+(w/'src/adapters/scorecard.js').read_text(encoding='utf-8')+'</script></head>')
rep('Unified 10.3 / 14+8','Unified 10.4 / Scorecard')
rep('d.history.push(record);d.archivedYears','record.scorecards=window.GCCScorecards.archive(state);d.history.push(record);d.archivedYears')
rep('X.archiveSeasonData=h=>({year:h.year,','X.archiveSeasonData=h=>({year:h.year,cards:(h.scorecards||[]).map(e=>({id:e.matchId,label:e.card.roundLabel+" · "+e.card.matchTitle})),')
a='case"archiveSeason":return a.jsxs(P,{gap:"md",children:['
rep(a,a+'''i.cards?.length?i.cards.map(c=>a.jsx(Y,{onClick:()=>window.GCCScorecards.dispatch({type:"OPEN_SCORECARD",matchId:c.id}),children:c.label},c.id)):a.jsx("p",{children:"Individual scorecards were not saved for this season."}),''')
rep("return {round:f.round,ground:f.home.ground,next,won,noResult,result:!!r,","return {scoreAvailable:!!r?.scorecard,round:f.round,ground:f.home.ground,next,won,noResult,result:!!r,")
rep('children:A.status||"Upcoming"})]},A.round??I)','children:A.status||"Upcoming"}),A.scoreAvailable&&a.jsx(Y,{onClick:()=>q("scorecard",[A.round]),children:"Scorecard"})]},A.round??I)')
rep("actions:[...(done?[{label:'Final scorebook'","actions:[...(f.semis||[]).map((r,i)=>({label:'Semi '+(i+1)+' scorecard',action:'finalScorecard',args:['sf',i]})),...(done?[{label:'Final scorebook'")
rep("modal('Match scorecard',{kind:'scorebook',...X.matchScorecardData(r)},'scorecard');","const res=window.GCCScorecards.open(r);assert(res.ok,res.error);")
rep('  closeUtilityMenu();busy=true;const view=',"""  if(['scorecard','resultScorecard','finalScorecard'].includes(action)){try{fn(...args);return true;}catch(e){announce(e.message);return false;}}
  closeUtilityMenu();busy=true;const view=""")
rep('onClick:()=>q("resultScorecard",[])','onClick:()=>t.nextAction==="review"?q("finalScorecard",["gf",0]):q("resultScorecard",[])')
P('releases/playable/GCC-Unified-10.4.html').write_text(s, encoding='utf-8', newline='\n')
