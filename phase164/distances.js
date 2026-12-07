// Pair-distance extraction for Phase164. Same frozen objective, no unnecessary
// coverage traceback, rarity, or unused context channels. Both directions audited.
const N=68,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((z,x)=>z+x,0),check=(x,m)=>{if(!x)throw Error(m)};
function prepare(E,images,f,s=4,n=96){
 const e=Function(E)(),sel=f.kinds.elastic_only,beta=f.best.elastic_only.beta.slice(0,-1).map((v,i)=>v/f.scale[sel[i]]);
 const entries=images.map(a=>{
  let mass=0,cx=0,cy=0;for(let k=0;k<a.length;k++){let v=a[k];mass+=v;cx+=v*(k%n-(n-1)/2);cy+=v*(Math.floor(k/n)-(n-1)/2)}
  check(mass>0,"image mass");let center=[cx/mass/(s*20),cy/mass/(s*20)],levels=e.observe(a,s,n);
  return {native:e.gauss(a,n,.28*s),levels:levels.map(l=>{let z=sum(l.rings.map(r=>r.mass*r.m));check(z>0,"empty level");return {w:l.w,rings:l.rings.map(r=>({...r,normMass:r.mass/z,centered:r.pos.map(p=>[p[0]-center[0],p[1]-center[1]])}))}})};
 });
 function dp(v,n,m,transpose){
  let a=new Float64Array(m+1),b=new Float64Array(m+1),best=0;
  for(let k=0;k<m;k++){
   a.fill(0);
   for(let i=0;i<n;i++){
    b[0]=0;let ix=k;
    if(transpose){for(let j=0;j<m;j++){let z=a[j]+v[ix*n+i];b[j+1]=Math.max(a[j+1],b[j],z);if(++ix===m)ix=0}}
    else {let off=i*m;for(let j=0;j<m;j++){let z=a[j]+v[off+ix];b[j+1]=Math.max(a[j+1],b[j],z);if(++ix===m)ix=0}}
    let tmp=a;a=b;b=tmp;
   }
   if(a[m]>best)best=a[m];
  }
  return best;
 }
 function sq(a,b){let v=0;for(let i=0;i<a.length;i++){let d=a[i]-b[i];v+=d*d}return v}
 function compare(a,b,k){
  let aa=a.rings,bb=b.rings,mat=[0,1].map(()=>aa.map(()=>Array(bb.length).fill(0))),rev=[0,1].map(()=>bb.map(()=>Array(aa.length).fill(0)));
  for(let i=0;i<aa.length;i++)for(let j=0;j<bb.length;j++){
   let r=aa[i],t=bb[j];if(r.polarity!==t.polarity)continue;
   let m=Math.min(r.normMass,t.normMass),q=new Float64Array(r.m*t.m),g=new Float64Array(q.length);
   for(let x=0;x<r.m;x++)for(let y=0;y<t.m;y++){
    let d=sq(r.intrinsic[x],t.intrinsic[y]),v=k===0?d/f.band[1]:(sq(r.oriented[x],t.oriented[y])/f.band[0]+d/f.band[1])*.5;
    let c=m*Math.exp(-.5*v);q[x*t.m+y]=c;g[x*t.m+y]=c*Math.exp(-.5*sq(r.centered[x],t.centered[y])/.04);
   }
   mat[0][i][j]=dp(q,r.m,t.m,false);mat[1][i][j]=dp(g,r.m,t.m,false);
   rev[0][j][i]=dp(q,t.m,r.m,true);rev[1][j][i]=dp(g,t.m,r.m,true);
  }
  function cost(M){let c=sum(e.assign(M).map(([i,j])=>M[i][j]));check(c>=-1e-12&&c<=1+1e-12,"assignment credit");return 1-c}
  return [mat.map(cost),rev.map(cost)];
 }
 function pair(i,j){
  let a=entries[i],b=entries[j],native=sq(a.native,b.native)/(24*s)**2*beta[0],wa=sum(a.levels.map(l=>l.w)),wb=sum(b.levels.map(l=>l.w)),x=[native,native],y=[native,native];
  for(let k=0;k<2;k++)for(let l=0;l<a.levels.length;l++){let [p,q]=compare(a.levels[l],b.levels[l],k);for(let v=0;v<2;v++){x[v]+=p[v]*a.levels[l].w/wa*beta[1+4*k];y[v]+=q[v]*b.levels[l].w/wb*beta[1+4*k]}}
  check([...x,...y].every(v=>Number.isFinite(v)&&v>=-1e-10),"distance finite");return [x,y];
 }
 return {pair,entries};
}
function verify(E,S,images,f,tests){
 let e=Function(E)(),s=Function(S)(),rd=s.makeReader(E,images,f),r=prepare(E,images,f),max=[0,0],samples=[];
 for(let [i,j] of tests){
  let [a,b]=r.pair(i,j),rr=rd.row(i,[i,j]),ss=rd.row(j,[i,j]),p=[rr[1].credit,rr[1].spatial_credit],q=[ss[0].credit,ss[0].spatial_credit];
  for(let k=0;k<2;k++)max[k]=Math.max(max[k],Math.abs(a[k]-p[k]),Math.abs(b[k]-q[k]));samples.push({i,j,extracted:[a,b],original:[p,q]})
 }
 check(max.every(v=>v<1e-10),"frozen distance parity "+max.join());return {max,samples};
}
function shard(E,images,f,start,stop){
 let r=prepare(E,images,f),pairs=[];
 for(let i=start;i<stop;i++)for(let j=i;j<images.length;j++){let [a,b]=r.pair(i,j);pairs.push([i,j,a[0],b[0],a[1],b[1]])}
 return {start,stop,pairs};
}
function combine(F,rawDino,pixel,shards){
 let matrix=()=>range(N).map(()=>Array(N).fill(0)),M={pixel64:pixel.map(x=>x.map(v=>v*v)),dinov3:rawDino.map(x=>x.map(v=>v*v)),credit:matrix(),spatial:matrix()},asym={credit:0,spatial:0},diag={credit:0,spatial:0},seen=new Set();
 for(let sh of shards)for(let [i,j,a,b,c,d] of sh.pairs){
  check(i>=0&&j>=i&&j<N&&!seen.has(i*N+j),"pair inventory");seen.add(i*N+j);
  asym.credit=Math.max(asym.credit,Math.abs(a-b));asym.spatial=Math.max(asym.spatial,Math.abs(c-d));
  if(i===j){diag.credit=Math.max(diag.credit,Math.abs(a),Math.abs(b));diag.spatial=Math.max(diag.spatial,Math.abs(c),Math.abs(d));continue}
  M.credit[i][j]=M.credit[j][i]=Math.max(0,(a+b)/2);M.spatial[i][j]=M.spatial[j][i]=Math.max(0,(c+d)/2);
 }
 check(seen.size===N*(N+1)/2,"complete unordered pair inventory");
 let scale={};for(let [n,a] of Object.entries(M)){let v=[];for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){check(Number.isFinite(a[i][j])&&a[i][j]>=0&&Math.abs(a[i][j]-a[j][i])<1e-8*Math.max(1,a[i][j]),"distance matrix");if(a[i][j]>0)v.push(a[i][j])}v.sort((a,b)=>a-b);let m=v.length>>1,med=v.length%2?v[m]:(v[m-1]+v[m])/2;check(med>0,"scale");scale[n]=med;M[n]=a.map(r=>r.map(x=>x/med));for(let i=0;i<N;i++)M[n][i][i]=0}
 return {M,scale,asym,diag,labels:F.labels,paths:F.paths,pairs:seen.size};
}
return {prepare,verify,shard,combine};
