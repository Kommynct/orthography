// Human string-response benchmark, not a geometry observer.
import { ALPHABET, channel } from '../phase120/edit_channel.mjs';

const A = ALPHABET.length, DOT = ALPHABET.indexOf('.');
const VARIANTS = [
  {name:'independent', states:1, atoms:false},
  {name:'shared_difficulty', states:2, atoms:false},
  {name:'whole_report', states:1, atoms:true},
  {name:'shared_whole_report', states:2, atoms:true},
];
const STRENGTHS = [2,12];
const ITERATIONS = 12;

function csv(s) {
  const out=[]; let row=[], v='', q=false;
  for(let i=0;i<s.length;i++){
    const c=s[i];
    if(q){if(c==='"'){if(s[i+1]==='"'){v+='"';i++;}else q=false;}else v+=c;}
    else if(c==='"'&&!v)q=true;
    else if(c===','){row.push(v);v='';}
    else if(c==='\n'){row.push(v.replace(/\r$/,''));out.push(row);row=[];v='';}
    else v+=c;
  }
  if(v||row.length){row.push(v.replace(/\r$/,''));out.push(row);}
  if(q||!out.length)throw Error('invalid CSV');
  const h=out.shift();h[0]=h[0].replace(/^\uFEFF/,'');
  if(new Set(h).size!==h.length||out.some(r=>r.length!==h.length))throw Error('CSV shape mismatch');
  return out.map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])));
}
function normal(xs) {
  const z=xs.reduce((a,b)=>a+b,0);
  if(!(z>0&&Number.isFinite(z)))throw Error('invalid normalization');
  return xs.map(x=>x/z);
}
function initial() {
  return {q:.04,d:.06,pi:ALPHABET.map(()=>1/A),
    C:Array.from({length:26},(_,i)=>ALPHABET.map((c,j)=>j===i?.70:j===DOT?.12:.18/(A-2)))};
}
function perturb(p,good){
  const a=good?.25:.35;
  return {q:good?p.q*.5:Math.min(.3,p.q*1.5),d:good?p.d*.5:Math.min(.6,p.d*1.5),
    pi:p.pi.slice(),C:p.C.map((r,i)=>r.map((x,j)=>(1-a)*x+a*(good?(j===i?1:0):(j===DOT?.5:.5/(A-1)))))};
}
function emptyStats(){
  return {I:0,D:0,S:0,T:0,pi:Array(A).fill(0),C:Array.from({length:26},()=>Array(A).fill(0))};
}
function countUpdate(s,p,k){
  return {q:(s.I+k*p.q)/(s.I+s.D+s.S+s.T+k),
    d:(s.D+k*p.d)/(s.D+s.S+k),
    pi:normal(s.pi.map((x,j)=>x+k*p.pi[j])),
    C:s.C.map((r,i)=>normal(r.map((x,j)=>x+k*p.C[i][j])))};
}
function rawProb(x,y,p){return channel(x,y,p,ALPHABET);}
function observedProb(x,y,p,coarse=true){
  if(coarse&&y==='')throw Error('uncoarsened blank in author table');
  return rawProb(x,y,p)+(coarse&&y==='.'?rawProb(x,'',p):0);
}
function observedStats(x,y,p,z,w,s,coarse=true){
  if(coarse&&y==='.'){
    const b=rawProb(x,'',p);
    channel(x,'',p,ALPHABET,w*b/z,s);
    channel(x,y,p,ALPHABET,w*(z-b)/z,s);
  }else channel(x,y,p,ALPHABET,w,s);
}
function compress(rows){
  const m=new Map();
  for(const r of rows){
    const key=r.x+'\t'+r.y;let a=m.get(key);
    if(!a)m.set(key,a={x:r.x,y:r.y,n:0});
    a.n++;
  }
  return [...m.values()];
}
function parts(x,y,m){
  const v=m.p.map(p=>observedProb(x,y,p,m.coarse));
  if(m.atoms)v.push(+(x===y),+(y===(m.coarse?'.':'')));
  return v;
}
function prob(x,y,m){
  const v=parts(x,y,m),z=v.reduce((a,b,j)=>a+b*m.w[j],0);
  if(!(z>0&&Number.isFinite(z)))throw Error('invalid response likelihood');
  return z;
}
function fitModel(rows,variant,prior,strength,coarse=true){
  if(!rows.length)throw Error('empty training group');
  const items=compress(rows),n=rows.length;
  const p=variant.states===1?[prior]:[perturb(prior,true),perturb(prior,false)];
  let w=Array(variant.states).fill(1/variant.states);
  if(variant.atoms){
    const a=.6*rows.filter(r=>r.x===r.y).length/n+.001;
    const b=.6*rows.filter(r=>r.y===(coarse?'.':'')).length/n+.001;
    w=w.map(v=>v*(1-a-b)).concat([a,b]);
  }
  let m={p,w,atoms:variant.atoms,coarse},trace=[];
  for(let t=0;t<ITERATIONS;t++){
    const s=m.p.map(emptyStats),g=m.w.map(()=>.25);let ll=0;
    for(const {x,y,n} of items){
      const v=parts(x,y,m),z=v.reduce((a,b,j)=>a+b*m.w[j],0);
      if(!(z>0&&Number.isFinite(z)))throw Error('invalid fit likelihood');
      ll+=n*Math.log(z);
      for(let j=0;j<v.length;j++){
        const r=n*m.w[j]*v[j]/z;g[j]+=r;
        if(j<m.p.length&&r>0)observedStats(x,y,m.p[j],v[j],r,s[j],coarse);
      }
    }
    trace.push(ll/rows.length);
    m={p:s.map(a=>countUpdate(a,prior,strength)),w:normal(g),atoms:variant.atoms,coarse};
  }
  return {model:m,trace};
}
function rawLengthProb(n,p) {
  let f=Array(n+1).fill(0);f[0]=1;
  for(let i=0;i<=n;i++){
    let a=Array(n+1).fill(0);
    for(let k=0;k<=n;k++){let v=1-p.q;for(let j=k;j<=n;j++){a[j]+=f[k]*v;v*=p.q;}}
    if(i<n){f=a.map((v,j)=>p.d*v+(j>0?(1-p.d)*a[j-1]:0));}else f=a;
  }
  return f[n];
}
function events(x,m){
  let exact=prob(x,x,m),singleDot=prob(x,'.',m),dot=0,lengthMismatch=0;
  for(let j=0;j<m.p.length;j++){
    const p=m.p[j],blank=rawProb(x,'',p);
    let noDot=Math.pow((1-p.q)/(1-p.q*(1-p.pi[DOT])),x.length+1);
    for(const c of x)noDot*=1-(1-p.d)*p.C[c.charCodeAt(0)-97][DOT];
    dot+=m.w[j]*(1-noDot+(m.coarse?blank:0));
    lengthMismatch+=m.w[j]*(1-rawLengthProb(x.length,p)-(m.coarse&&x.length===1?blank:0));
  }
  if(m.atoms){
    const w=m.w[m.p.length+1];
    if(m.coarse)dot+=w;
    if(!m.coarse||x.length!==1)lengthMismatch+=w;
  }
  return {exact,singleDot,anyDot:dot,lengthMismatch};
}
function measure(rows,model){
  if(!rows.length)throw Error('empty evaluation group');
  let n=0,ll=0,byReader={},ev={};
  const cache=new Map();
  for(const r of rows){
    const z=prob(r.x,r.y,model),log=Math.log(z);
    ll+=log;n++;
    const a=byReader[r.reader]??={n:0,ll:0};a.n++;a.ll+=log;
    let v=cache.get(r.x);if(!v){v=events(r.x,model);cache.set(r.x,v);}
    const truth={exact:r.x===r.y,singleDot:r.y==='.',anyDot:r.y.includes('.'),lengthMismatch:r.x.length!==r.y.length};
    for(const [key,p] of Object.entries(v)){
      if(p<-1e-10||p>1+1e-10||!Number.isFinite(p))throw Error('event probability outside [0,1]');
      const e=ev[key]??={observed:0,predicted:0,brier:0},t=+truth[key];
      e.observed+=t;e.predicted+=p;e.brier+=(p-t)**2;
    }
  }
  return {n,ll,events:ev,byReader};
}
function combine(xs){
  let n=0,ll=0,events={},byReader={};
  for(const x of xs){
    n+=x.n;ll+=x.ll;
    for(const [k,v] of Object.entries(x.events)){
      const a=events[k]??={observed:0,predicted:0,brier:0};
      for(const q of Object.keys(a))a[q]+=v[q];
    }
    for(const [k,v] of Object.entries(x.byReader)){
      const a=byReader[k]??={n:0,ll:0};a.n+=v.n;a.ll+=v.ll;
    }
  }
  if(!n)throw Error('empty combined measure');
  return {n,ll,events,byReader};
}
function summary(x){
  return {n:x.n,mean_loglik:x.ll/x.n,events:Object.fromEntries(Object.entries(x.events).map(([k,v])=>[k,Object.fromEntries(Object.entries(v).map(([l,t])=>[l,t/x.n]))]))};
}
function prepare(table,participantText,listTexts,script){
  const participants=participantText.trim().split(/\r?\n/).slice(1).map(l=>l.split('\t'));
  if(participants.length!==80||new Set(participants.map(p=>p[0])).size!==80)throw Error('participant roster mismatch');
  const ids=participants.filter(p=>p[1]===script).map(p=>'sub-'+p[0]).sort();
  if(ids.length!==40)throw Error('script roster mismatch');
  const roles=new Map();let e=0;
  ids.forEach((id,i)=>roles.set(id,i%5<3?'development':i%5===3?'calibration':e++<4?'evaluation':'reserved'));
  const words=new Map(),lists=listTexts.map((s,day)=>{
    const v=csv(s);if(v.length!==60)throw Error('target list mismatch');
    const m=new Map();
    for(let i=0;i<60;i++){
      const x=v[i].nlWrd.toLowerCase(),kind=i%20<15?'development':i%20<18?'evaluation':'reserved';
      const block=i<20?(day===0?'novel':'seen'):i<40?'pseudo':'novel';
      if(m.has(x)||words.has(x)&&words.get(x)!==kind)throw Error('target partition collision');
      words.set(x,kind);m.set(x,{kind,block});
    }
    return m;
  });
  const groups=Array.from({length:4},()=>({})),seen=new Set();
  let sourceRows=0,usedRows=0;
  const counts={development:0,calibration:0,readerOnly:0,joint:0};
  for(const r of csv(table)){
    if(r.script!==script)continue;
    sourceRows++;
    const role=roles.get(r.subject),d=Number(r.session)-1,x=r.woord.toLowerCase();
    if(!role||!Number.isInteger(d)||d<0||d>3||!lists[d].has(x))throw Error('response provenance mismatch');
    const key=r.subject+'/'+d+'/'+x;if(seen.has(key))throw Error('duplicate response');seen.add(key);
    const {kind,block}=lists[d].get(x);
    let split=role==='development'&&kind==='development'?'development':
      role==='calibration'&&kind==='development'?'calibration':
      role==='evaluation'&&kind==='development'?'readerOnly':
      role==='evaluation'&&kind==='evaluation'?'joint':null;
    if(!split)continue;
    const y=r.response.toLowerCase(),score=r.score.toLowerCase();
    if(!/^[a-z]+$/.test(x)||!y||[...y].some(c=>!ALPHABET.includes(c)))throw Error('unsupported observation alphabet');
    if(!['true','false','1','0'].includes(score)||((x===y)!==['true','1'].includes(score)))throw Error('author score mismatch');
    const group=groups[d][block]??={development:[],calibration:[],readerOnly:[],joint:[]};
    group[split].push({x,y,reader:r.subject});counts[split]++;usedRows++;
  }
  return {groups,sourceRows,usedRows,counts,readerCounts:{development:24,calibration:8,evaluation:4,reserved:4}};
}
function run(prepared,day){
  const groups=prepared.groups[day-1],blocks=Object.keys(groups).sort();
  if(!blocks.length)throw Error('missing session');
  const pooled=fitModel(blocks.flatMap(k=>groups[k].development),VARIANTS[0],initial(),12).model.p[0];
  const candidates=[];
  for(const variant of VARIANTS)for(const strength of STRENGTHS){
    const fits={};
    for(const k of blocks)fits[k]=fitModel(groups[k].development,variant,pooled,strength);
    const cal=combine(blocks.map(k=>measure(groups[k].calibration,fits[k].model)));
    candidates.push({name:variant.name,strength,fits,cal});
  }
  const bestPerClass=VARIANTS.map(v=>candidates.filter(c=>c.name===v.name)
    .sort((a,b)=>b.cal.ll/b.cal.n-a.cal.ll/a.cal.n||b.strength-a.strength)[0]);
  const selected=bestPerClass.slice().sort((a,b)=>b.cal.ll/b.cal.n-a.cal.ll/a.cal.n||a.name.localeCompare(b.name))[0].name;
  const results=bestPerClass.map(c=>{
    const evals={};
    for(const split of ['readerOnly','joint']){
      const perBlock=Object.fromEntries(blocks.map(k=>[k,measure(groups[k][split],c.fits[k].model)]));
      const combined=combine(Object.values(perBlock));
      evals[split]={combined,perBlock:Object.fromEntries(Object.entries(perBlock).map(([k,v])=>[k,summary(v)]))};
    }
    return {name:c.name,strength:c.strength,calibration:summary(c.cal),evals,
      weights:Object.fromEntries(blocks.map(k=>[k,c.fits[k].model.w])),
      traces:Object.fromEntries(blocks.map(k=>[k,c.fits[k].trace]))};
  });
  const baseline=results.find(r=>r.name==='independent');
  return {day,selected_on_calibration:selected,
    calibration_grid:candidates.map(c=>({name:c.name,strength:c.strength,...summary(c.cal)})),
    results:results.map(r=>({name:r.name,strength:r.strength,calibration:r.calibration,weights:r.weights,traces:r.traces,
      evaluation:Object.fromEntries(Object.entries(r.evals).map(([split,v])=>{
        const b=baseline.evals[split].combined;
        const deltas=Object.entries(v.combined.byReader).map(([id,a])=>{
          const d=b.byReader[id];if(!d||d.n!==a.n)throw Error('unpaired evaluation');
          return (a.ll-d.ll)/a.n;
        }).sort((a,b)=>a-b);
        return [split,{...summary(v.combined),by_block:v.perBlock,paired_reader_mean_loglik_delta_sorted:deltas}];
      }))}))};
}
function selftest(){
  const p=initial(),x='a',v={p:[p],w:[1],atoms:false,coarse:true};
  const z=observedProb(x,'.',p);
  if(Math.abs(z-(rawProb(x,'.',p)+rawProb(x,'',p)))>1e-12)throw Error('coarsening mismatch');
  const e=events(x,v),raw=events(x,{...v,coarse:false});
  if(Math.abs(e.anyDot-raw.anyDot-rawProb(x,'',p))>1e-12)throw Error('dot-event coarsening');
  const model={p:[p],w:[.6,.3,.1],atoms:true,coarse:true};
  if(Math.abs(prob(x,x,model)-(.6*rawProb(x,x,p)+.3))>1e-12||
    Math.abs(prob(x,'.',model)-(.6*z+.1))>1e-12)throw Error('atom normalization');
  const s=emptyStats();observedStats(x,'.',p,z,1,s,true);
  if(Math.abs(s.T-1)>1e-12||Math.abs(s.D+s.S-1)>1e-12)throw Error('coarsened posterior conservation');
  const rows=[{x:'abc',y:'abc',reader:'a'},{x:'abc',y:'.',reader:'a'},{x:'abc',y:'a.c',reader:'b'},{x:'abc',y:'ab',reader:'b'}];
  const fits=VARIANTS.map(v=>fitModel(rows,v,p,2));
  if(fits.some(f=>!Number.isFinite(measure(rows,f.model).ll)))throw Error('fixture fit failed');
  return {coarsening:true,atoms:true,posterior_conservation:true,finite_fits:fits.length};
}
export { csv, prepare, run, selftest, fitModel, measure, summary, events, observedProb, VARIANTS, initial };
