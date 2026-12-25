"""Build GCC-Unified-10.36 from 10.35: Unified 25-icon sharp 1.25px system."""
from pathlib import Path
import hashlib
import re

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.35.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.36.html'
s = BASE.read_text(encoding='utf-8')


def rep(old, new, label=''):
    global s
    count = s.count(old)
    assert count == 1, f"{label or old[:70]}: expected 1 match, got {count}"
    s = s.replace(old, new, 1)


def replace_bm_rm_and_k():
    """Replace legacy filled Bm / rounded 2px Rm / K renderer with unified sharp 1.25px set."""
    global s
    start = s.find('const Bm={')
    end_marker = 'const Mm="_dialog_1xq57_14"'
    end = s.find(end_marker, start)
    assert start != -1 and end != -1, 'Could not locate Bm/Rm/K block'

    # Unified 25-icon set matching audited gcc_v1036_icons_full_sheet.html (1.25px, miter, butt)
    # Every bat/ball icon uses the user's exact locked bat & ball reference geometry.
    # No keeperGloves icon (keeper uses literal + on scorecards and WK pill in Playing XI).
    new_block = r'''const Bm={stumps:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M5.45 21.8V5.9a1.05 1.05 0 0 1 2.1 0v15.9z"}),a.jsx("path",{d:"M10.95 21.8V5.9a1.05 1.05 0 0 1 2.1 0v15.9z"}),a.jsx("path",{d:"M16.45 21.8V5.9a1.05 1.05 0 0 1 2.1 0v15.9z"}),a.jsx("path",{d:"M6.5 4.85V3.5H7.4"}),a.jsx("path",{d:"M11.1 3.5H12.9"}),a.jsx("path",{d:"M12 3.5V4.85"}),a.jsx("path",{d:"M16.6 3.5H17.5V4.85"}),a.jsx("rect",{x:"7.4",y:"2.3",width:"3.7",height:"2.4"}),a.jsx("path",{d:"M8.63 2.3v2.4"}),a.jsx("path",{d:"M9.87 2.3v2.4"}),a.jsx("rect",{x:"12.9",y:"2.3",width:"3.7",height:"2.4"}),a.jsx("path",{d:"M14.13 2.3v2.4"}),a.jsx("path",{d:"M15.37 2.3v2.4"})]}),bowled:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M4.8 21.8V7.2a1 1 0 0 1 2 0v14.6z"}),a.jsx("path",{d:"M17.2 21.8V7.2a1 1 0 0 1 2 0v14.6z"}),a.jsx("g",{transform:"translate(12,21.8) rotate(-19)",children:a.jsx("path",{d:"M-1 0V-14.6a1 1 0 0 1 2 0V0z"})}),a.jsxs("g",{transform:"translate(6.6,3.4) rotate(-28)",children:[a.jsx("rect",{x:"-1.9",y:"-1.1",width:"3.8",height:"2.2"}),a.jsx("path",{d:"M-0.6 -1.1v2.2"}),a.jsx("path",{d:"M0.6 -1.1v2.2"}),a.jsx("path",{d:"M-2.9 0h1"}),a.jsx("path",{d:"M1.9 0h1"})]}),a.jsxs("g",{transform:"translate(16.2,3.1) rotate(24)",children:[a.jsx("rect",{x:"-1.9",y:"-1.1",width:"3.8",height:"2.2"}),a.jsx("path",{d:"M-0.6 -1.1v2.2"}),a.jsx("path",{d:"M0.6 -1.1v2.2"}),a.jsx("path",{d:"M-2.9 0h1"}),a.jsx("path",{d:"M1.9 0h1"})]})]}),pitch:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M7.2 5.8h9.6l2.6 15.2H4.6z"}),a.jsx("path",{d:"M5.2 8.2h13.6"}),a.jsx("rect",{x:"10.4",y:"2.2",width:"3.2",height:"3.6"}),a.jsx("path",{d:"M12 2.2v3.6"}),a.jsx("path",{d:"M2.2 18.4h7.2"}),a.jsx("path",{d:"M14.6 18.4h7.2"}),a.jsx("rect",{x:"9.4",y:"15.6",width:"5.2",height:"5.4"}),a.jsx("path",{d:"M12 15.6v5.4"})]}),ball:a.jsxs(a.Fragment,{children:[a.jsx("circle",{cx:"12",cy:"12",r:"9.6"}),a.jsx("path",{d:"M3.9 6.8L17.2 20.1"}),a.jsx("path",{d:"M6.8 3.9L20.1 17.2"}),a.jsx("path",{d:"M5.9 6.2L17.8 18.1",strokeDasharray:"1.3 1.6",strokeWidth:"1.0"}),a.jsx("path",{d:"M6.2 4.9L19.1 17.8",strokeDasharray:"1.3 1.6",strokeWidth:"1.0"}),a.jsx("path",{d:"M4.8 9.2l4 4",strokeWidth:"0.95",opacity:"0.7"})]}),bat:a.jsx("g",{transform:"translate(12.0,11.9) rotate(45) scale(0.88)",children:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M-3.3 -4.0 L3.3 -4.0 L3.3 11.1 A1.7 1.7 0 0 1 1.6 12.8 L-1.6 12.8 A1.7 1.7 0 0 1 -3.3 11.1 Z"}),a.jsx("path",{d:"M-1.9 -4.0 L0 1.8 L1.9 -4.0"}),a.jsx("path",{d:"M-0.85 -4.0 L0 -1.2 L0.85 -4.0",strokeWidth:"0.95"}),a.jsx("rect",{x:"-1.0",y:"-6.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-8.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-10.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-12.6",width:"2.0",height:"1.2"})]})}),allRounder:a.jsxs(a.Fragment,{children:[a.jsxs("g",{transform:"translate(10.6,10.6) rotate(45) scale(0.75)",children:[a.jsx("path",{d:"M-3.3 -4.0 L3.3 -4.0 L3.3 11.1 A1.7 1.7 0 0 1 1.6 12.8 L-1.6 12.8 A1.7 1.7 0 0 1 -3.3 11.1 Z"}),a.jsx("path",{d:"M-1.9 -4.0 L0 1.8 L1.9 -4.0"}),a.jsx("path",{d:"M-0.85 -4.0 L0 -1.2 L0.85 -4.0",strokeWidth:"0.95"}),a.jsx("rect",{x:"-1.0",y:"-6.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-8.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-10.6",width:"2.0",height:"1.2"}),a.jsx("rect",{x:"-1.0",y:"-12.6",width:"2.0",height:"1.2"})]}),a.jsxs("g",{transform:"translate(17.4,17.4)",children:[a.jsx("circle",{cx:"0",cy:"0",r:"4.4"}),a.jsx("path",{d:"M-3.6 -2.3L2.3 3.6",strokeWidth:"1.0"}),a.jsx("path",{d:"M-2.3 -3.6L3.6 2.3",strokeWidth:"1.0"}),a.jsx("path",{d:"M-2.7 -2.6L2.6 2.7",strokeDasharray:"0.95 1.1",strokeWidth:"0.9"}),a.jsx("path",{d:"M-2.6 -3.2L3.2 2.6",strokeDasharray:"0.95 1.1",strokeWidth:"0.9"}),a.jsx("path",{d:"M-3.0 -1.2l1.7 1.7",strokeWidth:"0.85",opacity:"0.7"})]})]}),trophy:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M6.4 3.2h11.2"}),a.jsx("path",{d:"M7 3.2v5.4c0 3.2 2.2 5.4 5 5.4s5-2.2 5-5.4V3.2"}),a.jsx("path",{d:"M7 5.2H4.2v2.1c0 1.9 1.2 3.1 2.9 3.1"}),a.jsx("path",{d:"M17 5.2h2.8v2.1c0 1.9-1.2 3.1-2.9 3.1"}),a.jsx("path",{d:"M12 14v3.4"}),a.jsx("path",{d:"M9.8 15.8h4.4",strokeWidth:"1.0"}),a.jsx("path",{d:"M8.6 17.4h6.8l.9 1.8H7.7z"}),a.jsx("rect",{x:"6.2",y:"19.2",width:"11.6",height:"2.4"})]}),weatherFine:a.jsxs(a.Fragment,{children:[a.jsx("circle",{cx:"12",cy:"12",r:"4.3"}),a.jsx("path",{d:"M12 2.5v3"}),a.jsx("path",{d:"M12 18.5v3"}),a.jsx("path",{d:"M2.5 12h3"}),a.jsx("path",{d:"M18.5 12h3"}),a.jsx("path",{d:"M5.3 5.3l2.1 2.1"}),a.jsx("path",{d:"M16.6 16.6l2.1 2.1"}),a.jsx("path",{d:"M18.7 5.3l-2.1 2.1"}),a.jsx("path",{d:"M7.4 16.6l-2.1 2.1"})]}),weatherOvercast:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M10.2 9.4a3.6 3.6 0 0 1 6.7-1.1 2.8 2.8 0 0 1 3.7 2.6v0.2a2.6 2.6 0 0 1-1.9 2.5",opacity:"0.8"}),a.jsx("path",{d:"M6.2 18.4h10.4a3.1 3.1 0 0 0 0.4-6.2 4.3 4.3 0 0 0-8.1-1 3.4 3.4 0 0 0-2.7 7.2z"})]}),weatherDamp:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M6.4 13.8h10.8a2.8 2.8 0 0 0 0.3-5.6 4.1 4.1 0 0 0-7.7-0.9 3.1 3.1 0 0 0-3.4 6.5z"}),a.jsx("path",{d:"M5.2 17.2h8.8",strokeWidth:"1.0"}),a.jsx("path",{d:"M8.8 20.1h9.2",strokeWidth:"1.0"}),a.jsx("path",{d:"M17.6 15.4l-1.2 1.9a1.3 1.3 0 0 0 2.4 0z",strokeWidth:"1.05"})]}),weatherHot:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M9.6 13.8V4.6a2.4 2.4 0 0 1 4.8 0v9.2a4.3 4.3 0 1 1-4.8 0z"}),a.jsx("path",{d:"M12 6.8v9.4",strokeWidth:"1.2"}),a.jsx("circle",{cx:"12",cy:"17.2",r:"1.7",fill:"currentColor",stroke:"none"}),a.jsx("path",{d:"M16.8 6.4h2.6",strokeWidth:"1.05"}),a.jsx("path",{d:"M16.8 9.4h1.8",strokeWidth:"1.05"}),a.jsx("path",{d:"M16.8 12.4h2.6",strokeWidth:"1.05"})]}),weatherRain:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M6.4 13.8h11a2.8 2.8 0 0 0 0.3-5.6 4.1 4.1 0 0 0-7.7-0.9 3.1 3.1 0 0 0-3.6 6.5z"}),a.jsx("path",{d:"M8.2 16.4l-1.5 4.2"}),a.jsx("path",{d:"M12.7 16.4l-1.5 4.2"}),a.jsx("path",{d:"M17.2 16.4l-1.5 4.2"})]}),roofClosed:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M2.2 12.6 Q12 3.2 21.8 12.6"}),a.jsx("path",{d:"M3.4 12.6h17.2",strokeWidth:"1.05"}),a.jsx("path",{d:"M12 7.9v4.7",strokeWidth:"0.95"}),a.jsx("path",{d:"M7.8 9.2v3.4",strokeWidth:"0.95"}),a.jsx("path",{d:"M16.2 9.2v3.4",strokeWidth:"0.95"}),a.jsx("path",{d:"M4.2 12.6v6.8h15.6v-6.8"}),a.jsx("path",{d:"M9.6 16.4h4.8",strokeWidth:"1.0",opacity:"0.75"})]}),injury:a.jsx("path",{d:"M9.2 3.8h5.6v5.4h5.4v5.6h-5.4v5.4H9.2v-5.4H3.8V9.2h5.4z"}),lock:a.jsxs(a.Fragment,{children:[a.jsx("rect",{x:"5.2",y:"10.6",width:"13.6",height:"10.2"}),a.jsx("path",{d:"M8.2 10.6V7.4a3.8 3.8 0 0 1 7.6 0v3.2"}),a.jsx("path",{d:"M12 14.3v3.2"})]}),chartBar:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M3.5 3.8v16.4h17"}),a.jsx("rect",{x:"6.6",y:"12.6",width:"2.8",height:"7.6"}),a.jsx("rect",{x:"11.4",y:"8.4",width:"2.8",height:"11.8"}),a.jsx("rect",{x:"16.2",y:"5.2",width:"2.8",height:"15.0"})]}),chartLine:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M3.5 3.8v16.4h17"}),a.jsx("polyline",{points:"4.8,17.2 8.8,14.8 12.6,10.6 16.4,8.6 19.8,5.4"}),a.jsx("polyline",{points:"4.8,18.4 9.2,16.2 13.4,13.6 19.8,9.8",strokeDasharray:"2 1.8",strokeWidth:"1.0",opacity:"0.8"})]}),calendar:a.jsxs(a.Fragment,{children:[a.jsx("rect",{x:"3.8",y:"5.4",width:"16.4",height:"15.0"}),a.jsx("path",{d:"M3.8 9.8h16.4"}),a.jsx("path",{d:"M8.2 3.2v3.8"}),a.jsx("path",{d:"M15.8 3.2v3.8"}),a.jsx("path",{d:"M7.6 13.4h2",strokeWidth:"1.1"}),a.jsx("path",{d:"M11 13.4h2",strokeWidth:"1.1"}),a.jsx("path",{d:"M14.4 13.4h2",strokeWidth:"1.1"}),a.jsx("path",{d:"M7.6 16.8h2",strokeWidth:"1.1"}),a.jsx("path",{d:"M11 16.8h2",strokeWidth:"1.1"})]}),swap:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M4.2 8.4h14.6"}),a.jsx("path",{d:"M15.2 4.8L18.8 8.4l-3.6 3.6"}),a.jsx("path",{d:"M19.8 15.6H5.2"}),a.jsx("path",{d:"M8.8 12.0L5.2 15.6l3.6 3.6"})]}),sliders:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M3.5 6.4h4.5"}),a.jsx("path",{d:"M11.6 6.4h8.9"}),a.jsx("rect",{x:"8.0",y:"4.6",width:"3.6",height:"3.6"}),a.jsx("path",{d:"M3.5 12h9.3"}),a.jsx("path",{d:"M16.4 12h4.1"}),a.jsx("rect",{x:"12.8",y:"10.2",width:"3.6",height:"3.6"}),a.jsx("path",{d:"M3.5 17.6h2.7"}),a.jsx("path",{d:"M9.8 17.6h10.7"}),a.jsx("rect",{x:"6.2",y:"15.8",width:"3.6",height:"3.6"})]}),clipboard:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M8.6 4.8H5.4v16.0h13.2V4.8h-3.2"}),a.jsx("rect",{x:"8.6",y:"3.0",width:"6.8",height:"3.4"}),a.jsx("path",{d:"M8.4 10.6h7.2",strokeWidth:"1.05"}),a.jsx("path",{d:"M8.4 14.0h7.2",strokeWidth:"1.05"}),a.jsx("path",{d:"M8.4 17.4h4.8",strokeWidth:"1.05"})]}),users:a.jsxs(a.Fragment,{children:[a.jsx("circle",{cx:"9.2",cy:"8.2",r:"3.2"}),a.jsx("path",{d:"M3.4 20.0v-2.2a5.8 5.8 0 0 1 11.6 0v2.2"}),a.jsx("path",{d:"M15.2 5.4a3.0 3.0 0 0 1 0 5.6"}),a.jsx("path",{d:"M17.4 13.0a5.2 5.2 0 0 1 3.4 4.8v2.2"})]}),radio:a.jsxs(a.Fragment,{children:[a.jsx("rect",{x:"11.2",y:"11.2",width:"1.6",height:"1.6"}),a.jsx("path",{d:"M8.2 15.8a5.4 5.4 0 0 1 0-7.6"}),a.jsx("path",{d:"M15.8 8.2a5.4 5.4 0 0 1 0 7.6"}),a.jsx("path",{d:"M5.2 18.8a9.6 9.6 0 0 1 0-13.6"}),a.jsx("path",{d:"M18.8 5.2a9.6 9.6 0 0 1 0 13.6"})]}),message:a.jsxs(a.Fragment,{children:[a.jsx("path",{d:"M3.8 4.6h16.4v11.6H9.4L4.8 20.0v-3.8H3.8z"}),a.jsx("path",{d:"M7.6 8.8h8.8",strokeWidth:"1.05"}),a.jsx("path",{d:"M7.6 12.2h5.8",strokeWidth:"1.05"})]}),archive:a.jsxs(a.Fragment,{children:[a.jsx("rect",{x:"3.0",y:"4.2",width:"18.0",height:"4.2"}),a.jsx("path",{d:"M4.6 8.4v11.4h14.8V8.4"}),a.jsx("path",{d:"M9.6 12.6h4.8"})]})},Rm={shield:"M12 3l8 3v6c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6l8-3z",save:"M5 4h11l3 3v13H5V4Zm3 0v5h7V4m-6 12h6",upload:"M12 16V5m0 0l-4 4m4-4l4 4M4 19h16",phone:"M7 3h10a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Zm5 15h.01",chevronDown:"M6 9l6 6 6-6"};Bm.batter=Bm.bat;Bm.impactBat=Bm.allRounder;Bm.crossedBatsBall=Bm.allRounder;Bm.crestBats=Bm.allRounder;Bm.helmet=Bm.users;Bm.pads=Bm.pitch;function K({name:e,size:t=16,className:r="",title:n=""}){const i=Bm[e];if(i)return a.jsx("svg",{width:t,height:t,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",strokeWidth:"1.25",strokeLinecap:"butt",strokeLinejoin:"miter",className:r||void 0,style:{flexShrink:0,display:"inline-block",verticalAlign:"middle"},role:n?"img":void 0,"aria-label":n||void 0,"aria-hidden":n?void 0:"true",children:i});const s=Rm[e];return s?a.jsx("svg",{width:t,height:t,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",strokeWidth:"1.25",strokeLinecap:"butt",strokeLinejoin:"miter",className:r||void 0,style:{flexShrink:0,display:"inline-block",verticalAlign:"middle"},role:n?"img":void 0,"aria-label":n||void 0,"aria-hidden":n?void 0:"true",children:a.jsx("path",{d:s})}):null}'''
    s = s[:start] + new_block + s[end:]


