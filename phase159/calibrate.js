/* Phase159 frozen readout comparison. Run with exact Phase158 NPZ and private packet.
 * No evaluation labels enter fit. Known-origin hurdle is diagnostic only. */
function run(F,B,check){
 const N=320,R=15,K=8,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((x,y)=>x+y,0),dot=(a,b)=>sum(a.map((x,i)=>x*b[i])),mean=a=>sum(a)/a.length,log=x=>Math.log(Math.max(1e-15,x)),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),sig=x=>1/(1+Math.exp(-x));
 check(B.length===10880,"packet size");
 let t=Array.from(B.slice(0,N)),idx=Array.from(B.slice(N,2*N)),valid=Array.from(B.slice(2*N,3*N)),Y=range(N).map(i=>Array.from(B.slice(3*N+i*R,3*N+(i+1)*R)));
 let line=range(N).map(i=>Array.from(B.slice(3*N+N*R+i*K,3*N+N*R+(i+1)*K),x=>-x/2)),fill=range(N).map(i=>Array.from(B.slice(3*N+N*R+N*K+i*K,3*N+N*R+N*K+(i+1)*K),x=>-x/2));
 let matrix=name=>{let a=F[name+".npy"];check(a.shape.join()==="320,8","probability shape");return range(N).map(i=>a.values.slice(i*K,(i+1)*K))};
 let elastic=matrix("elastic_frozen"),native=matrix("native_exp6_fit"),uniform=matrix("uniform"),E=elastic.map(p=>p.map(log));
 let I=range(N).filter(i=>valid[i]),J=range(R),D=I.filter(i=>[0,2,4,6].includes(t[i])),C=I.filter(i=>[1,5].includes(t[i])),H=I.filter(i=>[3,7].includes(t[i]));
 check(I.length===319&&sum(I.map(i=>Y[i].filter(r=>r!==t[i]).length))===689,"human counts");
 check(range(N).every(i=>F["idx.npy"].values[2*i]===t[i]+1&&F["idx.npy"].values[2*i+1]===idx[i]&&F["valid.npy"].values[i]===valid[i]),"exact index alignment");
 check([elastic,native,uniform].every(a=>a.every(p=>p.every(x=>x>0&&Number.isFinite(x))&&Math.abs(sum(p)-1)<1e-12)),"normalized base probabilities");
 function soft(s,omit=-1){let m=Math.max(...s.filter((_,i)=>i!==omit)),p=s.map((x,i)=>i===omit?0:Math.exp(x-m)),z=sum(p);return p.map(x=>x/z)}
 function read(s,b){let top=Math.max(...s),p=soft(s.map(x=>b[0]*x+(x===top?(b[2]||0):0)));return p.map(x=>x*(1-b[1])+b[1]/K)}
 function wrong(p,i){let a=p.map((x,k)=>k===t[i]?0:x),z=sum(a);check(z>0,"wrong mass");return a.map(x=>x/z)}
 function rank(p,i,r){let s=p[r],other=p.filter((_,k)=>k!==t[i]),less=other.filter(x=>x<s).length,tie=other.filter(x=>x===s).length;return (less+(tie-1)/2)/6}
 function top3(p,i,r){let s=p[r],o=p.filter((_,k)=>k!==t[i]),hi=o.filter(x=>x>s).length,tie=o.filter(x=>x===s).length;return clamp((3-hi)/tie,0,1)}
 function counts(ii,jj){return ii.map(i=>({i,c:range(K).map(k=>jj.filter(j=>Y[i][j]===k).length)}))}
 function fullLoss(p,c){return -dot(c,p.map(log))}
 function errLoss(p,i,c){return -sum(c.map((v,k)=>k===t[i]?0:v*log(p[k])))}
 // Deterministic bounded multistart Nelder-Mead, with a post-fit coordinate perturbation audit.
 function optimize(fn,bounds,starts){
  let evals=0,d=bounds.length,project=x=>x.map((v,j)=>clamp(v,...bounds[j])),point=x=>{x=project(x);evals++;return {x,v:fn(x)}};
  let all=[];
  for(let initial of starts){
   let a=[point(initial)];for(let j=0;j<d;j++){let x=initial.slice(),step=j===1&&bounds[j][1]===.99?.05:.4;x[j]=x[j]+step<=bounds[j][1]?x[j]+step:x[j]-step;a.push(point(x))}
   let iter=0;
   for(;iter<450;iter++){
    a.sort((u,v)=>u.v-v.v);let best=a[0],worst=a[d];
    if(Math.abs(worst.v-best.v)<1e-9&&Math.max(...a.map(u=>Math.max(...u.x.map((v,j)=>Math.abs(v-best.x[j])))))<1e-5)break;
    let m=range(d).map(j=>mean(a.slice(0,d).map(u=>u.x[j]))),r=point(m.map((v,j)=>2*v-worst.x[j]));
    if(r.v<a[0].v){let e=point(m.map((v,j)=>v+2*(r.x[j]-v)));a[d]=e.v<r.v?e:r}
    else if(r.v<a[d-1].v)a[d]=r;
    else {let target=r.v<worst.v?r:worst,c=point(m.map((v,j)=>(v+target.x[j])/2));if(c.v<target.v)a[d]=c;else a=a.map((u,j)=>j?point(u.x.map((v,k)=>(v+best.x[k])/2)):u)}
   }
   a.sort((u,v)=>u.v-v.v);all.push({...a[0],iter});
  }
  all.sort((a,b)=>a.v-b.v);let best=all[0];
  // Coordinate polish detects clipped-simplex boundary stalls.
  for(let step of [.1,.03,.01,.003,.001,.0003,.0001,.00003,.00001]){
   for(let iter=0;iter<80;iter++){let cand=[best];for(let j=0;j<d;j++)for(let sign of [-1,1]){let x=best.x.slice();x[j]+=sign*step;cand.push(point(x))}cand.sort((a,b)=>a.v-b.v);if(cand[0].v>=best.v-1e-10)break;best=cand[0]}
  }
  let delta=0;for(let j=0;j<d;j++)for(let sign of [-1,1]){let x=best.x.slice();x[j]+=sign*.00001;delta=Math.max(delta,best.v-point(x).v)}
  check(Number.isFinite(best.v),"nonfinite fit");return {x:best.x,objective:best.v,evals,starts:all,coordinate_improvement:delta};
 }
 const folds=[],names=["elastic_frozen","native_exp6_fit","uniform","elastic_temp","elastic_boost","line","fill","elastic_line","elastic_fill","elastic_line_before_cal","elastic_fill_before_cal","oracle_hurdle"];
 const select=names.filter(n=>!n.startsWith("oracle")&&!n.endsWith("before_cal"));
 let tables={DEV:{},CAL:{},HOLD:{}},records={DEV:[],CAL:[],HOLD:[]};
 for(let s of Object.keys(tables))for(let n of [...names,"selected_full","selected_wrong"])tables[s][n]=[];
 function fitRead(scores,data,boost=false){return optimize(b=>sum(data.map(({i,c})=>fullLoss(read(scores[i],b),c))),boost?[[0,32],[0,.99],[0,12]]:[[0,32],[0,.99]],boost?[[1,.05,1],[3,.1,0],[.5,.01,4]]:[[1,.05],[3,.1],[.25,.01]])}
 function fitCombo(G,data){let f=optimize(b=>sum(data.map(({i,c})=>errLoss(soft(E[i].map((x,k)=>b[0]*x+b[1]*G[i][k]),t[i]),i,c)))+.05*dot(b,b),[[0,32],[0,32]],[[1,.2],[.1,1],[2,0]]);return {f,scores:E.map((s,i)=>s.map((x,k)=>f.x[0]*x+f.x[1]*G[i][k]))}}
 function scoreRow(p,i,j){let r=Y[i][j],e=r!==t[i],q=e?wrong(p,i):null;return {i,j,t:t[i],r,p,loss:-log(p[r]),brier:(p[t[i]]-(e?0:1))**2,e,wrong:e?-log(q[r]):0,rank:e?rank(q,i,r):0,top:e?top3(q,i,r):0,q}}
 function summary(rows,matrices=true){
  let w=rows.filter(x=>x.e),targets=range(K).filter(k=>rows.some(x=>x.t===k)),per=targets.map(k=>{let r=rows.filter(x=>x.t===k),v=r.filter(x=>x.e);return {target:k,n:r.length,wrong:v.length,rank:v.length?mean(v.map(x=>x.rank)):null,wrong_nll:v.length?mean(v.map(x=>x.wrong)):null}});
  let O=range(K).map(()=>Array(K).fill(0)),P=range(K).map(()=>Array(K).fill(0));for(let x of w){O[x.t][x.r]++;for(let k=0;k<K;k++)P[x.t][k]+=x.q[k]}
  let tail=[];for(let k of targets){let actual=O[k],pred=P[k],n=sum(actual);if(!n)continue;let max=Math.max(...actual),rivals=range(K).filter(j=>j!==k&&actual[j]===max);
   let ranks=rivals.map(j=>{let p=pred[j],o=pred.filter((_,a)=>a!==k);return (o.filter(x=>x<p).length+(o.filter(x=>x===p).length-1)/2)/6});
   tail.push({target:k,actual_top:rivals,observed:max,predicted:rivals.map(j=>pred[j]),retrieval_rank:mean(ranks),row_mae:sum(actual.map((x,j)=>Math.abs(x-pred[j])))/n});
  }
  let ar=per.filter(x=>x.rank!==null).map(x=>x.rank);
  let ret={n:rows.length,errors:w.length,full_nll:mean(rows.map(x=>x.loss)),correct_brier:mean(rows.map(x=>x.brier)),correct_observed:1-w.length/rows.length,correct_predicted:mean(rows.map(x=>x.p[x.t])),wrong_nll:mean(w.map(x=>x.wrong)),rank:mean(w.map(x=>x.rank)),top3:mean(w.map(x=>x.top)),macro_rank:mean(ar),worst_rank:Math.min(...ar),tail_rank:mean(tail.map(x=>x.retrieval_rank)),row_balanced_pair_mae:mean(tail.map(x=>x.row_mae)),pair_count_mae:sum(O.map((a,k)=>sum(a.map((x,j)=>Math.abs(x-P[k][j])))))/(targets.length*7),per_target:per,tail};
  if(matrices){ret.observed=O;ret.predicted=P}return ret;
 }
 // Verify old frozen aggregate independently of any fit.
 let base={};for(let [n,p] of Object.entries({elastic_frozen:elastic,native_exp6_fit:native,uniform}))base[n]=summary(I.flatMap(i=>J.map(j=>scoreRow(p[i],i,j))));
 check(Math.abs(base.elastic_frozen.full_nll-.9191)<.00006&&Math.abs(base.elastic_frozen.wrong_nll-1.4186)<.00006&&Math.abs(base.elastic_frozen.rank-.7932)<.00006&&Math.abs(base.native_exp6_fit.wrong_nll-2.0035)<.00006,"Phase158 reproduction");
 for(let f=0;f<5;f++){
  let tr=counts(D,J.filter(j=>j%5!==f&&j%5!==(f+1)%5)),calJ=J.filter(j=>j%5===(f+1)%5),holdJ=J.filter(j=>j%5===f);
  let fits={},pred={elastic_frozen:elastic,native_exp6_fit:native,uniform};
  for(let [n,s,b] of [["elastic_temp",E,false],["elastic_boost",E,true],["line",line,false],["fill",fill,false]]){let fit=fitRead(s,tr,b);fits[n]=fit;pred[n]=s.map(x=>read(x,fit.x))}
  for(let [n,g] of [["elastic_line",line],["elastic_fill",fill]]){let {f:fit,scores}=fitCombo(g,tr);let cal=fitRead(scores,tr);fits[n]={conditional:fit,full:cal};pred[n+"_before_cal"]=scores.map(x=>soft(x));pred[n]=scores.map(x=>read(x,cal.x))}
  let odds=elastic.map((p,i)=>log(p[t[i]])-log(sum(p.filter((_,j)=>j!==t[i]))));
  let event=optimize(b=>sum(tr.map(({i,c})=>{let p=sig(b[0]+b[1]*odds[i]),n=sum(c);return -c[t[i]]*log(p)-(n-c[t[i]])*log(1-p)})),[[-12,12],[0,32]],[[1,1],[2,.5],[0,2]]);
  let wt=optimize(b=>sum(tr.map(({i,c})=>errLoss(soft(E[i].map(x=>x*b[0]),t[i]),i,c))),[[0,32]],[[1],[3],[.2]]);
  fits.oracle_hurdle={event,wrong:wt};pred.oracle_hurdle=elastic.map((p,i)=>{let pc=sig(event.x[0]+event.x[1]*odds[i]);return soft(E[i].map(x=>x*wt.x[0]),t[i]).map((x,k)=>k===t[i]?pc:x*(1-pc))});
  let cal={};for(let n of names)cal[n]=summary(C.flatMap(i=>calJ.map(j=>scoreRow(pred[n][i],i,j))),false);
  let bestFull=select.slice().sort((a,b)=>cal[a].full_nll-cal[b].full_nll)[0],bestWrong=select.slice().sort((a,b)=>cal[a].wrong_nll-cal[b].wrong_nll)[0];
  pred.selected_full=pred[bestFull];pred.selected_wrong=pred[bestWrong];
  for(let [s,ii,jj] of [["DEV",D,holdJ],["CAL",C,calJ],["HOLD",H,holdJ]])for(let n of [...names,"selected_full","selected_wrong"])tables[s][n].push(...ii.flatMap(i=>jj.map(j=>scoreRow(pred[n][i],i,j))));
  folds.push({fold:f,train_readers:J.filter(j=>j%5!==f&&j%5!==(f+1)%5),cal_readers:calJ,hold_readers:holdJ,fits,cal,selected_full:bestFull,selected_wrong:bestWrong});
 }
 let result={baseline:base,folds,strata:{},bootstrap:{}};
 let seed=15901;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
 let samples=range(2000).map(()=>range(R).map(()=>Math.floor(rnd()*R))),quant=a=>{a.sort((x,y)=>x-y);return [.025,.5,.975].map(p=>a[Math.floor((a.length-1)*p)])};
 for(let s of Object.keys(tables)){
  result.strata[s]={};result.bootstrap[s]={};let ref=tables[s].elastic_frozen;
  for(let [n,r] of Object.entries(tables[s])){
   result.strata[s][n]=summary(r);check(r.length===ref.length&&r.every((x,i)=>x.i===ref[i].i&&x.j===ref[i].j),"paired alignment");
   let reader=J.map(j=>{let ix=range(r.length).filter(i=>r[i].j===j);return [ix.length,sum(ix.map(i=>r[i].loss-ref[i].loss)),sum(ix.map(i=>Number(r[i].e))),sum(ix.map(i=>r[i].wrong-ref[i].wrong)),sum(ix.map(i=>r[i].rank-ref[i].rank))]});
   let boot=samples.map(a=>range(5).map(k=>sum(a.map(j=>reader[j][k])))).filter(a=>a[0]&&a[2]);
   result.bootstrap[s][n]={full_delta:quant(boot.map(a=>a[1]/a[0])),wrong_delta:quant(boot.map(a=>a[3]/a[2])),rank_delta:quant(boot.map(a=>a[4]/a[2]))};
  }
 }
 return result;
}
return {run};
