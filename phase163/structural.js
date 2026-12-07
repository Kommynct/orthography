// Phase163 structural context gates; imports the pinned Phase161 implementation verbatim.
// No fitting or new packages. New credit variants preserve the original exclusive DP.
const N=68,range=n=>Array.from({length:n},(_,i)=>i),sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
const newNames=["no_rarity","no_relative","spatial_credit","context_credit","joint_credit"];
function check(x,m){if(!x)throw Error(m)}
function patch(s,a,b){check(s.split(a).length===2,"unexpected pinned source "+a);return s.replace(a,b)}
function makeReader(ES,images,f,s=4,n=96){
 const E=Function(ES)(),base=E.reader(images,f,s,n),beta=base.beta;
 const rad=[0,.06,.14,.28,.56,1.12],angles=8,dim=rad.length*angles*2;
 const prepared=base.entries.map((e,i)=>{
  let a=images[i],mass=0,cx=0,cy=0;for(let k=0;k<a.length;k++){let v=a[k];mass+=v;cx+=v*(k%n-(n-1)/2);cy+=v*(Math.floor(k/n)-(n-1)/2)}
  check(mass>0,"empty image");let center=[cx/mass/(s*20),cy/mass/(s*20)],sw=sum(e.levels.map(l=>l.w)),pool=[];
  for(let l of e.levels){
   let z=sum(l.rings.map(r=>r.mass*r.m));check(z>0&&sw>0,"empty level");
   for(let r of l.rings)for(let p of r.pos)pool.push({x:p[0],y:p[1],w:l.w/sw*r.mass/z,sign:r.polarity<0?1:0});
  }
  check(Math.abs(sum(pool.map(x=>x.w))-1)<1e-12,"context pool mass");
  let levels=e.levels.map(l=>({w:l.w,rings:l.rings.map(r=>{
   let contexts=r.pos.map(p=>{
    let h=new Float64Array(dim);
    for(let o of pool){
     let x=o.x-p[0],y=o.y-p[1],d=Math.hypot(x,y),ri=0;while(ri+1<rad.length&&d>rad[ri+1])ri++;
     let rj=Math.min(ri+1,rad.length-1),u=rj===ri?0:(d-rad[ri])/(rad[rj]-rad[ri]),offset=o.sign*rad.length*angles;
     if(d<1e-15){for(let a=0;a<angles;a++)h[offset+a]+=o.w/angles;continue}
     let theta=Math.atan2(y,x)*angles/(2*Math.PI);if(theta<0)theta+=angles;let ai=Math.floor(theta)%angles,aj=(ai+1)%angles,v=theta-Math.floor(theta);
     h[offset+ri*angles+ai]+=o.w*(1-u)*(1-v);h[offset+ri*angles+aj]+=o.w*(1-u)*v;
     h[offset+rj*angles+ai]+=o.w*u*(1-v);h[offset+rj*angles+aj]+=o.w*u*v;
    }
    let z=sum(h);check(Math.abs(z-1)<1e-11&&h.every(v=>v>=0),"context mass");return Float64Array.from(h,v=>Math.sqrt(v/z));
   });
   return {...r,centered:r.pos.map(p=>[p[0]-center[0],p[1]-center[1]]),contexts};
  })}));
  return {levels,center};
 });
 const sq=(a,b)=>{let v=0;for(let i=0;i<a.length;i++){let x=a[i]-b[i];v+=x*x}return v};
 const cache=new Map();
 function compareMany(a,b,band,kind){
  let ta=sum(a.map(r=>r.mass*r.m)),tb=sum(b.map(r=>r.mass*r.m));check(ta>0&&tb>0,"arc mass");
  let matrices=[0,1,2].map(()=>a.map(()=>Array(b.length).fill(0)));
  for(let i=0;i<a.length;i++)for(let j=0;j<b.length;j++){
   let r=a[i],t=b[j];if(r.polarity!==t.polarity)continue;
   let m=Math.min(r.mass/ta,t.mass/tb),q=[0,1,2].map(()=>new Float64Array(r.m*t.m));
   for(let x=0;x<r.m;x++)for(let y=0;y<t.m;y++){
    let d=sq(r.intrinsic[x],t.intrinsic[y]),v=kind===0?d/band[1]:(sq(r.oriented[x],t.oriented[y])/band[0]+d/band[1])*.5;
    let local=m*Math.exp(-.5*v),sp=Math.exp(-.5*sq(r.centered[x],t.centered[y])/.04),bc=0;
    for(let k=0;k<dim;k++)bc+=r.contexts[x][k]*t.contexts[y][k];
    check(bc>=-1e-14&&bc<=1+1e-12,"context affinity");bc=Math.min(1,Math.max(0,bc));
    q[0][x*t.m+y]=local*sp;q[1][x*t.m+y]=local*bc;q[2][x*t.m+y]=local*sp*bc;
   }
   for(let v=0;v<3;v++)matrices[v][i][j]=E.cyclic(q[v],r.m,t.m).best;
  }
  return matrices.map(M=>{let pairs=E.assign(M),credit=sum(pairs.map(([i,j])=>M[i][j]));check(credit>=-1e-12&&credit<=1+1e-12&&new Set(pairs.map(x=>x[0])).size===pairs.length&&new Set(pairs.map(x=>x[1])).size===pairs.length,"exclusive bounded credit");return Math.max(0,1-credit)});
 }
 function gated(i,j){
  // Each level's normalized mass and correspondence credit are symmetric;
  // quadrature uses normalized query level weights, constant across shapes.
  let key=i*images.length+j;if(cache.has(key))return cache.get(key);let a=prepared[i],b=prepared[j],raw=[0,0,0],sw=sum(a.levels.map(l=>l.w));
  for(let k=0;k<2;k++)for(let l=0;l<a.levels.length;l++){
   let c=compareMany(a.levels[l].rings,b.levels[l].rings,f.band,k);
   for(let v=0;v<3;v++)raw[v]+=a.levels[l].w/sw*c[v]*beta[1+4*k];
  }
  let native=base.pair(i,j).native*beta[0],out={raw,cost:raw.map(x=>native+x)};cache.set(key,out);return out;
 }
 function row(i,refs){let a=base.row(i,refs);return a.map((v,k)=>{
  let rel=v.z[2]*beta[2]+v.z[6]*beta[6],rar=v.z[3]*beta[3]+v.z[7]*beta[7],g=gated(i,refs[k]);
  check(Math.abs(v.cost-v.credit-rel-rar)<1e-9,"ablation decomposition");
  return {...v,no_rarity:v.credit+rel,no_relative:v.credit+rar,spatial_credit:g.cost[0],context_credit:g.cost[1],joint_credit:g.cost[2],structural:g.raw};
 })}
 return {base,prepared,row,gated,cache,beta};
}
function fixtures(ES,f){
 const E=Function(ES)(),a=E.fixtures(),n=96,empty=()=>new Float64Array(n*n);
 let shifted=empty();for(let y=0;y<n;y++)for(let x=0;x<n;x++){if(y>=5&&x>=4)shifted[y*n+x]=a[2][(y-5)*n+x-4]}a.push(shifted);
 const rect=(a,x0,y0,x1,y1,v=1)=>{for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)a[y*n+x]=v};
 let off=empty();rect(off,25,25,70,70);rect(off,32,30,67,65,0);a.push(off);
 let faint=Float64Array.from(a[2]);rect(faint,62,20,69,27,.35);a.push(faint);
 let exchanged=empty();rect(exchanged,62,18,67,74);rect(exchanged,20,20,27,27);a.push(exchanged);
 let rd=makeReader(ES,a,f),refs=range(a.length),rows=refs.map(i=>rd.row(i,refs));
 let mat={};for(let k of ["cost","credit",...newNames])mat[k]=rows.map(r=>r.map(x=>x[k]));
 let structural=rows.map(r=>r.map(x=>x.structural)),baseStructural=rows.map(r=>r.map(x=>x.z[1]*rd.beta[1]+x.z[5]*rd.beta[5]));
 check(structural.every((r,i)=>r[i].every(x=>Math.abs(x)<1e-10)),"self structural loss");
 check(structural[2][6].every(x=>Math.abs(x)<1e-9),"integer translation invariance");
 return {names:["elbow","rotated_elbow","disconnected","relocated_component","counter","junction_faint","translated_disconnected","offset_counter","faded_component","exchanged_components"],mat,structural,baseStructural,translation:{old:baseStructural[2][6],gated:structural[2][6]},geometry:rd.prepared.map(a=>a.levels.map(l=>l.rings.length))};
}
function scorer(B,H){
 let b=patch(B,'need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length)','need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length||(x.length>h.indexOf("trial_type")&&x[h.indexOf("trial_type")]==="survey-text"))');
 let s=patch(H,'function score(frozen,inputs,start,schema){','function score(frozen,inputs,start,schema,dynamic){');
 s=patch(s,'const pair=j=>x.t*N+j;','const dynamicCosts=dynamic(x,rivals);const pair=j=>x.t*N+j;');
 s=patch(s,'d=rivals.map(j=>m?m[x.t][j]:0)','d=dynamicCosts[n]||rivals.map(j=>m?m[x.t][j]:0)');
 s=patch(s,'for(let base of ["uniform","pixel64"]){','for(let base of ["uniform","pixel64","dinov3_base_layer13","symbolic","elastic_replay","credit_only"]){');
 return {schema:Function(b)().schema,scorer:Function(s)()};
}
function extend(f){return {...f,ranks:{...f.ranks,...Object.fromEntries(["elastic_replay","shared_frame","credit_only",...newNames].map(n=>[n,null]))}}}
function score(f,B,H,inputs,start,rd){
 let {schema,scorer:s}=scorer(B,H),audit={wrong:0,changed:Object.fromEntries(newNames.map(k=>[k,[0,0]]))};
 function dynamic(x,rivals){
  let r=rd.row(x.t,x.opts),v=rivals.map(j=>r[x.opts.indexOf(j)]),a=v.map(y=>y.credit);
  audit.wrong++;
  for(let n of newNames){let d=v.map(z=>z[n]),j=rivals.indexOf(x.j),rank=(p)=>p.filter(w=>w<p[j]).length+(p.filter(w=>w===p[j]).length-1)/2;
   audit.changed[n][0]+=+(rank(a)!==rank(d));audit.changed[n][1]+=rank(a)-rank(d);}
  return Object.fromEntries([["elastic_replay","cost"],["shared_frame","gcost"],["credit_only","credit"],...newNames.map(n=>[n,n])].map(([n,k])=>[n,v.map(z=>z[k])]));
 }
 let r=s.score(extend(f),inputs,start,schema,dynamic);check(r.wrong===audit.wrong,"wrong mass");r.audit=audit;r.cache=rd.cache.size;return r;
}
function combine(f,B,H,shards){
 let r=scorer(B,H).scorer.combine(extend(f),shards);
 r.audit={wrong:sum(shards.map(s=>s.audit.wrong)),changed:Object.fromEntries(newNames.map(n=>[n,[0,1].map(k=>sum(shards.map(s=>s.audit.changed[n][k])))]))};
 return r;
}
return {makeReader,fixtures,score,combine,newNames};
