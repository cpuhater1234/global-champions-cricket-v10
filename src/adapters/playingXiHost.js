function T0({props:e}){
  const ref=N.useRef(null),handle=N.useRef(null);
  const signature=JSON.stringify(e);
  N.useLayoutEffect(()=>{
    const host=ref.current;
    if(!host||!window.GCCPlayingXI)return;
    const shadow=host.shadowRoot||host.attachShadow({mode:'open'});
    if(!handle.current){
      const style=document.createElement('style');
      style.setAttribute('data-playing-xi-style','');
      style.textContent=window.playingXiCSS||'';
      const root=document.createElement('div');
      root.className='gccPlayingXiHost';
      root.tabIndex=-1;
      shadow.replaceChildren(style,root);
      handle.current=window.GCCPlayingXI.mountPlayingXI(root,{shadowRoot:shadow,mode:'live'});
    }else{
      handle.current.refresh();
    }
  },[signature]);
  N.useLayoutEffect(()=>()=>{handle.current?.destroy();handle.current=null;},[]);
  return a.jsx('div',{ref,id:'gcc-playing-xi'});
}
