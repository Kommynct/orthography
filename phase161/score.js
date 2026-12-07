// Phase161 scorer extension: per-trial set-conditioned elastic costs.
// Original Phase160 fixed-model metrics and splits unchanged.
const names=["elastic_replay","shared_frame","credit_only"];
function check(x,m){if(!x)throw Error(m)}
function replaceOnce(s,a,b){check(s.split(a).length===2,"unexpected frozen scorer source: "+a);return s.replace(a,b)}
function setup(frozen,benchmarkSource,shardSource){
 let b=replaceOnce(benchmarkSource,'need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length)','need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length||(x.length>h.indexOf("trial_type")&&x[h.indexOf("trial_type")]==="survey-text"))');
 let s=replaceOnce(shardSource,'function score(frozen,inputs,start,schema){','function score(frozen,inputs,start,schema,dynamic){');
 s=replaceOnce(s,'const pair=j=>x.t*N+j;','const dynamicCosts=dynamic(x,rivals);const pair=j=>x.t*N+j;');
 s=replaceOnce(s,'d=rivals.map(j=>m?m[x.t][j]:0)','d=dynamicCosts[n]||rivals.map(j=>m?m[x.t][j]:0)');
 s=replaceOnce(s,'for(let base of ["uniform","pixel64"]){','for(let base of ["uniform","pixel64","dinov3_base_layer13","symbolic","elastic_replay"]){');
 let g={...frozen,ranks:{...frozen.ranks,...Object.fromEntries(names.map(n=>[n,null]))}};
 return {g,schema:Function(b)().schema,scorer:Function(s)()};
}
function score(frozen,benchmarkSource,shardSource,inputs,start,rd,near=.001){
 let {g,schema,scorer}=setup(frozen,benchmarkSource,shardSource);
 let audit={wrong_trials:0,baseline_near_rival_pairs:0,baseline_near_trials:0,shared_changed_pair_orders:0,shared_changed_trial_orders:0,credit_changed_pair_orders:0,credit_changed_trial_orders:0,shared_actual_rank_changed:0,credit_actual_rank_changed:0,shared_max_abs_cost_delta:0,multi_ring_query_trials:0,query_any_multiring_ref_trials:0};
 function dynamic(x,rivals){
  let row=rd.row(x.t,x.opts),rr=rivals.map(j=>row[x.opts.indexOf(j)]);
  let a=rr.map(z=>z.cost),b=rr.map(z=>z.gcost),c=rr.map(z=>z.credit);check([...a,...b,...c].every(Number.isFinite),"finite dynamic cost");audit.wrong_trials++;
  if(rd.entries[x.t].levels.some(l=>l.rings.length>1))audit.multi_ring_query_trials++;
  if(x.opts.some(j=>rd.entries[j].levels.some(l=>l.rings.length>1)))audit.query_any_multiring_ref_trials++;
  let nt=0,sp=0,cp=0;
  for(let i=0;i<5;i++){audit.shared_max_abs_cost_delta=Math.max(audit.shared_max_abs_cost_delta,Math.abs(a[i]-b[i]));for(let j=i+1;j<5;j++){
   if(Math.abs(a[i]-a[j])<=near)nt++;
   if(Math.sign(a[i]-a[j])!==Math.sign(b[i]-b[j]))sp++;
   if(Math.sign(a[i]-a[j])!==Math.sign(c[i]-c[j]))cp++;
  }}
  audit.baseline_near_rival_pairs+=nt;audit.baseline_near_trials+=+(nt>0);audit.shared_changed_pair_orders+=sp;audit.shared_changed_trial_orders+=+(sp>0);audit.credit_changed_pair_orders+=cp;audit.credit_changed_trial_orders+=+(cp>0);
  let j=rivals.indexOf(x.j),rk=(d)=>d.filter(v=>v<d[j]).length+(d.filter(v=>v===d[j]).length-1)/2;
  audit.shared_actual_rank_changed+=+(rk(a)!==rk(b));audit.credit_actual_rank_changed+=+(rk(a)!==rk(c));
  return {elastic_replay:a,shared_frame:b,credit_only:c};
 }
 let result=scorer.score(g,inputs,start,schema,dynamic);
 check(result.wrong===audit.wrong_trials,"wrong count");result.audit=audit;result.cached_pairs=rd.cache.size;
 result.geometry=rd.entries.map(a=>a.levels.map(l=>({rings:l.rings.length,samples:l.rings.reduce((s,r)=>s+r.m,0),holes:l.rings.filter(r=>r.polarity<0).length})));
 check(result.geometry.every(a=>a.every(l=>l.rings>0&&l.samples>=6)),"empty geometry level");
 return result;
}
function combine(frozen,benchmarkSource,shardSource,shards){
 let {g,scorer}=setup(frozen,benchmarkSource,shardSource),result=scorer.combine(g,shards);
 result.audit={};for(let [k,v] of Object.entries(shards[0].audit))result.audit[k]=k==="shared_max_abs_cost_delta"?Math.max(...shards.map(s=>s.audit[k])):shards.reduce((a,s)=>a+s.audit[k],0);
 check(shards.every(s=>JSON.stringify(s.geometry)===JSON.stringify(shards[0].geometry)),"geometry changed");
 result.geometry=shards[0].geometry;return result;
}
return {score,combine};
