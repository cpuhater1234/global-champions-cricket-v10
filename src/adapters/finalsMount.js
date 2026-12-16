function k0(){
 const ref=N.useRef(null);
 const model=window.GCCFinals.getViewModel();
 N.useLayoutEffect(()=>{
  const host=ref.current;
  const shadow=host.shadowRoot||host.attachShadow({mode:'open'});
  const style=document.createElement('style'),root=document.createElement('div');
  style.textContent=window.finalsCSS;
  root.className='pitch-backdrop';
  shadow.replaceChildren(style,root);
  const screen=window.GCCFinalsBracket.mountFinalsBracket(root,{model,onAction:window.GCCFinals.dispatch});
  return ()=>screen.destroy();
 },[JSON.stringify(model)]);
 return a.jsx('div',{ref,id:'gcc-finals'});
}
