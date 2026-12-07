// Phase164 selected-fit evaluation and aggregate reader bootstrap.
// If a predictor assigns no wrong mass to an actual wrong trial, wrong
// rank is tied chance and conditional NLL uses an explicitly flagged
// uniform diagnostic fallback; separately report defined-only NLL.
const N=68,K=6,R=50,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((z,x)=>z+x,0),mean=a=>sum(a)/a.length,log=x=>Math.log(Math.max(x,1e-15)),check=(x,m)=>{if(!x)throw Error(m)};
const keys=["n","wrong","nll","multiclass_brier","event_brier","pred_correct","wrong_nll","wrong_rank","wrong_top1","zero_wrong_mass","wrong_nll_defined","wrong_defined"];
const blank=()=>Array(keys.length).fill(0);
const near=(a,b)=>Math.abs(a-b)<=1e-12*Math.max(1,Math.abs(a),Math.abs(b));
const lower=(a,x)=>a.filter(v=>v<x&&!near(v,x)).length+(a.filter(v=>near(v,x)).length-1)/2;
function add(a,b){for(let k=0;k<a.length;k++)a[k]+=b[k]}
function evaluate(f,B,Q,dist,fit,inputs,start){
 let q=Function(Q)(),rows=q.trialRows(f,B,inputs,start),names=Object.keys(fit.fits),scores=Object.fromEntries(names.map(n=>[n,{reader:range(inputs.length).map(blank),target:range(N).map(blank),block_nll:Array(25).fill(0),pred:{},wrong_cond_pred:{}}]));
 let observed={},offers={},errorOffers={};
 for(let x of rows){
  let iswrong=x.y!==x.t,tk=x.q*N,chosen=x.opts[x.y],obs=observed[tk+chosen]||0;observed[tk+chosen]=obs+1;
  for(let j of x.opts){offers[tk+j]=(offers[tk+j]||0)+1;if(iswrong&&j!==x.q)errorOffers[tk+j]=(errorOffers[tk+j]||0)+1}
  let predictions={};
  for(let name of q.MODELS){
   let D=dist.M[name];
   for(let kind of ["gaussian","softmax","nearest"]){
    let id=name+"_"+kind,p=fit.fits[id][x.block],raw=kind==="gaussian"?q.gaussian(D,x.q,x.opts,[p.scale]).probs[0]:q.soft(D,x.q,x.opts,[p.scale])[0];
    predictions[id]=q.mixture(raw,p.lapse);
   }
  }
  for(let [id,p] of Object.entries(predictions)){
   check(p.every(v=>Number.isFinite(v)&&v>=0&&v<=1+1e-12)&&Math.abs(sum(p)-1)<1e-10,"normalized probability");
   let s=scores[id],v=blank(),correct=+(x.y===x.t),pc=p[x.t];v[0]=1;v[1]=+iswrong;v[2]=-log(p[x.y]);v[3]=sum(p.map((z,i)=>(z-+(i===x.y))**2));v[4]=(pc-correct)**2;v[5]=pc;
   for(let k=0;k<K;k++){let j=tk+x.opts[k];s.pred[j]=(s.pred[j]||0)+p[k]}
   if(iswrong){
    let pp=p.filter((_,j)=>j!==x.t),r=x.y-(x.y>x.t?1:0),mass=sum(pp),conditional=mass>0?pp.map(z=>z/mass):pp.map(()=>1/(K-1)),z=conditional[r];
    v[6]=-log(z);v[7]=lower(conditional,z)/(K-2);let h=Math.max(...conditional);v[8]=near(z,h)?1/conditional.filter(x=>near(x,h)).length:0;
    v[9]=+(mass===0);if(mass>0){v[10]=v[6];v[11]=1}
    let idx=0;for(let k=0;k<K;k++)if(k!==x.t){let j=tk+x.opts[k];s.wrong_cond_pred[j]=(s.wrong_cond_pred[j]||0)+conditional[idx++]}
   }
   add(s.reader[x.reader-start],v);add(s.target[x.q],v);s.block_nll[x.block]+=v[2];
  }
 }
 let n=rows.length,wrong=rows.filter(x=>x.y!==x.t).length;
 check(sum(Object.values(observed))===n&&sum(Object.values(offers))===K*n&&sum(Object.values(errorOffers))===(K-1)*wrong,"counts");
 return {start,stop:start+inputs.length,n,wrong,observed,offers,errorOffers,scores};
}
function combine(f,fit,shards){
 check(shards.length===5&&shards.every((s,i)=>s.start===10*i&&s.stop===10*i+10),"shards");
 let n=sum(shards.map(s=>s.n)),wrong=sum(shards.map(s=>s.wrong));check(n===3400&&wrong===65,"DEV totals");
 function mergeMaps(m){let out={};for(let x of m)for(let [k,v] of Object.entries(x))out[k]=(out[k]||0)+v;return out}
 let observed=mergeMaps(shards.map(s=>s.observed)),offers=mergeMaps(shards.map(s=>s.offers)),errorOffers=mergeMaps(shards.map(s=>s.errorOffers)),names=Object.keys(fit.fits),results={};
 let wrongObserved=Object.fromEntries(Object.entries(observed).filter(([k])=>Math.floor(+k/N)!==+k%N));
 check(sum(Object.values(wrongObserved))===wrong,"wrong pair count");
 const metrics=v=>({n:v[0],wrong:v[1],full_nll:v[2]/v[0],multiclass_brier:v[3]/v[0],correct_event_brier:v[4]/v[0],pred_correct:v[5]/v[0],observed_correct:1-v[1]/v[0],wrong_nll:v[1]?v[6]/v[1]:null,wrong_rank:v[1]?v[7]/v[1]:null,wrong_top1:v[1]?v[8]/v[1]:null,zero_wrong_mass:v[9],wrong_nll_defined:v[11]?v[10]/v[11]:null,wrong_defined:v[11]});
 let coverage={targets:range(N).map(t=>sum(shards.map(s=>s.scores[names[0]].target[t][0]))),observed_wrong_pairs:Object.keys(wrongObserved).length,offered_wrong_pairs:Object.keys(offers).filter(k=>Math.floor(+k/N)!==+k%N).length,wrong_trial_offered_pairs:Object.keys(errorOffers).length};
 check(coverage.targets.every(v=>v===50),"target coverage");
 for(let name of names){
  let ss=shards.map(s=>s.scores[name]),readers=ss.flatMap(s=>s.reader),target=range(N).map(i=>{let a=blank();for(let s of ss)add(a,s.target[i]);return a}),tot=blank();for(let a of readers)add(tot,a);check(tot[0]===n&&tot[1]===wrong,"score totals");
  let bn=range(25).map(b=>sum(ss.map(s=>s.block_nll[b])));check(bn.every((v,b)=>Math.abs(v-fit.expected_test_nll[name][b])<1e-8),"first/second pass likelihood mismatch "+name);
  let pred=mergeMaps(ss.map(s=>s.pred)),cond=mergeMaps(ss.map(s=>s.wrong_cond_pred));
  check(Math.abs(sum(Object.values(pred))-n)<1e-7&&Math.abs(sum(Object.values(cond))-wrong)<1e-7,"predicted mass");
  let targetMetrics=target.map((v,t)=>({target:t,...metrics(v),actual_pair_counts:Object.fromEntries(range(N).filter(j=>j!==t&&wrongObserved[t*N+j]>0).map(j=>[j,wrongObserved[t*N+j]]))}));
  let errRows=targetMetrics.filter(x=>x.wrong>0),tails=[];
  for(let x of errRows){
   let t=x.target,ks=range(N).map(j=>t*N+j).filter(k=>errorOffers[k]>0),p=ks.map(k=>cond[k]||0),max=Math.max(...ks.map(k=>wrongObserved[k]||0)),tops=ks.filter(k=>(wrongObserved[k]||0)===max);
   tails.push({target:t,rank:ks.length>1?mean(tops.map(k=>lower(p,p[ks.indexOf(k)])/(ks.length-1))):null,row_L1:sum(ks.map(k=>Math.abs((wrongObserved[k]||0)-(cond[k]||0))))/x.wrong});
  }
  let supported={};
  for(let min of [2,5,10]){
   let rows=[];
   for(let t=0;t<N;t++){
    let ks=range(N).map(j=>t*N+j).filter(k=>k%N!==t&&offers[k]>=min);if(ks.length<2)continue;
    let o=ks.map(k=>(wrongObserved[k]||0)/offers[k]),p=ks.map(k=>(pred[k]||0)/offers[k]),mx=Math.max(...o);if(mx===0)continue;
    let tops=ks.filter((_,i)=>near(o[i],mx));rows.push({target:t,rivals:ks.length,observed_top_rate:mx,top_rivals:tops.map(k=>k%N),rank:mean(tops.map(k=>lower(p,p[ks.indexOf(k)])/(ks.length-1)))});
   }
   supported[min]={targets:rows.length,rivals:sum(rows.map(x=>x.rivals)),macro:rows.length?mean(rows.map(x=>x.rank)):null,worst:rows.length?Math.min(...rows.map(x=>x.rank)):null,rows};
  }
  let pairs=Object.entries(offers).filter(([k])=>Math.floor(+k/N)!==+k%N).map(([k,no])=>({target:Math.floor(+k/N),rival:+k%N,offers:no,observed:wrongObserved[k]||0,predicted:pred[k]||0,abs_count_error:Math.abs((wrongObserved[k]||0)-(pred[k]||0)),abs_rate_error:Math.abs((wrongObserved[k]||0)-(pred[k]||0))/no}));
  let rowL1=range(N).map(t=>sum(pairs.filter(x=>x.target===t).map(x=>x.abs_count_error))/coverage.targets[t]);
  results[name]={...metrics(tot),readers,target:targetMetrics,predicted:pred,conditional_predicted:cond,macro_rank:mean(errRows.map(x=>x.wrong_rank)),worst_target_rank:Math.min(...errRows.map(x=>x.wrong_rank)),conditional_tail_macro:mean(tails.filter(x=>x.rank!==null).map(x=>x.rank)),conditional_row_L1:mean(tails.map(x=>x.row_L1)),absolute_pair_L1_per_trial:sum(pairs.map(x=>x.abs_count_error))/n,absolute_row_L1_per_trial:mean(rowL1),worst_count_pairs:pairs.slice().sort((a,b)=>b.abs_count_error-a.abs_count_error).slice(0,20),worst_rate_pairs_min5:pairs.filter(x=>x.offers>=5).sort((a,b)=>b.abs_rate_error-a.abs_rate_error).slice(0,20),observed_prominent_pairs:pairs.filter(x=>x.observed>=5).sort((a,b)=>b.observed-a.observed),all_trial_opportunity_tail:supported};
 }
 let seed=16401;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
 let boot=range(2000).map(()=>range(R).map(()=>Math.floor(rand()*R))),q=a=>{a.sort((x,y)=>x-y);return [.025,.5,.975].map(p=>a[Math.floor((a.length-1)*p)])};
 for(let name of names){
  let m=results[name],baseNames=["pixel64_nearest","dinov3_gaussian","credit_softmax","spatial_softmax"];m.bootstrap={};
  for(let base of baseNames){let b=results[base],diff=m.readers.map((r,i)=>{let z=b.readers[i];check(r[0]===z[0]&&r[1]===z[1],"paired reader");return [r[0],r[1],r[2]-z[2],r[4]-z[4],r[6]-z[6],r[7]-z[7]]});
   let a=boot.map(s=>range(6).map(k=>sum(s.map(i=>diff[i][k])))).filter(x=>x[0]&&x[1]);
   m.bootstrap[base]={full_nll_delta:q(a.map(x=>x[2]/x[0])),correct_brier_delta:q(a.map(x=>x[3]/x[0])),wrong_nll_delta:q(a.map(x=>x[4]/x[1])),wrong_rank_delta:q(a.map(x=>x[5]/x[1]))};
  }
 }
 for(let n of names)delete results[n].readers;
 return {n,wrong,coverage,observed,offers,errorOffers,results};
}
return {evaluate,combine};