replace_bm_rm_and_k()

# Rename SETTLED display label -> Fine (internal code 'SETTLED' preserved for save/sim compatibility)
rep(
    "SETTLED:Object.freeze({code:'SETTLED',label:'Normal conditions'",
    "SETTLED:Object.freeze({code:'SETTLED',label:'Fine'",
    'weather SETTLED label -> Fine',
)

# Keeper Alert banner: literal + instead of gloves SVG
rep(
    'a.jsx(K,{name:"gloves",size:20})',
    'a.jsx("span",{"aria-hidden":"true",style:{fontWeight:800,fontSize:"18px",lineHeight:1,display:"inline-block",minWidth:"16px",textAlign:"center"},children:"+"})',
    'Keeper Alert literal +',
)

# Semantic icon remapping across all 76 call sites
remaps = [
    # Tabs & player profile
    ('{id:"phases",label:"Phases",icon:"impactBat"}', '{id:"phases",label:"Phases",icon:"chartLine"}', 'Phases tab'),
    ('{id:"record",label:"Career",icon:"trophy"}', '{id:"record",label:"Career",icon:"chartBar"}', 'Career tab'),
    ('{id:"management",label:"Management",icon:"stumps"}', '{id:"management",label:"Management",icon:"sliders"}', 'Management tab'),
    ('Order · No. ${e.order.position+1} of ${e.order.total}`,icon:"stumps"', 'Order · No. ${e.order.position+1} of ${e.order.total}`,icon:"swap"', 'Batting order swap'),
    ('title:"T20 Career Record",icon:"trophy",flush:!0', 'title:"T20 Career Record",icon:"chartBar",flush:!0', 'T20 Career Record'),
    ('title:`${u.latest||""} Season`,icon:"trophy"', 'title:`${u.latest||""} Season`,icon:"chartBar"', 'Latest season stats'),
    ('title:`Career · ${u.span||""}`,icon:"trophy"', 'title:`Career · ${u.span||""}`,icon:"chartBar"', 'Career span stats'),
    ('title:"Career Rates",icon:"stumps"', 'title:"Career Rates",icon:"chartBar"', 'Career rates'),
    ('title:"T20 Career Record",icon:"trophy",empty:', 'title:"T20 Career Record",icon:"chartBar",empty:', 'T20 Career Record empty'),
    ('title:p.title||"Player Management",icon:"stumps"', 'title:p.title||"Player Management",icon:"sliders"', 'Player Management'),
    ('title:"Selection Conversation",icon:"helmet"', 'title:"Selection Conversation",icon:"message"', 'Selection Conversation'),
    ('title:"Role, Form & Trust",icon:"batter"', 'title:"Role, Form & Trust",icon:"bat"', 'Role Form & Trust'),
    ('title:"Make an Optional Commitment",icon:"trophy"', 'title:"Make an Optional Commitment",icon:"sliders"', 'Optional commitment'),

    # Match / scorecard / history / venue / controls
    ('title:"League History & Player Register",icon:"trophy"', 'title:"League History & Player Register",icon:"archive"', 'League History'),
    ('title:e.ground||"Match Ground",icon:"stumps"', 'title:e.ground||"Match Ground",icon:"pitch"', 'Match Ground'),
    ('title:"Phase Matchup",icon:"impactBat"', 'title:"Phase Matchup",icon:"chartLine"', 'Phase Matchup'),
    ('title:"Playing XI",icon:"helmet"', 'title:"Playing XI",icon:"users"', 'Playing XI'),
    ('meta:i.clubName?"Career Snapshot":void 0,icon:"trophy"', 'meta:i.clubName?"Career Snapshot":void 0,icon:"chartBar"', 'Career Snapshot'),
    ('title:"Visual Atmosphere",icon:"stumps"', 'title:"Visual Atmosphere",icon:"sliders"', 'Visual Atmosphere'),
    ('title:"Match Moment Banners",icon:"impactBat"', 'title:"Match Moment Banners",icon:"sliders"', 'Match Moment Banners'),
    ('title:c.label,icon:"helmet"', 'title:c.label,icon:"users"', 'Squad group'),
    ('title:"You give",icon:"helmet"', 'title:"You give",icon:"swap"', 'You give'),
    ('title:"You receive",icon:"helmet"', 'title:"You receive",icon:"swap"', 'You receive'),
    ('title:i.metric||"Available Bench",icon:"helmet"', 'title:i.metric||"Available Bench",icon:"users"', 'Available Bench'),
    ('title:"Available Cover",icon:"helmet"', 'title:"Available Cover",icon:"users"', 'Available Cover'),
    ('title:i.accepted?"Deal Agreed":"Offer Declined",icon:"crestBats"', 'title:i.accepted?"Deal Agreed":"Offer Declined",icon:"swap"', 'Deal Agreed'),
    ('title:`Rating ${i.value??"–"}`,icon:"stumps"', 'title:`Rating ${i.value??"–"}`,icon:"chartBar"', 'Rating card'),
    ('title:"Recent Selections",icon:"ball"', 'title:"Recent Selections",icon:"users"', 'Recent Selections'),

    # Windows, draft, live match, records
    ('title:"WINDOW CONTROLS",icon:"impactBat"', 'title:"WINDOW CONTROLS",icon:"sliders"', 'WINDOW CONTROLS'),
    ('title:"Live Recruitment Wire",icon:"crestBats"', 'title:"Live Recruitment Wire",icon:"radio"', 'Live Recruitment Wire'),
    ('title:"LOTTERY CONTROLS",icon:"crestBats"', 'title:"LOTTERY CONTROLS",icon:"sliders"', 'LOTTERY CONTROLS'),
    ('title:"DRAFT CONTROLS",icon:"helmet"', 'title:"DRAFT CONTROLS",icon:"sliders"', 'DRAFT CONTROLS'),
    ('{id:"pool",label:"Draft Pool",icon:"batter"}', '{id:"pool",label:"Draft Pool",icon:"users"}', 'Draft Pool tab'),
    ('{id:"board",label:"Draft Board",icon:"trophy"}', '{id:"board",label:"Draft Board",icon:"clipboard"}', 'Draft Board tab'),
    ('title:"Innings Progression",icon:"bat"', 'title:"Innings Progression",icon:"chartLine"', 'Innings Progression'),
    ('title:i.ball||"Commentary",icon:"ball"', 'title:i.ball||"Commentary",icon:"radio"', 'Commentary'),
    ('title:"Broadcast Controls",icon:"impactBat"', 'title:"Broadcast Controls",icon:"sliders"', 'Broadcast Controls'),
    ('title:s.closed?"At Innings Close":"At the Crease",icon:"batter"', 'title:s.closed?"At Innings Close":"At the Crease",icon:"bat"', 'At the Crease'),
    ('title:"All-Time League Records",icon:"trophy"', 'title:"All-Time League Records",icon:"chartBar"', 'All-Time Records'),
    ('title:"Club Honours Board",icon:"stumps"', 'title:"Club Honours Board",icon:"trophy"', 'Club Honours Board'),
    ('title:"Innings Comparison Worm",icon:"bat"', 'title:"Innings Comparison Worm",icon:"chartLine"', 'Innings Comparison Worm'),

    # Offseason, history, leaders, season hub
    ('title:"FINAL SQUAD",icon:"helmet"', 'title:"FINAL SQUAD",icon:"users"', 'FINAL SQUAD'),
    ('title:`Squad (${i.length})`,icon:"pads"', 'title:`Squad (${i.length})`,icon:"users"', 'Squad list'),
    ('title:"OFFSEASON",icon:"crestBats"', 'title:"OFFSEASON",icon:"calendar"', 'OFFSEASON'),
    ('title:"Retained & Released",icon:"pads"', 'title:"Retained & Released",icon:"clipboard"', 'Retained & Released'),
    ('title:"Offseason Ledger",icon:"stumps"', 'title:"Offseason Ledger",icon:"clipboard"', 'Offseason Ledger'),
    ('title:"Draft & Trade Rules",icon:"trophy"', 'title:"Draft & Trade Rules",icon:"clipboard"', 'Draft & Trade Rules'),
    ('title:"Season-by-Season History",icon:"trophy"', 'title:"Season-by-Season History",icon:"archive"', 'Season History'),
    ('title:"Top Batters",icon:"batter"', 'title:"Top Batters",icon:"bat"', 'Top Batters'),
    ('title:"Season Standouts",icon:"batter"', 'title:"Season Standouts",icon:"chartBar"', 'Season Standouts'),
    ('title:"Next Season Focus",icon:"stumps"', 'title:"Next Season Focus",icon:"clipboard"', 'Next Season Focus'),
    ('title:"FOUNDATION DRAW",icon:"crestBats"', 'title:"FOUNDATION DRAW",icon:"sliders"', 'FOUNDATION DRAW'),
    ('{id:"players",label:"My Players",icon:"helmet"}', '{id:"players",label:"My Players",icon:"users"}', 'My Players tab'),
    ('{id:"leaguePlayers",label:"League Leaders",icon:"batter"}', '{id:"leaguePlayers",label:"League Leaders",icon:"chartBar"}', 'League Leaders tab'),
    ('title:s.kicker||`Round ${s.round||""}`,icon:"crossedBatsBall"', 'title:s.kicker||`Round ${s.round||""}`,icon:"allRounder"', 'Round matchup'),
    ('title:`Next Opponent · Rd ${s?.round||1}`,icon:"helmet"', 'title:`Next Opponent · Rd ${s?.round||1}`,icon:"users"', 'Next Opponent'),
    ('title:"Ground & Conditions",icon:"pads"', 'title:"Ground & Conditions",icon:"pitch"', 'Ground & Conditions'),
    ('title:"Season Schedule",icon:"crestBats"', 'title:"Season Schedule",icon:"calendar"', 'Season Schedule'),
]

