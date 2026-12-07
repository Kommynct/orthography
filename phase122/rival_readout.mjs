// Conditional wrong-letter recognition, using human string likelihood and fixed nuisance rates.
import { ALPHABET, channel } from '../phase120/edit_channel.mjs';
import { fitModel, VARIANTS, initial, measure, observedProb } from '../phase121/response_benchmark.mjs';
const A=ALPHABET.length,L=26,K=4;
const zero=()=>Array(K).fill(0),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const counts=()=>Array.from({length:L},()=>Array(A).fill(0));
const stats=()=>({I:0,D:0,S:0,T:0,pi:Array(A).fill(0),C:counts()});
const total=a=>a.reduce((s,v)=>s+v,0);
function compress(rows){
  const m=new Map();
  for(const r of rows){const k=r.x+'\t'+r.y;let v=m.get(k);if(!v)m.set(k,v={x:r.x,y:r.y,n:0});v.n++;}
  return [...m.values()];
}
function choice(F,bias,beta){
  return F.map((r,i)=>{
    const l=r.map((f,j)=>i===j?-Infinity:bias[j]-dot(f,beta)),m=Math.max(...l),a=l.map(v=>Math.exp(v-m)),z=total(a);
    return a.map(v=>v/z);
  });
}
function replace(m,Q){
  return {...m,p:m.p.map(p=>({...p,C:p.C.map((r,i)=>{
    const mass=total(r.slice(0,L))-r[i];
    const a=r.map((v,j)=>j<L&&j!==i?mass*Q[i][j]:v);
    if(Math.abs(total(a)-total(r))>1e-12||a.some(v=>v<0||!Number.isFinite(v)))throw Error('emission normalization');
    return a;
  })}))};
}
function posterior(items,m,s=null){
  let ll=0,n=0;
  for(const {x,y,n:w} of items){
    const v=m.p.map(p=>observedProb(x,y,p,m.coarse));
    const z=v.reduce((a,b,j)=>a+b*m.w[j],0)+m.w[m.p.length]*+(x===y)+m.w[m.p.length+1]*+(y==='.');
    if(!(z>0&&Number.isFinite(z)))throw Error('invalid likelihood');
    ll+=w*Math.log(z);n+=w;
    // A dot or blank path cannot contain a letter emission.
    if(s&&/[a-z]/.test(y))for(let j=0;j<v.length;j++){
      const r=w*m.w[j]*v[j]/z;if(r>0)channel(x,y,m.p[j],ALPHABET,r,s);
    }
  }
  return {ll,n};
}
function build(prepared,matrices){
  const contexts=[];
  for(const script of ['br','cb'])for(let day=0;day<4;day++){
    const group=prepared[script].groups[day],blocks=Object.keys(group).sort(),pool=fitModel(blocks.flatMap(k=>group[k].development),VARIANTS[0],initial(),12).model.p[0];
    const c={script,day:day+1,F:matrices[script],blocks:[],bias:null},s=stats();
    for(const k of blocks){
      const rows=group[k],m=fitModel(rows.development,VARIANTS[3],pool,12).model,train=compress(rows.development);
      posterior(train,m,s);
      c.blocks.push({name:k,m,train,cal:compress(rows.calibration)});
    }
    c.bias=Array.from({length:L},(_,j)=>Math.log(1+total(s.C.map((r,i)=>i===j?0:r[j]))));
    contexts.push(c);
  }
  return contexts;
}
function estep(ctx,beta,collect=true){
  let ll=0,n=0;const moments=[];
  for(const c of ctx){
    const Q=choice(c.F,c.bias,beta),s=collect?stats():null;
    for(const b of c.blocks){const z=posterior(b.train,replace(b.m,Q),s);ll+=z.ll;n+=z.n;}
    if(collect)moments.push({c,C:s.C});
  }
  return {ll,n,moments};
}
function objective(moments,beta,lambda,center,grad=true){
  let loss=0,g=zero();
  for(const {c,C} of moments){
    const Q=choice(c.F,c.bias,beta);
    for(let i=0;i<L;i++){
      const n=total(C[i].slice(0,L))-C[i][i];
      for(let j=0;j<L;j++)if(i!==j){
        const v=C[i][j],q=Q[i][j];if(v>0)loss-=v*Math.log(q);
        if(grad)for(let k=0;k<K;k++)g[k]+=(v-n*q)*c.F[i][j][k];
      }
    }
  }
  for(let k=0;k<K;k++){const d=beta[k]-center[k];loss+=lambda*d*d/2;g[k]+=lambda*d;}
  return {loss,g};
}
function mstep(moments,start,lambda,center){
  let b=start.slice(),v=objective(moments,b,lambda,center),step=.01;
  for(let i=0;i<160;i++){
    let accepted=false;
    for(let j=0;j<40;j++){
      const a=b.map((x,k)=>Math.max(0,x-step*v.g[k])),d=a.map((x,k)=>x-b[k]);
      if(Math.max(...d.map(Math.abs))<1e-9)return b;
      const u=objective(moments,a,lambda,center);
      if(u.loss<=v.loss+1e-4*dot(v.g,d)+1e-10){
        const improvement=v.loss-u.loss;b=a;v=u;step=Math.min(step*1.5,1);accepted=true;
        if(improvement<1e-7)return b;break;
      }
      step*=.5;
    }
    if(!accepted)throw Error('M step failed');
  }
  return b;
}
function fit(ctx,lambda,center){
  let b=center.slice(),trace=[];
  const penalized=(ll,v)=>ll-lambda*total(v.map((x,k)=>(x-center[k])**2))/2;
  for(let t=0;t<10;t++){
    const e=estep(ctx,b),before=penalized(e.ll,b);
    if(t===0)trace.push({ll:e.ll,penalized:before,beta:b.slice()});
    const a=mstep(e.moments,b,lambda,center),v=estep(ctx,a,false),after=penalized(v.ll,a);
    if(after<before-1e-6)throw Error('EM objective decreased');
    trace.push({ll:v.ll,penalized:after,beta:a.slice()});
    b=a;if(after-before<1e-5)break;
  }
  return {beta:b,trace};
}
function cal(ctx,betaByScript){
  let ll=0,n=0,groups=[];
  for(const c of ctx){
    const Q=betaByScript?choice(c.F,c.bias,betaByScript[c.script]):null;
    let s=0,t=0;
    for(const b of c.blocks){const z=posterior(b.cal,Q?replace(b.m,Q):b.m);s+=z.ll;t+=z.n;}
    groups.push({script:c.script,day:c.day,n:t,mean_nll:-s/t});ll+=s;n+=t;
  }
  return {n,mean_nll:-ll/n,groups};
}
function run(prepared,matrices){
  const ctx=build(prepared,matrices),freq={br:zero(),cb:zero()};
  const reference=cal(ctx,null),frequency=cal(ctx,freq),shared=[];
  for(const ridge of [.25,2]){
    const f=fit(ctx,ridge,zero()),b={br:f.beta,cb:f.beta};
    shared.push({ridge,betas:b,trace:f.trace,calibration:cal(ctx,b)});
  }
  shared.sort((a,b)=>a.calibration.mean_nll-b.calibration.mean_nll||b.ridge-a.ridge);
  const fixed=shared[0],adapted=[];
  for(const ridge of [2,12]){
    const fits=Object.fromEntries(['br','cb'].map(s=>[s,fit(ctx.filter(c=>c.script===s),ridge,fixed.betas[s])]));
    const b=Object.fromEntries(Object.entries(fits).map(([s,f])=>[s,f.beta]));
    adapted.push({ridge,betas:b,traces:Object.fromEntries(Object.entries(fits).map(([s,f])=>[s,f.trace])),calibration:cal(ctx,b)});
  }
  adapted.sort((a,b)=>a.calibration.mean_nll-b.calibration.mean_nll||b.ridge-a.ridge);
  const eligible={fixed:fixed.calibration.mean_nll<frequency.mean_nll,adapted:adapted[0].calibration.mean_nll<frequency.mean_nll};
  return {reference,frequency,shared,adapted,eligible,selected:{fixed:fixed.betas,adapted:adapted[0].betas},ctx};
}
function audit(){
  const F=Array.from({length:L},(_,i)=>Array.from({length:L},(_,j)=>[Math.abs(i-j),0,0,0]));
  const bias=Array(L).fill(0),C=counts();C[0][1]=20;C[0][2]=4;C[2][3]=20;
  const Q=choice(F,bias,zero()),a=Q.map(r=>total(r));
  if(a.some(x=>Math.abs(x-1)>1e-12)||Q.some((r,i)=>r[i]!==0))throw Error('choice normalization');
  const m=initial(),model={p:[m,m],w:[.3,.3,.2,.2],coarse:true,atoms:true},r=replace(model,Q);
  const v=posterior([{x:'ab',y:'ac',n:1}],r,stats());if(!Number.isFinite(v.ll))throw Error('posterior fixture');
  const moments=[{c:{F,bias},C}],b=mstep(moments,zero(),2,zero());
  if(!(b[0]>0&&b.slice(1).every(x=>x===0)&&objective(moments,b,2,zero()).loss<objective(moments,zero(),2,zero()).loss))throw Error('constrained fit fixture');
  return {choice_normalized:true,emission_mass_preserved:true,posterior_finite:true,fixture_beta:b};
}
export { run, audit, build, choice, replace, posterior, compress, cal };
