const base=[['A','Obiettivo',0,0,6,6],['B','Andamento',6,0,12,6],['C','Agenda',18,0,6,6],['D','Registro',0,6,12,8]].map(([id,name,x,y,w,h])=>({id,name,x,y,w,h}))
let a=base,rev=0,proposal=null,stack=[],sel='D',cols=24,drag=null
const overlap=(v,u)=>v.x<u.x+u.w&&u.x<v.x+v.w&&v.y<u.y+u.h&&u.y<v.y+v.h
const valid=(v,list,n)=>[v.x,v.y,v.w,v.h].every(Number.isInteger)&&v.x>=0&&v.y>=0&&v.w>0&&v.h>0&&v.x+v.w<=n&&!list.some(u=>overlap(u,v))
function place(v,list,n){
 const end=Math.max(v.y,0,...list.map(u=>u.y+u.h))
 let best=null,score=Infinity
 for(let y=0;y<=end;y++)for(let x=0;x<=n-v.w;x++){
 const d=Math.abs(x-v.x)+Math.abs(y-v.y),t={...v,x,y}
 if(d<score&&valid(t,list,n)){best=t;score=d}
 }
 if(!best)throw Error('Dimensione incompatibile')
 return best
}
function project(list,n){
 if(n===24)return list
 let out=[]
 for(const v of [...list].sort((a,b)=>a.y-b.y||a.x-b.x||a.id.localeCompare(b.id))){
 let w=n===4?4:Math.max(4,Math.round(v.w*n/24)),x=Math.min(n-w,Math.floor(v.x*n/24)),t={...v,w,x}
 if(n===4)t.y=out.reduce((s,u)=>s+u.h,0)
 else while(!valid(t,out,n))t.y++
 out.push(t)
 }
 return out
}
function candidate(list,id='E'){
 const d=list.find(u=>u.id==='D')
 return place({id,name:id==='E'?'Confronto':'Note',x:d.x+d.w,y:d.y,w:12,h:8},list,24)
}
function compare(list,mode){
 const out=[]
 for(const v of [...list].sort((a,b)=>a.y-b.y||a.x-b.x||a.id.localeCompare(b.id))){
 let w=Math.max(4,Math.round(v.w/2)),x=Math.min(12-w,Math.floor(v.x/2)),t={...v,w,x}
 if(mode==='stable')out.push(project(list,12).find(i=>i.id===v.id))
 else {
 const prev=out.at(-1),options=Array.from({length:13-w},(_,q)=>q).sort((a,b)=>Math.abs(a-x)-Math.abs(b-x)||a-b)
 t.y=mode==='dense'?0:prev?.y??0
 for(;;t.y++){
 let xx=options.find(q=>(mode==='dense'||!prev||prev.y<t.y||q>prev.x)&&valid({...t,x:q},out,12))
 if(xx!==undefined){out.push({...t,x:xx});break}
 }
 }
 }
 return out
}
function stats(items,mode){
 const list=compare(items,mode)
 if(list.some((v,i)=>!valid(v,list.slice(0,i),12)))throw Error('overlap')
 let rows=Math.max(...list.map(v=>v.y+v.h)),holes=1-list.reduce((s,v)=>s+v.w*v.h,0)/(rows*12)
 let inversions=0
 for(let [i,v] of list.entries())for(let u of list.slice(i+1))if(v.y>u.y||v.y===u.y&&v.x>u.x)inversions++
 return [rows,holes*100,inversions]
}
const modes=['stable','ordered','dense'],calc={}
for(const m of modes){calc[m]=[];let list=base.concat(candidate(base));console.log(m,stats(list,m),compare(list,m).map(v=>[v.id,v.x,v.y]))}

const verify=()=>{let seed=92;const rnd=n=>{seed=(1664525*seed+1013904223)>>>0;return Math.floor(seed/4294967296*n)}
 let tests=0
 for(let i=0;i<120;i++){
 let items=base.slice()
 for(let j=0;j<8;j++){
 let p={id:'X'+j,x:rnd(25),y:rnd(23),w:6+rnd(7),h:4+rnd(6)}
 let u=place(p,items,24)
 if(JSON.stringify(u)!==JSON.stringify(place(p,items,24)))throw Error('nondeterministic')
 items.push(u)
 }

 for(let m of modes)calc[m].push(stats(items,m))
 }}
 verify()
 for(let m of modes)console.log(m,[0,1,2].map(j=>calc[m].reduce((s,v)=>s+v[j],0)/120))

// Prova isolata di una sola intenzione consentita, inserire un confronto accanto a D.
const assert=require('node:assert/strict')
function fresh(){return {page:'corsA',rev:1,items:base,allowed:true,done:new Set()}}
function draft(s){return {page:s.page,rev:s.rev,id:'op1',anchor:'D',preview:candidate(s.items)}}
function apply(s,p){
 if(!s.allowed||p.page!==s.page)return 'blocked'
 if(s.done.has(p.id))return 'already'
 if(!s.items.some(v=>v.id===p.anchor))return 'missing'
 if(s.items.some(v=>v.id==='E'))return 'conflict'
 const v=candidate(s.items)
 if(s.rev!==p.rev||JSON.stringify(p.preview)!==JSON.stringify(v))return 'review'
 s.items=s.items.concat(v);s.rev++;s.done.add(p.id);return 'applied'
}
function undo(s,p){
 if(!s.allowed||p.page!==s.page||!s.done.has(p.id))return 'blocked'
 let current=s.items.find(v=>v.id==='E')
 if(JSON.stringify(current)!==JSON.stringify(p.preview))return 'conflict'
 s.items=s.items.filter(v=>v.id!=='E');s.rev++;return 'undone'
}
let S=fresh(),P=draft(S)
assert.equal(apply(S,P),'applied');assert.equal(apply(S,P),'already');assert.equal(S.items.length,5)
S.items=S.items.map(v=>v.id==='C'?{...v,name:'Domani'}:v);S.rev++
assert.equal(undo(S,P),'undone');assert.equal(S.items[2].name,'Domani')
for(const [change,expect] of [
 [s=>s.allowed=false,'blocked'],[s=>s.page='other','blocked'],
 [s=>s.items=s.items.filter(v=>v.id!=='D'),'missing'],
 [s=>s.items=s.items.concat(candidate(s.items,'F')),'review'],
 [s=>s.items=s.items.concat(candidate(s.items)),'conflict']
]){
 const s=fresh(),p=draft(s);change(s);s.rev++
 const old=JSON.stringify(s.items);assert.equal(apply(s,p),expect);assert.equal(JSON.stringify(s.items),old)
}
S=fresh();P=draft(S);P.preview.x=1;assert.equal(apply(S,P),'review')
S=fresh();P=draft(S);apply(S,P);S.items[4].name='Mio confronto';S.rev++;assert.equal(undo(S,P),'conflict')
S=fresh();P=draft(S);S.items=S.items.concat(candidate(S.items,'F'));S.rev++
assert.equal(apply(S,P),'review');P=draft(S);assert.equal(P.preview.y,14);assert.equal(apply(S,P),'applied')
console.log('OK · proposte, concorrenza e annullamento locale')

