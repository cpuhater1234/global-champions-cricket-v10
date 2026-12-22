from pathlib import Path as P

s = P('releases/playable/GCC-Unified-10.23.html').read_text(encoding='utf-8')

def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a, s.count(a))
    s = s.replace(a, b)

rep(''' return {plan,minutes,allocationFor,describe,equalAllocation};''',
''' function describeText(overs){
  const info=describe(overs);
  return info&&Number.isInteger(info.overs)?\\`Reduced to \\${info.overs} overs\\`:null;
 }
 return {plan,minutes,allocationFor,describe,describeText,equalAllocation};''')
rep('conditions:window.GCC8_LIVE_RAIN.describe(', 'conditions:window.GCC8_LIVE_RAIN.describeText(', 2)
rep('conditions=fx?window.GCC8_LIVE_RAIN.describe(', 'conditions=fx?window.GCC8_LIVE_RAIN.describeText(')
rep('Unified 10.23 / Visible Toasts', 'Unified 10.24 / Reduced Overs Copy')
P('releases/playable/GCC-Unified-10.24.html').write_text(s, encoding='utf-8', newline='\n')