for old, new, label in remaps:
    rep(old, new, label)

# Deduplicate dot-separated segments inside Ground & Conditions (e.g. "Fine · Small boundaries · Fine")
rep(
    'W=A.format?"14 rounds · Top 4 finals":[V,E&&(!V||V.trim().toLowerCase()!==E.trim().toLowerCase())?E:"",O].filter(Boolean).join(" · ")||A.pitch?.description||"Conditions confirmed on matchday"',
    'W=A.format?"14 rounds · Top 4 finals":[V,E,O].filter(Boolean).flatMap(z=>z.split(" · ").map(x=>x.trim())).filter((x,idx,arr)=>x&&arr.findIndex(y=>y.toLowerCase()===x.toLowerCase())===idx).join(" · ")||A.pitch?.description||"Conditions confirmed on matchday"',
    'D5 segment-level dedupe for Fine',
)

# Update build label
rep('Unified 10.35 / Detail Defects', 'Unified 10.36 / Sharp Icons', 'build label')

# Append small sharp-icon consistency CSS (matches miter/butt aesthetic across inline SVGs)
icon_css = (
    '<style>'
    'svg[stroke="currentColor"]:not(.gxi-arrow){stroke-linecap:butt;stroke-linejoin:miter}'
    '</style>'
)
marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker, icon_css + marker, 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
