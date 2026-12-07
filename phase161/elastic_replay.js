// Connector-native numerical replay of the pinned Phase153 elastic/FastReader.
// Source formulas copied from phase153/code.tar.xz; no fitted parameter changes.
// Runtime parity established separately on deterministic raster fixtures.
const S=4,N=96,ORDER=3,SAMPLES=40,EPS=1e-15;
const sum=a=>a.reduce((s,x)=>s+x,0),range=n=>Array.from({length:n},(_,i)=>i);
function check(v,m){if(!v)throw Error(m)}
function gauss(a,n,sigma){
 const r=Math.floor(4*sigma+.5),k=range(2*r+1).map(i=>Math.exp(-.5*(i-r)**2/sigma**2)),z=sum(k);for(let i=0;i<k.length;i++)k[i]/=z;
 const b=new Float64Array(a.length),c=new Float64Array(a.length),reflect=i=>{while(i<0||i>=n)i=i<0?-i-1:2*n-i-1;return i};
 const ix=range(n).map(i=>range(2*r+1).map(j=>reflect(i+j-r)));
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){let v=0;for(let j=0;j<k.length;j++)v+=k[j]*a[ix[y][j]*n+x];b[y*n+x]=v}
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){let v=0;for(let j=0;j<k.length;j++)v+=k[j]*b[y*n+ix[x][j]];c[y*n+x]=v}
 return c;
}
const CASES=[[],[[0,3]],[[1,0]],[[1,3]],[[3,2]],[[0,2]],[[3,0],[1,2]],[[1,2]],[[2,1]],[[0,1],[2,3]],[[2,0]],[[2,3]],[[3,1]],[[0,1]],[[3,0]],[]];
function contours(a,n,t){
 const starts=new Map(),ends=new Map(),paths=new Map();let next=0;
 const key=p=>p[0]+","+p[1];
 function segment(p,q){
  let pk=key(p),qk=key(q);if(pk===qk)return;
  let tail=starts.get(qk),head=ends.get(pk);starts.delete(qk);ends.delete(pk);
  if(tail&&head){
   if(tail===head)head.points.push(q);
   else if(tail.id>head.id){head.points.push(...tail.points);paths.delete(tail.id);starts.set(key(head.points[0]),head);ends.set(key(head.points.at(-1)),head)}
   else {let first=key(head.points[0]);tail.points=head.points.concat(tail.points);starts.delete(first);paths.delete(head.id);starts.set(key(tail.points[0]),tail);ends.set(key(tail.points.at(-1)),tail)}
  }else if(!tail&&!head){let v={id:next++,points:[p,q]};paths.set(v.id,v);starts.set(pk,v);ends.set(qk,v)}
  else if(!head){tail.points.unshift(p);starts.set(pk,tail)}
  else {head.points.push(q);ends.set(qk,head)}
 }
 function frac(a,b){return a===b?0:(t-a)/(b-a)}
 for(let y=0;y<n-1;y++)for(let x=0;x<n-1;x++){
  let a0=a[y*n+x],b=a[y*n+x+1],c=a[(y+1)*n+x],d=a[(y+1)*n+x+1],k=(a0>t?1:0)+(b>t?2:0)+(c>t?4:0)+(d>t?8:0);if(!CASES[k].length)continue;
  let p=[[x+frac(a0,b),y],[x+1,y+frac(b,d)],[x+frac(c,d),y+1],[x,y+frac(a0,c)]];
  for(let [i,j] of CASES[k])segment(p[i],p[j]);
 }
 check(starts.size===0&&ends.size===0,"open contour");
 return Array.from(paths.values()).sort((a,b)=>a.id-b.id).map(x=>x.points);
}
function roundEven(x){let f=Math.floor(x),r=x-f;return r===.5?f+(f%2):Math.round(x)}
function mod(x,y){let z=x%y;return z<0?z+y:z}
function makeRings(a,n,t,s){
 let p=[];
 for(let q0 of contours(a,n,t)){
  check(q0[0][0]===q0.at(-1)[0]&&q0[0][1]===q0.at(-1)[1],"ring closure");
  const q=q0.map(v=>[(v[0]-(n-1)/2)/(s*20),(v[1]-(n-1)/2)/(s*20)]);
  let u=[0],area=0;for(let i=1;i<q.length;i++){let dx=q[i][0]-q[i-1][0],dy=q[i][1]-q[i-1][1];u.push(u.at(-1)+Math.sqrt(dx*dx+dy*dy));area+=q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1]}
  if(u.at(-1)>1e-12)p.push({q,u,L:u.at(-1),polarity:Math.sign(area)});
 }
 let total=sum(p.map(x=>x.L));return p.map(({q,u,L,polarity})=>{
  const m=Math.max(6,roundEven(SAMPLES*L/total)),v=range(m).map(i=>(i+.5)*L/m);
  function at(k){
   k=mod(k,L);let lo=0,hi=u.length-1;while(hi-lo>1){let a=(hi+lo)>>1;if(u[a]<=k)lo=a;else hi=a}
   let f=(k-u[lo])/(u[hi]-u[lo]);return [q[lo][0]+(q[hi][0]-q[lo][0])*f,q[lo][1]+(q[hi][1]-q[lo][1])*f];
  }
  let pos=v.map(at),oriented=[],intrinsic=[],root=Math.sqrt(21);
  for(let i=0;i<m;i++){
   let O=[],I=[];
   for(let r of [.06,.14,.28]){
    let d=range(7).map(j=>{let step=Math.max(-.49*L,Math.min(.49*L,-r+j*(2*r/6))),a=at(v[i]+step);return [(a[0]-pos[i][0])/r,(a[1]-pos[i][1])/r]});
    let cx=d[6][0]-d[0][0],cy=d[6][1]-d[0][1],c=Math.max(Math.sqrt(cx*cx+cy*cy),1e-9);cx/=c;cy/=c;
    for(let [x,y] of d){O.push(x/root,y/root);I.push((x*cx+y*cy)/root,(-x*cy+y*cx)/root)}
   }oriented.push(O);intrinsic.push(I);
  }
  return {mass:L/m,m,oriented,intrinsic,pos,polarity};
 });
}
function observe(a,s=S,n=N){
 let pad=Math.ceil(4*s)+2,k=n+2*pad,b=new Float64Array(k*k);
 for(let y=0;y<n;y++)b.set(a.slice(y*n,(y+1)*n),(y+pad)*k+pad);
 let u=gauss(b,k,.20*s),peak=0;for(let x of u)peak=Math.max(peak,x);
 const xs=[-Math.sqrt(.6),0,Math.sqrt(.6)],ws=[5/9,8/9,5/9];
 return xs.map((x,i)=>({w:ws[i]*peak/2,rings:makeRings(u,k,peak?(x+1)*peak/2:1,s)}));
}
function cyclic(v,n,m){
 let a=new Float64Array(m+1),b=new Float64Array(m+1),best=-1,offset=0;
 for(let k=0;k<m;k++){
  a.fill(0);
  for(let i=0;i<n;i++){
   b[0]=0;let ix=k;for(let j=0;j<m;j++){b[j+1]=Math.max(a[j+1],b[j],a[j]+v[i*m+ix]);if(++ix===m)ix=0}
   let swap=a;a=b;b=swap;
  }
  if(a[m]>best){best=a[m];offset=k}
 }
 let d=new Float64Array((n+1)*(m+1)),path=new Uint8Array(d.length),w=m+1;
 for(let i=0;i<n;i++)for(let j=0;j<m;j++){
  let at=(i+1)*w+j+1,x=d[i*w+j]+v[i*m+(offset+j)%m],y=d[i*w+j+1],z=d[(i+1)*w+j];
  if(x>=y&&x>=z){d[at]=x;path[at]=1}else if(y>=z){d[at]=y;path[at]=2}else{d[at]=z;path[at]=3}
 }
 let ii=[],jj=[],i=n,j=m;while(i&&j){let t=path[i*w+j];if(t===1){ii.push(i-1);jj.push((offset+j-1)%m);i--;j--}else if(t===2)i--;else j--}
 return {best,ii,jj};
}
// Rectangular max-weight linear assignment; zero-credit unmatched rings allowed.
function assign(a){
 let n=a.length,m=a[0].length;if(n>m)return assign(range(m).map(j=>range(n).map(i=>a[i][j]))).map(([i,j])=>[j,i]).sort((a,b)=>a[0]-b[0]);
 let u=new Float64Array(n+1),v=new Float64Array(m+1),p=new Int32Array(m+1),way=new Int32Array(m+1);
 for(let i=1;i<=n;i++){
  p[0]=i;let j0=0,minv=new Float64Array(m+1).fill(Infinity),used=new Uint8Array(m+1);
  do {used[j0]=1;let i0=p[j0],delta=Infinity,j1=0;for(let j=1;j<=m;j++)if(!used[j]){
   let cur=-a[i0-1][j-1]-u[i0]-v[j];if(cur<minv[j]){minv[j]=cur;way[j]=j0}if(minv[j]<delta){delta=minv[j];j1=j}
  }for(let j=0;j<=m;j++){if(used[j]){u[p[j]]+=delta;v[j]-=delta}else minv[j]-=delta}j0=j1;
  }while(p[j0]!==0);
  do{let j1=way[j0];p[j0]=p[j1];j0=j1}while(j0!==0);
 }
 let pairs=[];for(let j=1;j<=m;j++)if(p[j])pairs.push([p[j]-1,j-1]);return pairs.sort((a,b)=>a[0]-b[0]);
}
function mass(rings){let t=Math.max(sum(rings.map(r=>r.mass*r.m)),EPS);return rings.map(r=>r.mass/t)}
function sq(a,b){let d=0;for(let i=0;i<a.length;i++){let x=a[i]-b[i];d+=x*x}return d}
function compare(a,b,band,kind){
 let cov=b.map(r=>new Float64Array(r.m));if(!a.length||!b.length)return {val:[1,1],global:1,cov};
 let am=mass(a),bm=mass(b),matches=[],mat=[];
 for(let i=0;i<a.length;i++){
  let vals=[],row=[];
  for(let j=0;j<b.length;j++){
   let r=a[i],s=b[j],q=new Float64Array(r.m*s.m),m=Math.min(am[i],bm[j]);
   if(r.polarity===s.polarity)for(let x=0;x<r.m;x++)for(let y=0;y<s.m;y++){
    let e=sq(r.intrinsic[x],s.intrinsic[y]),f=kind===0?e/band[1]:(sq(r.oriented[x],s.oriented[y])/band[0]+e/band[1])*.5;
    q[x*s.m+y]=m*Math.exp(-.5*f);
   }
   let p=cyclic(q,r.m,s.m);row.push({...p,q});vals.push(p.best);
  }matches.push(row);mat.push(vals);
 }
 let credit=0,rel=0,all=[];
 for(let [i,j] of assign(mat)){
  let r=a[i],s=b[j],{ii,jj,q}=matches[i][j],c=ii.map((x,k)=>q[x*s.m+jj[k]]),z=sum(c);credit+=z;
  let delta=ii.map((x,k)=>[r.pos[x][0]-s.pos[jj[k]][0],r.pos[x][1]-s.pos[jj[k]][1]]);
  for(let k=0;k<c.length;k++){cov[j][jj[k]]=c[k]/bm[j];if(c[k]>0)all.push([c[k],...delta[k]])}
  if(ii.length>1&&z>1e-12){let mu=[sum(c.map((v,k)=>v*delta[k][0]))/z,sum(c.map((v,k)=>v*delta[k][1]))/z];for(let k=0;k<c.length;k++)rel+=c[k]*Math.min(1,sq(delta[k],mu)/.04)}
 }
 let global=0;if(credit>1e-12&&all.length>1){let x=sum(all.map(v=>v[0]*v[1]))/credit,y=sum(all.map(v=>v[0]*v[2]))/credit;for(let [c,dx,dy] of all)global+=c*Math.min(1,((dx-x)**2+(dy-y)**2)/.04)}
 return {val:[1-credit,rel],global,cov};
}
function reader(images,f,s=S,n=N){
 const sel=f.kinds.elastic_only;check(sel.join()==="0,9,10,11,12,13,14,15,16","selected features");
 const beta=f.best.elastic_only.beta.slice(0,-1).map((v,i)=>v/f.scale[sel[i]]);check(beta[4]===0&&beta[8]===0,"peak channels");
 const entries=images.map(a=>{let levels=observe(a,s,n);return {levels,native:gauss(a,n,.28*s),mass:levels.map(x=>mass(x.rings))}});
 const cache=new Map();
 function pair(i,j){
  let key=i*images.length+j;if(cache.has(key))return cache.get(key);let a=entries[i],b=entries[j],native=sq(a.native,b.native)/(24*s)**2;
  let p=[0,1].map(k=>a.levels.map((l,m)=>compare(l.rings,b.levels[m].rings,f.band,k)));
  let out={native,p};cache.set(key,out);return out;
 }
 function row(q,refs){
  check(refs.length>=2,"set size");let a=entries[q],sm=Math.max(sum(a.levels.map(l=>l.w)),EPS);
  return refs.map(t=>{
   let z=Array(9).fill(0),global=Array(9).fill(0),{native,p}=pair(q,t);z[0]=global[0]=native;
   for(let k=0;k<2;k++)for(let l=0;l<ORDER;l++){
    let w=a.levels[l].w,v=p[k][l],other=refs.filter(j=>j!==t).map(j=>pair(j,t).p[k][l].cov),bmass=entries[t].mass[l],spec=0;
    for(let i=0;i<v.cov.length;i++)for(let j=0;j<v.cov[i].length;j++){let max=0;for(let h of other)max=Math.max(max,h[i][j]);spec+=v.cov[i][j]*bmass[i]*(1-max)}
    let at=1+4*k;z[at]+=w*v.val[0];z[at+1]+=w*v.val[1];z[at+2]-=w*spec;global[at+1]+=w*v.global;
   }
   for(let k=1;k<9;k++)z[k]/=sm;for(let k=1;k<9;k++)global[k]=k===2||k===6?global[k]/sm:z[k];
   let cost=sum(z.map((v,i)=>v*beta[i])),gcost=sum(global.map((v,i)=>v*beta[i])),credit=z[0]*beta[0]+z[1]*beta[1]+z[5]*beta[5];return {cost,gcost,credit,z,global};
  });
 }
 return {entries,pair,row,beta,cache};
}
function fixtures(){
 let a=range(6).map(()=>new Float64Array(N*N)),rect=(i,x0,y0,x1,y1,v=1)=>{for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)a[i][y*N+x]=v};
 rect(0,20,18,25,74);rect(0,20,18,70,23); // open elbow
 rect(1,20,18,25,74);rect(1,20,69,70,74); // rotated elbow
 rect(2,20,18,25,74);rect(2,62,20,69,27); // disconnected
 rect(3,20,18,25,74);rect(3,62,65,69,72); // relocated component
 rect(4,25,25,70,70);rect(4,30,30,65,65,0); // ring with counter
 rect(5,42,17,48,79);rect(5,17,42,79,48);rect(5,68,17,72,21,.5); // junction and faint mark
 return a;
}
function fixtureResult(f){
 let rd=reader(fixtures(),f),refs=[0,1,2,3,4,5];return {beta:rd.beta,levels:rd.entries.map(a=>a.levels.map(l=>({w:l.w,rings:l.rings.map(r=>({m:r.m,mass:r.mass,polarity:r.polarity,first:r.pos[0]}))}))),features:refs.map(i=>rd.row(i,refs).map(x=>({z:x.z,cost:x.cost,global:x.global,gcost:x.gcost})))};
}
return {check,gauss,contours,observe,cyclic,assign,compare,reader,fixtures,fixtureResult};
