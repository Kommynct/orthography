// Numerical tie audit only; frozen Phase162 results and predictors remain unchanged.
// Equal rational opportunity fractions (e.g. uniform 1/5) differ at floating
// roundoff after accumulation. Use a conservative binary64 summation envelope.
function audit(r){
 const N=68,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
 const near=(a,b)=>Math.abs(a-b)<=1e-12*Math.max(1,Math.abs(a),Math.abs(b));
 const rank=(a,x)=>a.filter(y=>y<x&&!near(y,x)).length+(a.filter(y=>near(y,x)).length-1)/2;
 const data={};
 for(let [name,m] of Object.entries(r.results)){
  const out={opportunity_tail:{},count_tail:{},changed_opportunity_rows:0,changed_count_rows:0};
  const byT=[];
  for(let row of m.rows){
   const t=row.target,keys=range(N).map(j=>t*N+j).filter(k=>r.pairs[k]?.[1]>0),p=keys.map(k=>m.predicted[k]||0);
   const best=Math.max(...keys.map(k=>r.pairs[k][0])),tops=keys.filter(k=>r.pairs[k][0]===best);
   const value=keys.length>1?mean(tops.map(k=>rank(p,p[keys.indexOf(k)])/(keys.length-1))):null;
   if(value!==row.tail_rank)out.changed_count_rows++;
   byT.push({target:t,wrong:row.wrong,rank:value});
  }
  for(let n of [1,2,3,5,10]){
   const rows=byT.filter(x=>x.wrong>=n&&x.rank!==null);
   out.count_tail[n]={targets:rows.length,macro_rank:rows.length?mean(rows.map(x=>x.rank)):null,worst_rank:rows.length?Math.min(...rows.map(x=>x.rank)):null,rows};
  }
  for(let n of [2,5,10]){
   let rows=[];
   for(let t=0;t<N;t++){
    const keys=range(N).map(j=>t*N+j).filter(k=>r.pairs[k]?.[1]>=n);
    if(keys.length<2)continue;
    const obs=keys.map(k=>r.pairs[k][0]/r.pairs[k][1]),p=keys.map(k=>(m.predicted[k]||0)/r.pairs[k][1]),best=Math.max(...obs);
    if(best===0)continue;
    const tops=keys.filter((k,i)=>obs[i]===best),value=mean(tops.map(k=>rank(p,p[keys.indexOf(k)])/(keys.length-1)));
    if(value!==m.opportunity_tail[n].rows.find(x=>x.target===t)?.rank)out.changed_opportunity_rows++;
    rows.push({target:t,rivals:keys.length,top_rivals:tops.map(k=>k%N),observed_top_fraction:best,rank:value});
   }
   out.opportunity_tail[n]={targets:rows.length,rivals:sum(rows.map(x=>x.rivals)),macro_rank:rows.length?mean(rows.map(x=>x.rank)):null,worst_rank:rows.length?Math.min(...rows.map(x=>x.rank)):null,rows};
  }
  data[name]=out;
 }
 if(Object.values(data.uniform.opportunity_tail).some(x=>x.macro_rank!==null&&x.macro_rank!==.5))throw Error("uniform exposure-adjusted rank must equal chance");
 return {tolerance:"1e-12 * max(1, abs(a), abs(b))",scope:"aggregated count and opportunity fraction ranks only, no rescore, fit, or change to any per-trial metric",models:data};
}
return {audit};
