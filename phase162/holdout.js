// Phase162 holdout adapter. Frozen predictors unchanged.
const N=68,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
function check(v,m){if(!v)throw Error(m)}
function patch(s,a,b){check(s.split(a).length===2,"unexpected pinned source "+a);return s.replace(a,b)}
function holdSources(shards){
 let s=patch(shards,'start>=0&&start%10===0&&inputs.length===10&&start+10<=50','start>=0&&start%10===0&&start<75&&inputs.length===Math.min(10,75-start)');
 s=patch(s,'let names=["uniform",...Object.keys(frozen.ranks)],R=50;','let names=["uniform",...Object.keys(frozen.ranks)],R=75;');
 s=patch(s,'shards.length===5&&shards.every((s,i)=>s.start===10*i&&s.stop===10*(i+1))','shards.length===8&&shards.every((s,i)=>s.start===10*i&&s.stop===Math.min(75,10*(i+1)))');
 return s;
}
function score(f,B,H,S,inputs,start,rd,near){
 check(f.hold.length===75&&f.dev.length===50&&f.hold.every(x=>!f.dev.some(y=>x.path===y.path||x.sha===y.sha)),"manifest");
 let model=Function(S)(),schema=Function(patch(B,'need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length)','need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length||(x.length>h.indexOf("trial_type")&&x[h.indexOf("trial_type")]==="survey-text"))'))().schema;
 let result=model.score(f,B,holdSources(H),inputs,start,rd,near),opportunities={};
 for(let raw of inputs){
  let s=schema(raw,f);for(let x of s.trials){if(x.j<0)continue;for(let j of x.opts){if(j===x.t)continue;let k=x.t*N+j;opportunities[k]=(opportunities[k]||0)+1}}
 }
 check(sum(Object.values(opportunities))===5*result.valid,"all-trial offer mass");
 for(let [k,p] of Object.entries(result.pairs))check(p[1]<=(opportunities[k]||0)&&p[0]<=p[1],"nested offers");
 result.all_offers=opportunities;return result;
}
function combine(f,B,H,S,shards){
 const model=Function(S)(),r=model.combine(f,B,holdSources(H),shards),all={};
 for(let s of shards)for(let [k,n] of Object.entries(s.all_offers))all[k]=(all[k]||0)+n;
 check(sum(Object.values(all))===5*r.valid,"merged all-trial offers");r.all_offers=all;
 for(let [k,p] of Object.entries(r.pairs))check(p[1]<=(all[k]||0)&&p[0]<=p[1],"merged nested offers");
 const lower=(a,x)=>a.filter(y=>y<x).length+(a.filter(y=>y===x).length-1)/2;
 r.support={targets:Object.fromEntries([1,2,3,5,10].map(n=>[n,r.results.uniform.rows.filter(x=>x.wrong>=n).length])),observed_pairs:Object.fromEntries([1,2,3,5,10].map(n=>[n,Object.values(r.pairs).filter(x=>x[0]>=n).length])),all_offered_pairs:Object.keys(all).length,unobserved_pairs_offered:Object.keys(all).filter(k=>!(r.pairs[k]?.[0]>0)).length};
 for(let m of Object.values(r.results)){
  m.supported_targets={};m.opportunity_tail={};
  for(let n of [1,2,3,5,10]){
   let rows=m.rows.filter(x=>x.wrong>=n),tail=rows.filter(x=>x.tail_rank!==null);
   m.supported_targets[n]={targets:rows.length,errors:sum(rows.map(x=>x.wrong)),macro_rank:rows.length?mean(rows.map(x=>x.rank)):null,worst_rank:rows.length?Math.min(...rows.map(x=>x.rank)):null,macro_tail_rank:tail.length?mean(tail.map(x=>x.tail_rank)):null};
  }
  for(let n of [2,5,10]){
   let rows=[];
   for(let t=0;t<N;t++){
    let keys=range(N).map(j=>t*N+j).filter(k=>r.pairs[k]?.[1]>=n);
    if(keys.length<2)continue;
    let obs=keys.map(k=>r.pairs[k][0]/r.pairs[k][1]),p=keys.map(k=>(m.predicted[k]||0)/r.pairs[k][1]),best=Math.max(...obs);
    if(best===0)continue;
    let tops=keys.filter((k,i)=>obs[i]===best),rank=mean(tops.map(k=>lower(p,p[keys.indexOf(k)])/(keys.length-1)));
    rows.push({target:t,rivals:keys.length,top_rivals:tops.map(k=>k%N),observed_top_fraction:best,rank});
   }
   m.opportunity_tail[n]={targets:rows.length,rivals:sum(rows.map(x=>x.rivals)),macro_rank:rows.length?mean(rows.map(x=>x.rank)):null,worst_rank:rows.length?Math.min(...rows.map(x=>x.rank)):null,rows};
  }
 }
 r.dev_prominent_pairs=[155,217,560,1096,1294,2912].map(k=>({target:Math.floor(k/N),rival:k%N,observed:r.pairs[k]?.[0]||0,wrong_trial_offers:r.pairs[k]?.[1]||0,all_trial_offers:all[k]||0,predicted:Object.fromEntries(Object.entries(r.results).map(([n,m])=>[n,m.predicted[k]||0]))}));
 return r;
}
return {score,combine,holdSources};
