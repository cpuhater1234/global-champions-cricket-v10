from pathlib import Path as P

w = P('.')
base_path = w / 'releases' / 'playable' / 'GCC-Unified-10.18.html'
out_path = w / 'releases' / 'playable' / 'GCC-Unified-10.19.html'

s = base_path.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


rep('Unified 10.18 / Live Route Bridge / Finals', 'Unified 10.19 / Corrupt Save Fix')

# Corrupt-save fix: distinguish corrupt/unreadable stored save from no save.
rep(
    "let stored=imported||rawStoredSave();let save=null;if(stored){try{const parsed=decodeCareer(stored.raw);if(validSave(parsed))save=parsed;}catch{}}if(!save&&!imported&&checkpointValidRaw){try{const parsed=decodeCareer(checkpointValidRaw);if(validSave(parsed)){save=parsed;safeStorageSet(SAVE_KEY,checkpointValidRaw);}}catch{}}if(!save){if(status)status.textContent='';base.toast('No dynasty save found');return false}",
    "let stored=imported||rawStoredSave();let save=null;let storedCorrupt=false;if(stored){try{const parsed=decodeCareer(stored.raw);if(validSave(parsed))save=parsed;else storedCorrupt=true;}catch{storedCorrupt=true}}if(!save&&!imported&&checkpointValidRaw){try{const parsed=decodeCareer(checkpointValidRaw);if(validSave(parsed)){save=parsed;safeStorageSet(SAVE_KEY,checkpointValidRaw);}}catch{}}if(!save){if(status)status.textContent='';base.toast(storedCorrupt?'Saved career could not be loaded':'No dynasty save found');return false}",
)

rep(
    "assert((recovery?read.resolveRecovery(useCheckpoint):D.resumeSave())===true,'That career could not be loaded. Your saved progress has been kept.');",
    """const ok=(recovery?read.resolveRecovery(useCheckpoint):D.resumeSave())===true;
if(!ok&&typeof document!=='undefined'){
  document.getElementById('gccLoadError')?.remove();
  const el=document.createElement('div');
  el.id='gccLoadError';
  el.setAttribute('role','alert');
  el.textContent='This saved career could not be read. Choose New career to start again.';
  el.style.cssText='position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:9999;max-width:92vw;width:max-content;box-sizing:border-box;padding:12px 16px;border-radius:10px;background:#7f1d1d;color:#fff;font:600 14px/1.35 system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.35);text-align:center;cursor:pointer;';
  el.addEventListener('click',()=>el.remove());
  document.body.appendChild(el);
  setTimeout(()=>{if(el.isConnected)el.remove();},9000);
}
assert(ok,'That career could not be loaded. Your saved progress has been kept.');"""
)

out_path.write_text(s, encoding='utf-8', newline='\n')
