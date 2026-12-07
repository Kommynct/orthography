// Phase160 bounded scoring, using order-preserving doubled ranks from FROZEN.json.
// Only pooled sufficient statistics and anonymous reader sums, never trial records.
const N=68,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((x,y)=>x+y,0),mean=a=>sum(a)/a.length;
function check(x,msg){if(!x)throw Error(msg)}
function lower(a,x){return a.filter(v=>v<x).length+(a.filter(v=>v===x).length-1)/2}
function score(frozen,inputs,start,schema){
 let g=frozen,models={uniform:null,...frozen.ranks},names=Object.keys(models);
 check(start>=0&&start%10===0&&inputs.length===10&&start+10<=50,"batch");
 let result={start,stop:start+inputs.length,total:0,valid:0,correct:0,wrong:0,empty:0,illegal:0,practice:0,other:0,zero_rotation_trials:0,zero_wrong:0,coverage:Array(N).fill(0),readerCoverage:[],rotation:{},pairs:{},scores:{}};
 const make=()=>({per:range(N).map(()=>[0,0,0]),readers:[],top1:0,top2:0,zero:[0,0,0,0,0],predicted:{}});
 for(let n of names)result.scores[n]=make();
 for(let i=0;i<inputs.length;i++){
  let r=schema(inputs[i],g);result.readerCoverage.push({n:r.trials.length,targets:r.targets,empty:r.empty,illegal:r.illegal});
  for(let k of ["empty","illegal","practice","other"])result[k]+=r[k];
  for(let n of names)result.scores[n].readers.push([0,0,0]);
  for(let x of r.trials){
   result.total++;result.coverage[x.t]++;let zero=x.rot.every(a=>a===0);result.zero_rotation_trials+=+zero;
   for(let a of x.rot)result.rotation[a]=(result.rotation[a]||0)+1;
   if(x.j<0)continue;result.valid++;if(x.j===x.t){result.correct++;continue}
   result.wrong++;result.zero_wrong+=+zero;
   let rivals=x.opts.filter(j=>j!==x.t),response=rivals.indexOf(x.j);check(rivals.length===5&&response>=0,"rivals");
   const pair=j=>x.t*N+j;
   for(let j of rivals){let p=result.pairs[pair(j)]??[0,0];p[0]+=+(j===x.j);p[1]++;result.pairs[pair(j)]=p}
   for(let n of names){
    let m=models[n],s=result.scores[n],d=rivals.map(j=>m?m[x.t][j]:0),z=d[response],r=1-lower(d,z)/4;
    let w=d.map(v=>Math.exp(-lower(d,v))),q=w.map(v=>v/sum(w)),loss=-Math.log(q[response]),l=d.filter(v=>v<z).length,e=d.filter(v=>v===z).length;
    let t1=Math.max(0,Math.min(1,(1-l)/e)),t2=Math.max(0,Math.min(1,(2-l)/e));
    let p=s.per[x.t],u=s.readers[i];p[0]++;p[1]+=r;p[2]+=loss;u[0]++;u[1]+=r;u[2]+=loss;s.top1+=t1;s.top2+=t2;
    if(zero){s.zero[0]++;s.zero[1]+=r;s.zero[2]+=loss;s.zero[3]+=t1;s.zero[4]+=t2}
    for(let k=0;k<5;k++){let j=pair(rivals[k]);s.predicted[j]=(s.predicted[j]||0)+q[k]}
   }
  }
 }
 check(result.total===result.valid+result.empty+result.illegal&&result.valid===result.correct+result.wrong,"counts");return result;
}
function combine(frozen,shards){
 let names=["uniform",...Object.keys(frozen.ranks)],R=50;
 check(shards.length===5&&shards.every((s,i)=>s.start===10*i&&s.stop===10*(i+1)),"complete shard sequence");
 let all={};for(let k of ["total","valid","correct","wrong","empty","illegal","practice","other","zero_rotation_trials","zero_wrong"])all[k]=sum(shards.map(s=>s[k]));
 check(all.total===all.valid+all.empty+all.illegal&&all.valid===all.correct+all.wrong&&all.wrong>0,"merged counts");
 all.readers=R;all.coverage=range(N).map(i=>sum(shards.map(s=>s.coverage[i])));all.readerCoverage=shards.flatMap(s=>s.readerCoverage);all.rotation={};
 for(let s of shards)for(let [k,v] of Object.entries(s.rotation))all.rotation[k]=(all.rotation[k]||0)+v;
 let pairs={};for(let s of shards)for(let [k,v] of Object.entries(s.pairs)){let p=pairs[k]??[0,0];p[0]+=v[0];p[1]+=v[1];pairs[k]=p}
 all.pairs=pairs;check(sum(Object.values(pairs).map(x=>x[0]))===all.wrong&&sum(Object.values(pairs).map(x=>x[1]))===all.wrong*5,"pair coverage");
 let merged={};for(let n of names){
  let sub=shards.map(s=>s.scores[n]),per=range(N).map(i=>range(3).map(k=>sum(sub.map(s=>s.per[i][k])))),readers=sub.flatMap(s=>s.readers),pred={};
  for(let s of sub)for(let [k,v] of Object.entries(s.predicted))pred[k]=(pred[k]||0)+v;
  check(Math.abs(sum(Object.values(pred))-all.wrong)<1e-9&&sum(per.map(x=>x[0]))===all.wrong,"pred mass");
  let rows=range(N).filter(i=>per[i][0]).map(i=>{
   let count=per[i][0],rivals=range(N).filter(j=>pairs[i*N+j]?.[1]>0),highest=Math.max(...rivals.map(j=>pairs[i*N+j][0])),tops=rivals.filter(j=>pairs[i*N+j][0]===highest),p=rivals.map(j=>pred[i*N+j]);
   let tail=rivals.length>1?mean(tops.map(j=>lower(p,pred[i*N+j])/(rivals.length-1))):null;
   return {target:i,wrong:count,rank:per[i][1]/count,nll:per[i][2]/count,offered_rivals:rivals.length,top_rivals:tops,top_count:highest,top_pred:tops.map(j=>pred[i*N+j]),tail_rank:tail,row_L1:sum(rivals.map(j=>Math.abs(pairs[i*N+j][0]-pred[i*N+j])))/count}
  });
  let zr=range(5).map(k=>sum(sub.map(s=>s.zero[k]))),ranked=rows.filter(x=>x.tail_rank!==null);
  merged[n]={readers,wrong_rank:sum(per.map(x=>x[1]))/all.wrong,wrong_nll:sum(per.map(x=>x[2]))/all.wrong,top1:sum(sub.map(s=>s.top1))/all.wrong,top2:sum(sub.map(s=>s.top2))/all.wrong,macro_rank:mean(rows.map(x=>x.rank)),worst_target_rank:Math.min(...rows.map(x=>x.rank)),targets_with_errors:rows.length,represented_pairs:Object.values(pairs).filter(x=>x[0]>0).length,offered_pairs:Object.keys(pairs).length,macro_tail_rank:ranked.length?mean(ranked.map(x=>x.tail_rank)):null,row_balanced_L1:mean(rows.map(x=>x.row_L1)),rows,predicted:pred,zero_rotation:zr[0]?{n:zr[0],rank:zr[1]/zr[0],nll:zr[2]/zr[0],top1:zr[3]/zr[0],top2:zr[4]/zr[0]}:{n:0,status:"untested"}};
 }
 let seed=16001;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
 let boots=range(2000).map(()=>range(R).map(()=>Math.floor(rand()*R)));
 let quant=a=>{a.sort((x,y)=>x-y);return [.025,.5,.975].map(p=>a[Math.floor((a.length-1)*p)])};
 for(let n of names){
  let m=merged[n];m.bootstrap={};
  for(let base of ["uniform","pixel64"]){
   let b=merged[base],diff=m.readers.map((r,i)=>{check(r[0]===b.readers[i][0],"paired reader");return [r[0],r[1]-b.readers[i][1],r[2]-b.readers[i][2]]});
   let v=boots.map(s=>range(3).map(k=>sum(s.map(i=>diff[i][k])))).filter(x=>x[0]);
   m.bootstrap[base]={rank_delta:quant(v.map(x=>x[1]/x[0])),nll_delta:quant(v.map(x=>x[2]/x[0]))};
  }
 }
 for(let m of Object.values(merged))delete m.readers;
 all.results=merged;all.labels=frozen.labels;all.paths=frozen.paths;all.cost=frozen.cost;return all;
}
return {score,combine};
