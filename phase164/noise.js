// Phase164 full-choice Gaussian noisy-template model, no new deps.
const N=68,K=6,SIG=[0,.04,.06,.085,.12,.17,.24,.34,.48,.68,.96],TEMP=[0,.005,.01,.02,.04,.08,.16,.32,.64,1.28],LAPSE=[0,.001,.003,.01,.02,.04,.08],MODELS=["pixel64","dinov3","credit","spatial"],range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
const check=(x,m)=>{if(!x)throw Error(m)},log=x=>Math.log(Math.max(1e-15,x));
function prepareDistances(B,D,E,S,renderSource,zip,I,F,dinoCsv){
 let b=Function(B)(),d=Function(D)(),r=Function(renderSource)(),s=Function(S)();
 check(b.blob(zip)===I.zip_blob,"zip hash");let tree=new Map(Object.entries(I.image_blobs)),g=r.render96(B,zip,tree,d);check(g.paths.join()===F.paths.join(),"image order");
 let p=b.geom(zip,tree,d);check(p.paths.join()===F.paths.join(),"geometry order");
 const rawDino=b.rdm(dinoCsv,F.labels),rd=s.makeReader(E,g.images,I.fit);
 const matrix=()=>range(N).map(()=>Array(N).fill(0));
 let M={pixel64:p.matrices.pixel64.map(x=>x.map(v=>v*v)),dinov3:rawDino.map(x=>x.map(v=>v*v)),credit:matrix(),spatial:matrix()};
 let asym={credit:0,spatial:0},diag={credit:0,spatial:0};
 function credit(i,j){
  let v=rd.base.pair(i,j),a=rd.base.entries[i],sm=sum(a.levels.map(l=>l.w)),c=v.native*rd.beta[0];
  for(let k=0;k<2;k++)for(let l=0;l<a.levels.length;l++)c+=a.levels[l].w/sm*v.p[k][l].val[0]*rd.beta[1+4*k];
  return c;
 }
 for(let i=0;i<N;i++)for(let j=i;j<N;j++){
  let x=credit(i,j),y=credit(j,i),u=rd.gated(i,j).cost[0],v=rd.gated(j,i).cost[0];asym.credit=Math.max(asym.credit,Math.abs(x-y));asym.spatial=Math.max(asym.spatial,Math.abs(u-v));
  if(i===j){diag.credit=Math.max(diag.credit,Math.abs(x));diag.spatial=Math.max(diag.spatial,Math.abs(u));continue}
  check(Math.min(x,y,u,v)>=-1e-10,"negative pair cost");M.credit[i][j]=M.credit[j][i]=Math.max(0,(x+y)/2);M.spatial[i][j]=M.spatial[j][i]=Math.max(0,(u+v)/2);
 }
 let scale={};
 for(let n of MODELS){
  let a=M[n],v=[];for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){check(Number.isFinite(a[i][j])&&a[i][j]>=0&&Math.abs(a[i][j]-a[j][i])<1e-8*Math.max(1,a[i][j]),"distance");if(a[i][j]>0)v.push(a[i][j])}
  v.sort((a,b)=>a-b);let m=v.length>>1,median=v.length%2?v[m]:(v[m-1]+v[m])/2;check(median>0,"scale");scale[n]=median;M[n]=a.map(r=>r.map(x=>x/median));for(let i=0;i<N;i++)M[n][i][i]=0;
 }
 return {M,scale,asym,diag,labels:F.labels,paths:F.paths};
}
function eig(A){
 const n=A.length,a=A.map(r=>r.slice()),v=range(n).map(i=>range(n).map(j=>+(i===j)));
 let norm=Math.max(1,...a.flat().map(Math.abs)),iters=0;
 for(;iters<300;iters++){
  let p=0,q=1,best=0;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){let x=Math.abs(a[i][j]);if(x>best){best=x;p=i;q=j}}
  if(best<1e-13*norm)break;
  let t=.5*Math.atan2(2*a[p][q],a[q][q]-a[p][p]),c=Math.cos(t),s=Math.sin(t),app=a[p][p],aqq=a[q][q],apq=a[p][q];
  for(let k=0;k<n;k++)if(k!==p&&k!==q){let x=a[k][p],y=a[k][q];a[k][p]=a[p][k]=c*x-s*y;a[k][q]=a[q][k]=s*x+c*y}
  a[p][p]=c*c*app-2*s*c*apq+s*s*aqq;a[q][q]=s*s*app+2*s*c*apq+c*c*aqq;a[p][q]=a[q][p]=0;
  for(let k=0;k<n;k++){let x=v[k][p],y=v[k][q];v[k][p]=c*x-s*y;v[k][q]=s*x+c*y}
 }
 check(iters<300,"eigensolver convergence");
 let values=a.map((r,i)=>r[i]),res=0,den=0;
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){let z=0;for(let k=0;k<n;k++)z+=v[i][k]*values[k]*v[j][k];res+=(z-A[i][j])**2;den+=A[i][j]**2}
 check(Math.sqrt(res/Math.max(den,1e-30))<1e-10,"eigensolver residual");
 return {values,v,iters};
}
function embedding(D,q,opts){
 let n=opts.length,G=opts.map(i=>opts.map(j=>(D[q][i]+D[q][j]-D[i][j])/2)),{values,v}=eig(G),neg=-sum(values.filter(x=>x<0)),abs=sum(values.map(Math.abs)),B=v.map(r=>r.map((x,k)=>x*Math.sqrt(Math.max(0,values[k]))));
 // Identical Gram rows represent exactly identical points; avoid eigen-roundoff artificial duplicate discrimination.
 for(let i=0;i<n;i++)for(let j=0;j<i;j++)if(G[i].every((x,k)=>Math.abs(x-G[j][k])<=1e-12*Math.max(1,Math.abs(x),Math.abs(G[j][k])))){B[i]=B[j].slice();break}
 let norm=B.map(r=>sum(r.map(x=>x*x))),res=0,den=0;
 for(let i=0;i<n;i++){res+=(norm[i]-D[q][opts[i]])**2;den+=D[q][opts[i]]**2;for(let j=i+1;j<n;j++){let d=sum(B[i].map((x,k)=>(x-B[j][k])**2)),original=D[opts[i]][opts[j]];res+=(d-original)**2;den+=original**2}}
 return {B,norm,negative:neg/Math.max(abs,1e-30),distortion:Math.sqrt(res/Math.max(den,1e-30))};
}
// Acklam rational approximation; tested symmetry and empirical QMC moments.
function invnorm(p){
 let a=[-39.69683028665376,220.9460984245205,-275.9285104469687,138.357751867269,-30.66479806614716,2.506628277459239],b=[-54.47609879822406,161.5858368580409,-155.6989798598866,66.80131188771972,-13.28068155288572],c=[-.007784894002430293,-.3223964580411365,-2.400758277161838,-2.549732539343734,4.374664141464968,2.938163982698783],d=[.007784695709041462,.3224671290700398,2.445134137142996,3.754408661907416];
 const poly=(a,x)=>a.reduce((z,v)=>z*x+v,0);
 if(p<.02425){let q=Math.sqrt(-2*Math.log(p));return poly(c,q)/poly([...d,1],q)}
 if(p>1-.02425)return -invnorm(1-p);
 let q=p-.5,r=q*q;return q*poly(a,r)/poly([...b,1],r);
}
function draws(n){
 check(n%2===0,"antithetic count");let primes=[2,3,5,7,11,13],a=new Float64Array(n*K);
 function rad(i,b){let x=0,f=1/b;while(i){x+=f*(i%b);i=Math.floor(i/b);f/=b}return x}
 for(let i=0;i<n/2;i++)for(let k=0;k<K;k++){let z=invnorm(rad(i+1,primes[k]));a[2*i*K+k]=z;a[(2*i+1)*K+k]=-z}return a;
}
const MAIN=draws(2048);
function nearest(d){
 let min=Math.min(...d),ties=d.map(x=>Math.abs(x-min)<=1e-12*Math.max(1,Math.abs(x),Math.abs(min))),z=sum(ties.map(Number));return ties.map(x=>x?1/z:0)
}
function gaussian(D,q,opts,sigma=SIG,random=MAIN){
 const e=embedding(D,q,opts),n=opts.length,m=random.length/K,counts=sigma.map(()=>new Float64Array(n)),z=new Float64Array(n),vals=new Float64Array(n);
 for(let p=0;p<random.length;p+=K){
  for(let j=0;j<n;j++){let v=0;for(let k=0;k<n;k++)v+=e.B[j][k]*random[p+k];z[j]=2*v}
  for(let l=0;l<sigma.length;l++){
   let t=sigma[l],best=Infinity,idx=0;
   for(let j=0;j<n;j++){let v=e.norm[j]-t*z[j];vals[j]=v;if(v<best){best=v;idx=j}}
   let ties=0;for(let j=0;j<n;j++)if(Math.abs(vals[j]-best)<=1e-12*Math.max(1,Math.abs(best),Math.abs(vals[j])))ties++;
   if(ties===1)counts[l][idx]++;else for(let j=0;j<n;j++)if(Math.abs(vals[j]-best)<=1e-12*Math.max(1,Math.abs(best),Math.abs(vals[j])))counts[l][j]+=1/ties;
  }
 }
 let probs=counts.map(c=>Array.from(c,x=>x/m));check(probs.every(p=>Math.abs(sum(p)-1)<1e-10),"Gaussian mass");return {probs,negative:e.negative,distortion:e.distortion};
}
function soft(D,q,opts,temps=TEMP){let d=opts.map(j=>D[q][j]),min=Math.min(...d);return temps.map(t=>{if(t===0)return nearest(d);let p=d.map(x=>Math.exp(-(x-min)/t)),z=sum(p);return p.map(x=>x/z)})}
function mixture(p,l){return p.map(x=>(1-l)*x+l/p.length)}
function schema(B){const from='need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length)',to='need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length||(x.length>h.indexOf("trial_type")&&x[h.indexOf("trial_type")]==="survey-text"))';check(B.split(from).length===2,"schema");return Function(B.replace(from,to))().schema}
function trialRows(f,B,inputs,start){
 check(start%10===0&&start>=0&&start+inputs.length<=50&&inputs.length===10,"DEV batch");
 let read=schema(B),rows=[];
 for(let i=0;i<inputs.length;i++){let r=read(inputs[i],f);check(!r.empty&&!r.illegal&&r.trials.length===68&&r.targets===68,"DEV shape trial coverage");for(let x of r.trials){check(x.rot.every(v=>v===0)&&x.j>=0,"trial");let opts=x.opts.slice().sort((a,b)=>a-b),y=opts.indexOf(x.j),t=opts.indexOf(x.t);check(y>=0&&t>=0,"choice");rows.push({q:x.t,opts,y,t,reader:start+i,block:(start+i)%5*5+x.t%5})}}
 return rows;
}
function grid(){return Object.fromEntries(["gaussian","softmax","nearest"].map(n=>[n,(n==="gaussian"?SIG:n==="softmax"?TEMP:[0]).flatMap((v,i)=>LAPSE.map((l,j)=>({scale:v,lapse:l,i,j})))]))}
const GRID=grid();
function trainShard(f,B,dist,inputs,start){
 const rows=trialRows(f,B,inputs,start),names=MODELS.flatMap(n=>["gaussian","softmax","nearest"].map(k=>n+"_"+k)),loss=Object.fromEntries(names.map(n=>[n,range(25).map(()=>Array(GRID[n.split("_")[1]].length).fill(0))])),n=Array(25).fill(0),wrong=Array(25).fill(0),audit=Object.fromEntries(MODELS.map(n=>[n,{negative_sum:0,negative_max:0,negative_count:0,distortion_sum:0,distortion_max:0}]));
 for(let x of rows){
  n[x.block]++;wrong[x.block]+=+(x.y!==x.t);
  for(let name of MODELS){
   let D=dist.M[name],g=gaussian(D,x.q,x.opts),s=soft(D,x.q,x.opts),near=[nearest(x.opts.map(j=>D[x.q][j]))],a=audit[name];
   a.negative_sum+=g.negative;a.negative_max=Math.max(a.negative_max,g.negative);a.negative_count+=+(g.negative>1e-10);a.distortion_sum+=g.distortion;a.distortion_max=Math.max(a.distortion_max,g.distortion);
   for(let [kind,p] of [["gaussian",g.probs],["softmax",s],["nearest",near]])for(let z=0;z<GRID[kind].length;z++){let v=GRID[kind][z],py=(1-v.lapse)*p[v.i][x.y]+v.lapse/K;loss[name+"_"+kind][x.block][z]-=log(py)}
  }
 }
 return {start,stop:start+inputs.length,n,wrong,loss,audit};
}
function select(shards){
 check(shards.length===5&&shards.every((s,i)=>s.start===10*i&&s.stop===10*i+10),"complete DEV train shards");
 let n=range(25).map(b=>sum(shards.map(s=>s.n[b]))),wrong=range(25).map(b=>sum(shards.map(s=>s.wrong[b]))),names=Object.keys(shards[0].loss),fits={};
 check(sum(n)===3400&&sum(wrong)===65,"DEV totals");
 for(let name of names){let kind=name.split("_")[1],G=GRID[kind];fits[name]=range(25).map(b=>{
  let row=Math.floor(b/5),col=b%5,train=range(25).filter(k=>Math.floor(k/5)!==row&&k%5!==col),count=sum(train.map(k=>n[k])),err=sum(train.map(k=>wrong[k]));
  let v=G.map((_,i)=>sum(shards.map(s=>sum(train.map(k=>s.loss[name][k][i]))))),ix=v.indexOf(Math.min(...v));return {...G[ix],grid_index:ix,train_n:count,train_wrong:err,train_nll:v[ix]/count,test_n:n[b],test_wrong:wrong[b]};
 })}
 return {n,wrong,grid:GRID,fits,source:"reader and target mod5 crossed folds, 16 training blocks, no test response used for selection"};
}
function numericalAudit(f,B,dist,raw){
 let rows=schema(B)(raw,f).trials.slice().sort((a,b)=>a.t-b.t).slice(0,16),large=draws(8192),out={};
 for(let name of MODELS){
  let m={tv:[],correct_delta:[]};
  for(let x of rows){let opts=x.opts.slice().sort((a,b)=>a-b),t=opts.indexOf(x.t),a=gaussian(dist.M[name],x.t,opts,SIG,MAIN),b=gaussian(dist.M[name],x.t,opts,SIG,large);for(let k=1;k<SIG.length;k++){m.tv.push(sum(a.probs[k].map((v,j)=>Math.abs(v-b.probs[k][j])))/2);m.correct_delta.push(Math.abs(a.probs[k][t]-b.probs[k][t]))}}
  out[name]={n:m.tv.length,mean_tv:mean(m.tv),max_tv:Math.max(...m.tv),mean_correct_delta:mean(m.correct_delta),max_correct_delta:Math.max(...m.correct_delta)};
 }
 return out;
}
function tests(){
 let xy=[[0,0],[1,0],[0,2],[1,1],[1,0],[3,3],[.4,.2]],D=xy.map(a=>xy.map(b=>(a[0]-b[0])**2+(a[1]-b[1])**2)),opts=[0,1,2,3,4,5],a=gaussian(D,6,opts,[0,.2,.5]),z=gaussian(D,0,opts,[0,.2,.5]);
 check(a.negative<1e-10&&a.distortion<1e-10&&z.negative<1e-10&&z.distortion<1e-10,"Euclidean reconstruction");check(z.probs[0][0]===1&&a.probs[0][0]===1,"zero noise");
 check(a.probs.every(p=>p[1]===p[4]),"duplicate tie");
 let r=opts.slice().reverse().sort((a,b)=>a-b);check(JSON.stringify(gaussian(D,6,r,[0,.2,.5]).probs)===JSON.stringify(a.probs),"canonical order");
 let B=[[0,1,1],[1,0,9],[1,9,0]],p=embedding(B,0,[0,1,2]);check(p.negative>0&&p.distortion>0,"non Euclidean witness");
 let moments=range(K).map(k=>{let x=range(MAIN.length/K).map(i=>MAIN[i*K+k]);return [mean(x),mean(x.map(v=>v*v))]});check(moments.every(x=>Math.abs(x[0])<1e-15&&Math.abs(x[1]-1)<.035),"normal moments");
 return {euclidean:a,exact_match:z,non_euclidean:{negative:p.negative,distortion:p.distortion},qmc_moments:moments};
}
return {prepareDistances,eig,embedding,gaussian,soft,mixture,trialRows,trainShard,select,numericalAudit,tests,GRID,MODELS};
