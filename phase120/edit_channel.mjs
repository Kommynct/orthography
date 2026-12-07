// Development-only normalized response likelihood. No geometry observer or acceptance role.
export const ALPHABET=["a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y","z","0","1","2","3","4","5","6","7","8","9","!","\"","#","$","%","&","(",")","*","+",",","-",".","/",":",";","<","=",">","?","@","[","\\","]","^","_","`","{","|","}","~","'"];
function initialize(a,quality) {
  const u=1/a.length, pi=a.map(()=>u), C=a.slice(0,26).map(x=>a.map(y=>y===x?quality:y==="."?(1-quality)*0.4:(1-quality)*0.6/(a.length-2)));
  return {q:.025,d:.04,pi,C};
}

function channel(x,y,p,a,w=0,stats=null) {
  const n=x.length,m=y.length,W=m+1,N=(n+1)*W,idx=(i,j)=>i*W+j;
  const ix=[...x].map(c=>c.charCodeAt(0)-97),iy=[...y].map(c=>a.indexOf(c));
  if(ix.some(i=>i<0||i>=26)||iy.some(j=>j<0))throw Error("unsupported character");
  const f=new Float64Array(N),b=new Float64Array(N),q=p.q,r=1-q,d=p.d;
  f[0]=1;
  for(let i=0;i<=n;i++)for(let j=0;j<=m;j++){
    let k=idx(i,j),v=f[k];
    if(j<m)f[k+1]+=v*q*p.pi[iy[j]];
    if(i<n){f[k+W]+=v*r*d;if(j<m)f[k+W+1]+=v*r*(1-d)*p.C[ix[i]][iy[j]];}
  }
  const z=r*f[N-1];if(!(z>0&&Number.isFinite(z)))throw Error("invalid likelihood or numerical underflow");
  if(!stats)return z;
  b[N-1]=r;
  for(let i=n;i>=0;i--)for(let j=m;j>=0;j--){
    let k=idx(i,j);
    if(j<m)b[k]+=q*p.pi[iy[j]]*b[k+1];
    if(i<n){b[k]+=r*d*b[k+W];if(j<m)b[k]+=r*(1-d)*p.C[ix[i]][iy[j]]*b[k+W+1];}
  }
  if(Math.abs(b[0]/z-1)>1e-10)throw Error("forward/backward mismatch");
  for(let i=0;i<=n;i++)for(let j=0;j<=m;j++){
    let k=idx(i,j),v=w*f[k]/z;
    if(j<m){let t=v*q*p.pi[iy[j]]*b[k+1];stats.I+=t;stats.pi[iy[j]]+=t;}
    if(i<n){let t=v*r*d*b[k+W];stats.D+=t;if(j<m){let u=v*r*(1-d)*p.C[ix[i]][iy[j]]*b[k+W+1];stats.S+=u;stats.C[ix[i]][iy[j]]+=u;}}
  }
  stats.T+=w;
  return z;
}

function sufficient(a) {
  return {I:.1,D:.1,S:.1,T:.1,pi:a.map(()=>.02),C:Array.from({length:26},(_,i)=>a.map((c,j)=>.02+(i===j?1:0)))};
}

function normalized(xs){let z=xs.reduce((s,v)=>s+v,0);return xs.map(v=>v/z);}

function update(s){return {q:s.I/(s.I+s.D+s.S+s.T),d:s.D/(s.D+s.S),pi:normalized(s.pi),C:s.C.map(normalized)};}

function fit(rows,a,k,iterations=15){
  if(![1,2].includes(k)||!rows.length)throw Error("invalid fit");
  let p=k===1?[initialize(a,.55)]:[initialize(a,.8),initialize(a,.3)],weights=Array(k).fill(1/k),trace=[];
  for(let it=0;it<iterations;it++){
    let s=p.map(()=>sufficient(a)),w=Array(k).fill(.1),ll=0;
    for(const {x,y} of rows){let probs=p.map((v,j)=>weights[j]*channel(x,y,v,a)),z=probs.reduce((u,v)=>u+v,0);ll+=Math.log(z);for(let j=0;j<k;j++){let t=probs[j]/z;w[j]+=t;channel(x,y,p[j],a,t,s[j]);}}
    trace.push(ll/rows.length);p=s.map(update);weights=normalized(w);
  }
  const model={p,weights};
  return {model,training_mean_loglik:score(rows,model,a).mean_loglik,trace};
}

function probability(x,y,model,a){return model.p.reduce((z,p,j)=>z+model.weights[j]*channel(x,y,p,a),0);}

function score(rows,model,a){
  let loglik=0,exactP=0,blankP=0,exactN=0,blankN=0;
  for(const {x,y} of rows){loglik+=Math.log(probability(x,y,model,a));exactP+=probability(x,x,model,a);blankP+=probability(x,"",model,a);exactN+=+(x===y);blankN+=+(!y);}
  let n=rows.length;return {n,mean_loglik:loglik/n,exact_predicted:exactP/n,exact_observed:exactN/n,blank_predicted:blankP/n,blank_observed:blankN/n};
}

function selftest(a){
  const p=initialize(a,.6),x="a",blank=channel(x,"",p,a),exact=channel(x,"a",p,a),r=1-p.q;
  const blankExpected=r*r*p.d,exactExpected=r*r*((1-p.d)*p.C[0][0]+2*p.d*p.q*p.pi[0]);
  if(Math.abs(blank-blankExpected)>1e-12||Math.abs(exact-exactExpected)>1e-12)throw Error("analytic one-letter cases");
  let s=sufficient(a);channel("abc","a.c",p,a,1,s);
  if(Math.abs((s.D-.1)+(s.S-.1)-3)>1e-10||Math.abs((s.I-.1)+(s.S-.1)-3)>1e-10)throw Error("alignment posterior count conservation");
  let sum=blank;for(const c of a){sum+=channel(x,c,p,a);for(const d of a)sum+=channel(x,c+d,p,a);}
  let expected=1-(p.d*p.q*p.q*p.q*(4-3*p.q)+(1-p.d)*p.q*p.q*(3-2*p.q));
  if(Math.abs(sum-expected)>1e-10)throw Error("truncated normalization");
  const rows=[{x:"abc",y:"abc"},{x:"abc",y:"a.c"},{x:"abc",y:"ab"},{x:"abc",y:""},{x:"abc",y:"abcc"}];
  let v=fit(rows,a,1,4),m=fit(rows,a,2,4);
  return {blank_analytic_error:Math.abs(blank-blankExpected),exact_analytic_error:Math.abs(exact-exactExpected),truncated_probability_error:Math.abs(sum-expected),posterior_conservation:true,one_state_finite:Number.isFinite(v.training_mean_loglik),two_state_finite:Number.isFinite(m.training_mean_loglik)};
}
export {channel,fit,probability,score,selftest};
