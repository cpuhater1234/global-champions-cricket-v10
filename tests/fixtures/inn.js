()=>{const out=[];
for(let i=1;i<=80;i++){
 let seed=i;
 const team=id=>Array.from({length:11},(_,k)=>({id:id+k,name:'P'+(id+k),power:80,keeping:60}));
 const cfg={batClub:{abbr:'A'},bowlClub:{abbr:'B'},order:team(1),bowlers:team(20),estimate:{pp:48,mid:80,death:55,wickets:7},batProfile:{powerplayBat:80,finishing:80,middleBat:80},bowlProfile:{newBall:80,death:80,middleBowl:80},random:()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),R:{bowlingWorkload:()=>4,isKeeper:()=>false,bowlPhaseScore:()=>80,batPhaseScore:()=>80,bowlingStyle:()=>'PACE'},context:i%4===0?{inningsOvers:5}:i%4===1?{chasing:true,target:105}:i%4===2?{rainEvents:[{atBall:25,minutes:20,action:'reduce',overs:12}]}:{}};
 let r=GCC8_DELIVERY.play(cfg);out.push(r);
 if(i%4===3&&r.balls>30){cfg.context.resumeFrom={lockedOver:4,deliveries:r.deliveries,notices:r.notices};out.push(GCC8_DELIVERY.play(cfg))}
}
return JSON.stringify(out)}
