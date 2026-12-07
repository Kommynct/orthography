// Phase121 response gate correction. Coarsened event model only.
import { csv, prepare, fitModel, events, observedProb, VARIANTS, initial } from './response_benchmark.mjs';
const MODELS=['original','constant','length'];
const RIDGES=[1,4,16];
function category(x,y){return x===y?0:y==='.'?1:2;}
function gate(theta,n){
  const t=n-6;
  const a=theta[0]+(theta.length===4?theta[2]*t:0);
  const b=theta[1]+(theta.length===4?theta[3]*t:0);
  const m=Math.max(0,a,b),v=[Math.exp(a-m),Math.exp(b-m),Math.exp(-m)];
  const z=v[0]+v[1]+v[2];return v.map(x=>x/z);
}
function solve(A,b){
  A=A.map((r,i)=>r.concat(b[i]));const n=b.length;
  for(let k=0;k<n;k++){
    let p=k;for(let i=k+1;i<n;i++)if(Math.abs(A[i][k])>Math.abs(A[p][k]))p=i;
    if(Math.abs(A[p][k])<1e-12)throw Error('singular gate Hessian');
    [A[k],A[p]]=[A[p],A[k]];const v=A[k][k];for(let j=k;j<=n;j++)A[k][j]/=v;
    for(let i=0;i<n;i++)if(i!==k){const z=A[i][k];for(let j=k;j<=n;j++)A[i][j]-=z*A[k][j];}
  }
  return A.map(r=>r[n]);
}
function gateFit(rows,ridge=null){
  const by=new Map();
  for(const {x,y} of rows){let a=by.get(x.length);if(!a)by.set(x.length,a=[0,0,0]);a[category(x,y)]++;}
  let a=by.get(6);if(!a)by.set(6,a=[0,0,0]);for(let k=0;k<3;k++)a[k]+=.25;
  const dim=ridge===null?2:4;
  let theta=Array(dim).fill(0);
  function objective(t,deriv){
    let ll=0,g=Array(dim).fill(0),H=Array.from({length:dim},()=>Array(dim).fill(0));
    for(const [n,c] of by){
      const p=gate(t,n),N=c.reduce((x,y)=>x+y,0),v=n-6;
      for(let k=0;k<3;k++)ll+=c[k]*Math.log(p[k]);
      if(deriv)for(let i=0;i<dim;i++){
        const ki=i%2,xi=i<2?1:v;g[i]+=xi*(c[ki]-N*p[ki]);
        for(let j=0;j<dim;j++){const kj=j%2,xj=j<2?1:v;H[i][j]+=N*xi*xj*p[ki]*((ki===kj?1:0)-p[kj]);}
      }
    }
    if(ridge!==null)for(let i=2;i<dim;i++){ll-=ridge*t[i]**2/2;g[i]-=ridge*t[i];H[i][i]+=ridge;}
    return {ll,g,H};
  }
  for(let i=0;i<40;i++){
    const z=objective(theta,true);
    if(Math.max(...z.g.map(Math.abs))<1e-8)break;
    const d=solve(z.H,z.g);
    let accepted=false;
    for(let j=0;j<24;j++){
      const t=theta.map((x,k)=>x+d[k]*2**(-j));
      if(objective(t,false).ll>=z.ll-1e-12){theta=t;accepted=true;break;}
    }
    if(!accepted)throw Error('gate ascent failed');
  }
  return theta;
}
function baseProb(x,y,m){
  let v=m.p.reduce((s,p,j)=>s+m.w[j]*observedProb(x,y,p,m.coarse),0);
  if(m.atoms)v+=m.w[m.p.length]*+(x===y)+m.w[m.p.length+1]*+(y==='.');
  if(!(v>0&&Number.isFinite(v)))throw Error('invalid base likelihood');
  return v;
}
function predictions(x,y,model,theta){
  const e=events(x,model),p=baseProb(x,y,model);
  if(theta===null)return {p,e};
  const [a,b,c]=gate(theta,x.length),other=1-e.exact-e.singleDot;
  if(!(other>0))throw Error('invalid other mass');
  const k=category(x,y);
  const q=k===0?a:k===1?b:c*p/other;
  return {p:q,e:{exact:a,singleDot:b,anyDot:b+c*(e.anyDot-e.singleDot)/other,
    lengthMismatch:(x.length!==1?b:0)+c*(e.lengthMismatch-(x.length!==1?e.singleDot:0))/other}};
}
function evaluate(rows,models,theta){
  let groups={};
  for(const r of rows){
    const pred=predictions(r.x,r.y,models[r.block],theta?theta[r.block]:null);
    const truth={exact:r.x===r.y,singleDot:r.y==='.',anyDot:r.y.includes('.'),lengthMismatch:r.x.length!==r.y.length};
    for(const key of ['all',String(r.x.length)]){
      const a=groups[key]??={n:0,ll:0,events:{}};a.n++;a.ll+=Math.log(pred.p);
      for(const [k,p] of Object.entries(pred.e)){
        if(!Number.isFinite(p)||p<-1e-9||p>1+1e-9)throw Error('invalid calibrated event probability');
        const z=a.events[k]??={observed:0,predicted:0,brier:0},v=+truth[k];
        z.observed+=v;z.predicted+=p;z.brier+=(p-v)**2;
      }
    }
  }
  return Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,{n:v.n,mean_loglik:v.ll/v.n,
    events:Object.fromEntries(Object.entries(v.events).map(([e,z])=>[e,Object.fromEntries(Object.entries(z).map(([l,x])=>[l,x/v.n]))]))}]));
}
function extra(table,participantText,listTexts,script){
  const ids=participantText.trim().split(/\r?\n/).slice(1).map(l=>l.split('\t')).filter(p=>p[1]===script).map(p=>'sub-'+p[0]).sort();
  if(ids.length!==40)throw Error('reader roster mismatch');
  const roles=new Map(ids.map((id,i)=>[id,i%5<3?'development':i%5===3?'calibration':null]));
  const lists=listTexts.map((s,day)=>new Map(csv(s).map((r,i)=>[r.nlWrd.toLowerCase(),
    {held:i%20>=15&&i%20<18,block:i<20?(day===0?'novel':'seen'):i<40?'pseudo':'novel'}])));
  const out=Array.from({length:4},()=>({development:[],calibration:[]}));
  for(const r of csv(table)){
    if(r.script!==script)continue;
    const role=roles.get(r.subject);if(!role)continue;
    const d=Number(r.session)-1,x=r.woord.toLowerCase(),item=lists[d]?.get(x);
    if(!item)throw Error('item provenance mismatch');
    if(!item.held)continue;
    const y=r.response.toLowerCase(),score=r.score.toLowerCase();
    if(!y||!['true','false','1','0'].includes(score)||((x===y)!==['true','1'].includes(score)))throw Error('coarsened score mismatch');
    out[d][role].push({x,y,block:item.block});
  }
  return out;
}
function runLength(p,ext,day){
  const groups=p.groups[day-1],keys=Object.keys(groups).sort();
  const prior=fitModel(keys.flatMap(k=>groups[k].development),VARIANTS[0],initial(),12).model.p[0];
  const models=Object.fromEntries(keys.map(k=>[k,fitModel(groups[k].development,VARIANTS.find(v=>v.name==='shared_whole_report'),prior,12).model]));
  const rows=split=>keys.flatMap(k=>groups[k][split].map(r=>({...r,block:k})));
  const cal=rows('calibration'),constant=Object.fromEntries(keys.map(k=>[k,gateFit(groups[k].development)]));
  const grid=RIDGES.map(r=>{const t=Object.fromEntries(keys.map(k=>[k,gateFit(groups[k].development,r)]));return {ridge:r,theta:t,score:evaluate(cal,models,t).all.mean_loglik};});
  grid.sort((a,b)=>b.score-a.score||b.ridge-a.ridge);
  const selected=grid[0];
  const gates={original:null,constant,length:selected.theta};
  const out={day,selected_ridge:selected.ridge,grid:grid.map(({ridge,score})=>({ridge,score})),length_gate: selected.theta,constant_gate:constant,results:{}};
  for(const name of MODELS){const t=gates[name];out.results[name]={calibration:evaluate(cal,models,t),
    new_calibration_reader_item_pairs:evaluate(ext[day-1].calibration,models,t),
    new_development_reader_item_pairs:evaluate(ext[day-1].development,models,t),
    prior_joint_retrospective:evaluate(rows('joint'),models,t)};}
  return out;
}
function selftest(){
  const rows=[];
  for(const n of [4,5,6,7])for(let i=0;i<100;i++){
    const x='a'.repeat(n);rows.push({x,y:i<100-15*n?x:i<110-15*n?'.':'b'});
  }
  const a=gateFit(rows),b=gateFit(rows,1);
  const p4=gate(b,4),p7=gate(b,7);
  if(!(p4[0]>p7[0])||Math.abs(gate(a,4)[0]-gate(a,8)[0])>1e-12)throw Error('length gate direction');
  for(const n of [4,8])if(Math.abs(gate(b,n).reduce((u,v)=>u+v,0)-1)>1e-12)throw Error('gate normalization');
  const m=fitModel([{x:'abcd',y:'abcd'},{x:'abcd',y:'.'},{x:'abcd',y:'ab.d'}],VARIANTS[2],initial(),12).model;
  for(const y of ['abcd','.','ab.d']){const z=predictions('abcd',y,m,b);if(!(z.p>0&&z.p<=1))throw Error('normalized hurdle');}
  return {monotone_fixture:true,constant_gate:true,normalization:true,finite_hurdle:true};
}
export {extra,runLength,selftest};
