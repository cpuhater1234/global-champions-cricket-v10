from pathlib import Path
s=Path('releases/playable/GCC-Unified-10.4.html').read_text(encoding='utf-8')
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("if(blockInvalidFinalsXI())return;const r=base.proceedPostSeason(...args);","if(state.finals){specialGo('finals');return;}const r=base.proceedPostSeason(...args);")
rep("if(s.regularSeasonPosition<=4&&read.xiProblem()){ui.teamReturn='season';G.go('team');setView('team');announce('Review availability and name your finals XI.');return;}G.proceedPostSeason();","G.proceedPostSeason();if(pendingFinalXI()&&read.xiProblem()){return finalsTeam();}")
rep(" function playFinal(){",""" function pendingFinalXI(){
  const f=s.finals;
  return !!(f&&(f.stage==='ready'?f.top.some(c=>c.abbr===own()):f.stage==='gf-ready'&&[f.gfPair.home,f.gfPair.away].some(c=>c.abbr===own())));
 }
 function finalsTeam(){ui.teamReturn='finals';ui.squadFilter='ALL';G.go('team');setView('team');announce('Review availability and name your finals XI.');}
 function playFinal(){if(pendingFinalXI()&&read.xiProblem())return finalsTeam();""")
rep("if(ui.teamReturn==='finals'&&s.finals){G.go('finals');","if(ui.teamReturn==='finals'){assert(pendingFinalXI(),'No pending finals fixture.');G.go('finals');")
rep("ui.teamReturn=savedUI.teamReturn;","ui.teamReturn=savedUI.view==='team'&&pendingFinalXI()?'finals':savedUI.teamReturn;")
rep("ui.teamReturn=from==='finals'?'finals':'season';","ui.teamReturn=ui.view==='finals'?'finals':'season';")
rep('Unified 10.4 / Scorecard','10.5 engineering preview / Finals XI')
rep('</head>','<script>'+Path('src/adapters/finals.js').read_text(encoding='utf-8')+'</script></head>')
Path('releases/playable/GCC-10.5-XI-preview.html').write_text(s, encoding='utf-8', newline='\n')
