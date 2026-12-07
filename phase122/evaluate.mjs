// Prospective reserved-reader/item evaluation; no fitting to reserve.
import { ALPHABET } from '../phase120/edit_channel.mjs';
import { csv, measure, summary } from '../phase121/response_benchmark.mjs';
import { choice, replace, posterior, compress, cal } from './rival_readout.mjs';
const L=26,A=ALPHABET.length,total=a=>a.reduce((s,x)=>s+x,0);
const newMatrix=()=>Array.from({length:L},()=>Array(L).fill(0));
function prepareReserved(table,participantText,listTexts,script){
  const people=participantText.trim().split(/\r?\n/).slice(1).map(l=>l.split('\t'));
  if(people.length!==80||new Set(people.map(p=>p[0])).size!==80)throw Error('participant roster');
  const ids=people.filter(p=>p[1]===script).map(p=>'sub-'+p[0]).sort();
  if(ids.length!==40)throw Error('script roster');
  const roles=new Map();let e=0;
  ids.forEach((id,i)=>roles.set(id,i%5<3?'development':i%5===3?'calibration':e++<4?'evaluation':'reserved'));
  const words=new Map(),lists=listTexts.map((s,day)=>{
    const v=csv(s);if(v.length!==60)throw Error('target list');
    const m=new Map();
    for(let i=0;i<60;i++){
      const x=v[i].nlWrd.toLowerCase(),kind=i%20<15?'development':i%20<18?'evaluation':'reserved';
      const block=i<20?(day===0?'novel':'seen'):i<40?'pseudo':'novel';
      if(m.has(x)||words.has(x)&&words.get(x)!==kind)throw Error('target partition collision');
      words.set(x,kind);m.set(x,{kind,block});
    }
    return m;
  });
  const groups=Array.from({length:4},()=>({})),seen=new Set(),readers=new Set(),used={readerOnly:0,joint:0};
  for(const r of csv(table)){
    if(r.script!==script)continue;
    const role=roles.get(r.subject),d=Number(r.session)-1,x=r.woord.toLowerCase();
    if(!role||!Number.isInteger(d)||d<0||d>3||!lists[d].has(x))throw Error('response provenance');
    const key=r.subject+'/'+d+'/'+x;if(seen.has(key))throw Error('duplicate response');seen.add(key);
    const {kind,block}=lists[d].get(x);
    if(role!=='reserved'||kind==='evaluation')continue;
    const split=kind==='development'?'readerOnly':'joint';
    if(split==='joint'&&x.length!==8)throw Error('expected length 8');
    const y=r.response.toLowerCase(),score=r.score.toLowerCase();
    if(!/^[a-z]+$/.test(x)||!y||[...y].some(c=>!ALPHABET.includes(c)))throw Error('unsupported observation alphabet');
    if(!['true','false','1','0'].includes(score)||((x===y)!==['true','1'].includes(score)))throw Error('author score mismatch');
    const g=groups[d][block]??={readerOnly:[],joint:[]};
    g[split].push({x,y,reader:r.subject});used[split]++;readers.add(r.subject);
  }
  if(readers.size!==4)throw Error('reserved reader count');
  return {groups,used,readers:readers.size};
}
function combine(xs){
  let n=0,ll=0,events={},byReader={};
  for(const x of xs){
    n+=x.n;ll+=x.ll;
    for(const [k,v] of Object.entries(x.events)){
      const a=events[k]??={observed:0,predicted:0,brier:0};for(const q of Object.keys(a))a[q]+=v[q];
    }
    for(const [k,v] of Object.entries(x.byReader)){
      const a=byReader[k]??={n:0,ll:0};a.n+=v.n;a.ll+=v.ll;
    }
  }
  if(!n)throw Error('empty evaluation');return {n,ll,events,byReader};
}
function evaluation(ctx,reserved,frozen){
  const freq={br:[0,0,0,0],cb:[0,0,0,0]};
  if(Math.abs(cal(ctx,null).mean_nll-frozen.reference.mean_nll)>1e-10||
     Math.abs(cal(ctx,freq).mean_nll-frozen.frequency.mean_nll)>1e-10)throw Error('nuisance replay mismatch');
  const methods={reference:null,frequency:freq};
  for(const k of ['fixed','adapted'])if(frozen.eligible[k]){
    const b=frozen.selected[k],r=k==='fixed'?frozen.shared[0]:frozen.adapted[0];
    if(Math.abs(cal(ctx,b).mean_nll-r.calibration.mean_nll)>1e-10)throw Error('calibration replay mismatch');
    methods[k]=b;
  }
  const result={};
  for(const [name,beta] of Object.entries(methods)){
    result[name]={};
    for(const split of ['readerOnly','joint']){
      const groups=[],resid={br:{inferred:newMatrix(),expected:newMatrix()},cb:{inferred:newMatrix(),expected:newMatrix()}};
      for(const c of ctx){
        const Q=beta?choice(c.F,c.bias,beta[c.script]):null,per=[];
        for(const b of c.blocks){
          const rows=reserved[c.script].groups[c.day-1]?.[b.name]?.[split]??[];
          if(!rows.length)continue;
          const m=Q?replace(b.m,Q):b.m;
          per.push(measure(rows,m));
          if(Q){
            const s={I:0,D:0,S:0,T:0,pi:Array(A).fill(0),C:Array.from({length:L},()=>Array(A).fill(0))};
            posterior(compress(rows),m,s);
            for(let i=0;i<L;i++){
              const n=total(s.C[i].slice(0,L))-s.C[i][i];
              for(let j=0;j<L;j++)if(i!==j){
                resid[c.script].inferred[i][j]+=s.C[i][j];
                resid[c.script].expected[i][j]+=n*Q[i][j];
              }
            }
          }
        }
        if(per.length)groups.push({script:c.script,day:c.day,m:combine(per)});
      }
      const all=combine(groups.map(g=>g.m));
      const scripts=Object.fromEntries(['br','cb'].map(s=>[s,summary(combine(groups.filter(g=>g.script===s).map(g=>g.m)))]));
      result[name][split]={all,scripts,groups:groups.map(({script,day,m})=>({script,day,...summary(m)})),
        residuals:Qsummary(beta,resid)};
    }
  }
  const output={};
  for(const [name,r] of Object.entries(result)){
    output[name]={};
    for(const split of ['readerOnly','joint']){
      const v=r[split],b=result.frequency[split].all;
      const deltas=Object.entries(v.all.byReader).map(([id,a])=>{
        const d=b.byReader[id];if(!d||d.n!==a.n)throw Error('unpaired reserved');
        return (a.ll-d.ll)/a.n;
      }).sort((a,b)=>a-b);
      output[name][split]={...summary(v.all),by_script:v.scripts,by_day:v.groups,
        paired_reader_mean_loglik_delta_sorted:deltas,alignment_posterior_residuals:v.residuals};
    }
  }
  return {counts:Object.fromEntries(Object.entries(reserved).map(([s,r])=>[s,{...r.used,readers:r.readers}])),models:output};
}
function Qsummary(beta,resid){
  if(!beta)return null;
  return Object.fromEntries(Object.entries(resid).map(([s,r])=>{
    let pairs=[];
    for(let i=0;i<L;i++)for(let j=0;j<L;j++)if(i!==j){
      const inferred=r.inferred[i][j],expected=r.expected[i][j];
      pairs.push({from:String.fromCharCode(i+97),to:String.fromCharCode(j+97),inferred,expected,residual:inferred-expected});
    }
    const sorted=pairs.slice().sort((a,b)=>b.residual-a.residual);
    return [s,{total_inferred:total(pairs.map(p=>p.inferred)),total_expected:total(pairs.map(p=>p.expected)),
      highest_positive:sorted.slice(0,10),highest_negative:sorted.slice(-10).reverse(),pairs}];
  }));
}
export { prepareReserved, evaluation };
