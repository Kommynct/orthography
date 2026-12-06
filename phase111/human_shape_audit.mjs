// Independent task audit. No model fitting or synthesis.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';

function audit(files) {
  const tasks=["l5","l9","sa","tm","td"], labels=["circle","square","plus","cross","star","diamond","up","down","left","right"];
  const expected={
    "data/kernels/shape-l5.txt":"d91a95f5084d33c0d05321706b04cbb3f856bacd",
    "data/kernels/shape-l9.txt":"60b04dec8db22c10fd5bb946da9dabc28ec5ff3b",
    "data/kernels/shape-sa.txt":"bbcc485c3d4315044ab2e4d73284a26213b2fae4",
    "data/kernels/shape-tm.txt":"83894c4364d929a14d60ac71df30b5324bcac32f",
    "data/kernels/shape-td.txt":"491b4a58f25678bd3754c428f43ddef8bb8d5c00",
    "data/raw/shape-tm.txt":"26e4b0e5199d1c94cb2e848cc07485a212b22ea9",
    "data/raw/shape-td.txt":"4ae72c37b364b07f4a1e8a247feb6244e99e3fe5"
  };
  const require=(b,m)=>{if(!b)throw Error(m)};
  for(const [path,sha] of Object.entries(expected)) require(files[path]?.sha===sha,`unexpected source: ${path}`);
  const csv=path=>files[path].content.trim().split(/\r?\n/).map(row=>row.split(",").map(Number));
  const kernels=Object.fromEntries(tasks.map(t=>[t,csv(`data/kernels/shape-${t}.txt`)]));
  const pairs=[];
  for(let i=0;i<10;i++)for(let j=i+1;j<10;j++)pairs.push([i,j]);
  for(const [t,k] of Object.entries(kernels)){
    require(k.length===10&&k.every(row=>row.length===10),`kernel size ${t}`);
    for(let i=0;i<10;i++)for(let j=0;j<10;j++)require(Number.isFinite(k[i][j])&&k[i][j]>=0&&k[i][j]<=1&&k[i][j]===k[j][i]&&(i!==j||k[i][j]===0),`bad kernel ${t} ${i} ${j}`);
  }
  const mean=v=>v.reduce((a,b)=>a+b,0)/v.length;
  function rank(v){
    const ix=v.map((_,i)=>i).sort((a,b)=>v[a]-v[b]),r=Array(v.length);
    for(let i=0;i<ix.length;){
      let j=i+1;while(j<ix.length&&v[ix[j]]===v[ix[i]])j++;
      for(let k=i;k<j;k++)r[ix[k]]=(i+j-1)/2;
      i=j;
    }return r;
  }
  function pearson(a,b){
    const am=mean(a),bm=mean(b);
    let xy=0,xx=0,yy=0;
    for(let i=0;i<a.length;i++){const x=a[i]-am,y=b[i]-bm;xy+=x*y;xx+=x*x;yy+=y*y}
    return xy/Math.sqrt(xx*yy);
  }
  function score(k,t,[i,j,l]){
    const a=k[i][j],b=k[i][l];
    if(t==="tm")return a<b?1:a>b?0:0.5;
    const c=k[j][l],m=Math.min(a,b,c);
    return a!==m?0:1/([a,b,c].filter(x=>x===m).length);
  }
  require(score([[0,1,3],[1,0,0.5],[3,0.5,0]],"tm",[0,1,2])===1&&score([[0,1,3],[1,0,0.5],[3,0.5,0]],"td",[0,1,2])===0,"task semantics");
  require(score([[0,1,1],[1,0,1],[1,1,0]],"tm",[0,1,2])===0.5&&score([[0,1,1],[1,0,1],[1,1,0]],"td",[0,1,2])===1/3,"tie semantics");
  const correlations={};
  for(let a=0;a<tasks.length;a++)for(let b=a+1;b<tasks.length;b++){
    const x=pairs.map(([i,j])=>kernels[tasks[a]][i][j]),y=pairs.map(([i,j])=>kernels[tasks[b]][i][j]);
    correlations[`${tasks[a]}:${tasks[b]}`]={pearson:pearson(x,y),spearman:pearson(rank(x),rank(y))};
  }
  const judgments={};
  for(const target of ["tm","td"]){
    const rows=csv(`data/raw/shape-${target}.txt`);
    require(rows.length===20,`subject count ${target}`);
    const subjects=rows.map((r,s)=>{
      require(r.length===414&&r.every(Number.isInteger),`row ${target} ${s}`);
      require(r.slice(0,24).every(x=>x>=0&&x<4),`training ids ${target} ${s}`);
      const test=r.slice(24).map(x=>x-4);
      require(test.every(x=>x>=0&&x<10),`test ids ${target} ${s}`);
      const trials=[],qa=[];
      for(let i=0;i<test.length;i+=3){const triple=test.slice(i,i+3);(new Set(triple).size===3?trials:qa).push(triple)}
      require(trials.length===120&&qa.length===10,`trial counts ${target} ${s}`);
      require(new Set(trials.map(t=>[...t].sort((a,b)=>a-b).join(","))).size===120,`distinct trials ${target} ${s}`);
      require(qa.every(t=>new Set(t).size===2),`QA structure ${target} ${s}`);
      return {trials,qa};
    });
    judgments[target]={
      subjects:subjects.length,trials_per_subject:120,qa_per_subject:10,
      qa_agreement_per_subject:subjects.map(s=>mean(s.qa.map(t=>score(kernels.l5,target,t)))),
      cross_task:{}
    };
    for(const task of tasks.filter(t=>t!==target)){
      const acc=subjects.map(s=>mean(s.trials.map(t=>score(kernels[task],target,t))));
      judgments[target].cross_task[task]={mean:mean(acc),per_subject:acc};
    }
  }
  return {protocol:"phase111-human-shape-v1",inputs:expected,labels,pairs:pairs.map(([i,j])=>({i,j,...Object.fromEntries(tasks.map(t=>[t,kernels[t][i][j]]))})),correlations,judgments};
}

const root=process.argv[2];
if(!root) throw Error('usage: node human_shape_audit.mjs UPSTREAM_CHECKOUT');
const paths=[...['l5','l9','sa','tm','td'].map(t=>`data/kernels/shape-${t}.txt`),...['tm','td'].map(t=>`data/raw/shape-${t}.txt`)];
const files=Object.fromEntries(paths.map(path=>{const buf=readFileSync(join(root,path));return [path,{sha:createHash('sha1').update(`blob ${buf.length}\\0`.replace('\\0','\0')).update(buf).digest('hex'),content:buf.toString('utf8')}] }));
console.log(JSON.stringify(audit(files),null,2));
