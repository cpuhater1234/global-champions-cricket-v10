/* Phase 6 slice 1: bridge reads GCC_ROUTE_REGISTRY data; no route
   table hard-coded here. Falls back to scorecard legacy global. */
(function(){const reg=window.GCC_ROUTE_REGISTRY;if(!reg)return;
function norm(raw){if(typeof raw!=='string')return null;const t=raw.trim();
 if(!t||t.length>40||!/^[a-zA-Z0-9_-]+$/.test(t))return null;
 return Object.prototype.hasOwnProperty.call(reg.aliases,t)?reg.aliases[t]:t;}
function mod(route){const k=norm(route),e=k&&Object.prototype.hasOwnProperty.call(reg.routes,k)?reg.routes[k]:null;if(!e)return null;
 let m=window[e[0]];if(e[1])m=m&&m[e[1]];
 if(!m&&k==='scorecard')m=window.GCCScorecards;return m||null;}
let last=null,vm=null;
const api={list:()=>Object.keys(reg.routes),resolveRoute:norm,
 has:r=>Boolean(mod(r)),
 getViewModel(r,s){const m=mod(r);if(!m)return null;
  const b=typeof m.getViewModel==='function'?m.getViewModel:
   m[Object.keys(m).find(k=>/^build.+ViewModel$/.test(k)&&typeof m[k]==='function')];
  return b?b.call(m,s):null;},
 dispatch(r,a,s){const k=norm(r),m=mod(k);
  if(!m)return{ok:false,error:'Unknown route: '+r};
  const d=typeof m.dispatch==='function'?m.dispatch:
   m[Object.keys(m).find(x=>/^dispatch.+Action$/.test(x)&&typeof m[x]==='function')];
  return d?d.call(m,a,s):{ok:false,error:'No dispatcher for route: '+k};},
 sync(x){const raw=x||window.GCC8?.ui?.view||window.GCC?.state?.activeTab;
  const k=norm(raw);if(!k)return null;last=k;
  try{vm=api.has(k)?api.getViewModel(k):null;}
  catch(_){vm=null;}return vm??null;},
 get lastRoute(){return last;},set lastRoute(v){const n=norm(v);if(n)last=n;},
 get lastViewModel(){return vm;},set lastViewModel(v){vm=v??null;}};
 /* Old bridge poll reassigns window.GCCRoutes; pin registry bridge. */
 try{Object.defineProperty(window,'GCCRoutes',{configurable:true,
   get:()=>api,set:()=>{}});}catch(_){window.GCCRoutes=api;}
 function wrap(){const g8=window.GCC8;if(!g8||typeof g8!=='object')return false;
  let done=true;
  for(const name of['render','dispatch']){const flag='_routeBridge1045_'+name;
   if(typeof g8[name]==='function'){if(!g8[flag]){const orig=g8[name];
     g8[name]=function(...args){const out=orig.apply(this,args);
       try{api.sync();}catch(_){}return out;};g8[flag]=true;}}
   else done=false;}
  if(done){try{api.sync();}catch(_){}}return done;}
 if(!wrap()){let ticks=0;const timer=setInterval(()=>{ticks+=1;
   if(wrap()||ticks>=200)clearInterval(timer);},50);}
})();
