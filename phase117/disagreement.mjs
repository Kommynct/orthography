// Node CLI: pass exact human, KerNet2 and extracted Phase115 human.json files.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function audit(human,model,physical){
  const labels=human.labels,tasks=["l5","l9","sa","tm","td"],n=labels.length;
  if(n!==10||JSON.stringify(labels)!==JSON.stringify(model.demiralp.labels))throw Error("label mismatch");
  const kernels=Object.fromEntries(tasks.map(t=>[t,Array.from({length:n},()=>Array(n).fill(0))]));
  for(const p of human.pairs)for(const t of tasks)kernels[t][p.i][p.j]=kernels[t][p.j][p.i]=p[t];
  if(JSON.stringify(physical.l9)!==JSON.stringify(human.pairs.map(p=>p.l9)))throw Error("human ordering mismatch");
  const models={outer:model.demiralp.model_variants.original_outer_only.distance_matrix,raw_out_of_domain:model.demiralp.model_variants.direct_raw_out_of_domain.distance_matrix,...Object.fromEntries(physical.rows.map(r=>[`physical_${r.angular_pitch}`,r.distance]))};
  const all={...models,...kernels};
  for(const [name,m] of Object.entries(all)){
    if(m.length!==n||m.some(r=>r.length!==n||r.some(v=>!Number.isFinite(v)||v<0)))throw Error("matrix invalid "+name);
  }
  const sign=(a,b)=>Math.abs(a-b)<=1e-12*Math.max(Math.abs(a),Math.abs(b),1e-30)?0:Math.sign(b-a);
  const cases=[];
  for(let i=0;i<n;i++)for(let j=0;j<n;j++)for(let k=j+1;k<n;k++)if(i!==j&&i!==k)cases.push([i,j,k]);
  if(cases.length!==360)throw Error("case count");
  const ranks=m=>m.map((row,i)=>row.map((d,j)=>{
    if(i===j)return null;
    const r=row.filter((_,k)=>k!==i);
    return (r.filter(x=>sign(x,d)>0).length+.5*(r.filter(x=>sign(x,d)===0).length-1))/(n-2);
  }));
  const rank=Object.fromEntries(Object.entries(models).map(([k,v])=>[k,ranks(v)]));
  const predictions=Object.fromEntries(Object.entries(all).map(([name,m])=>[name,cases.map(([i,j,k])=>sign(m[i][j],m[i][k]))]));
  function score(ids,m,t){
    let win=0,lose=0,abstain=0,humanTie=0;
    for(const id of ids){const a=predictions[m][id],b=predictions[t][id];if(!b)humanTie++;else if(!a)abstain++;else if(a===b)win++;else lose++;}
    return {win,lose,model_tie:abstain,human_tie:humanTie,agreement_non_tied:win+lose?win/(win+lose):null};
  }
  const whole=Object.fromEntries(Object.keys(models).map(m=>[m,Object.fromEntries(tasks.map(t=>[t,score(cases.map((_,i)=>i),m,t)]))]));
  const out=[];
  const names=Object.keys(models);
  for(let a=0;a<names.length;a++)for(let b=a+1;b<names.length;b++){
    const m=names[a],p=names[b];
    const ids=cases.map((_,i)=>i).filter(i=>predictions[m][i]*predictions[p][i]===-1);
    ids.sort((u,v)=>{
      const gap=id=>{const [i,j,k]=cases[id];return Math.min(Math.abs(rank[m][i][j]-rank[m][i][k]),Math.abs(rank[p][i][j]-rank[p][i][k]));};
      return gap(v)-gap(u)||u-v;
    });
    const rows=ids.map(id=>{const [i,j,k]=cases[id];return {anchor:labels[i],rivals:[labels[j],labels[k]],model_nearer:[predictions[m][id]===1?labels[j]:labels[k],predictions[p][id]===1?labels[j]:labels[k]],strength:Math.min(Math.abs(rank[m][i][j]-rank[m][i][k]),Math.abs(rank[p][i][j]-rank[p][i][k])),human_nearer:Object.fromEntries(tasks.map(t=>[t,predictions[t][id]===0?null:predictions[t][id]===1?labels[j]:labels[k]]))}});
    out.push({models:[m,p],reversals:ids.length,full:Object.fromEntries(tasks.map(t=>[t,[score(ids,m,t),score(ids,p,t)]])),top10:Object.fromEntries(tasks.map(t=>[t,[score(ids.slice(0,10),m,t),score(ids.slice(0,10),p,t)]])),cases:rows});
  }
  return {protocol:"phase117-retrospective-disagreement-v1",labels,models:names,human_tasks:tasks,comparisons:cases.length,whole,model_pairs:out};
}
const expected=['75659da4d267ef4f12147ed4f481a3a92bdedacb','9d9d6a254f124c417a413346079935fd42cce171','3313a66e0ffbc014f18d43e09ad9438c917141f9'];
const inputs=process.argv.slice(2);if(inputs.length!==3)throw Error('three input files required');
const data=inputs.map((p,i)=>{const b=readFileSync(p);const sha=createHash('sha1').update('blob '+b.length+'\\0'.replace('\\0','\0')).update(b).digest('hex');if(sha!==expected[i])throw Error('input digest mismatch '+p);return JSON.parse(b.toString('utf8'));});
console.log(JSON.stringify(audit(...data),null,2));
