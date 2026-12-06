function historicalMargin(data) {
  const chars="abcdefghijklmnopqrstuvwxyz0123456789",fractions=[0,.01,.025,.05,.1,.2],CELL=[24,36],dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),area=p=>Math.abs(p.reduce((s,a,i)=>{const b=p[(i+1)%p.length];return s+a[0]*b[1]-a[1]*b[0]},0))/2,cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),equal=(a,b)=>a[0]===b[0]&&a[1]===b[1];
  const inside=(p,r)=>{let yes=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])yes=!yes}return yes};
  function intersects(a,b,c,d,same){if(Math.max(a[0],b[0])+1e-10<Math.min(c[0],d[0])||Math.max(c[0],d[0])+1e-10<Math.min(a[0],b[0])||Math.max(a[1],b[1])+1e-10<Math.min(c[1],d[1])||Math.max(c[1],d[1])+1e-10<Math.min(a[1],b[1]))return false;const o=[cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)],hit=(o[0]*o[1]<=0||Math.abs(o[0])<1e-12||Math.abs(o[1])<1e-12)&&(o[2]*o[3]<=0||Math.abs(o[2])<1e-12||Math.abs(o[3])<1e-12);if(!hit)return false;if(!same&&(equal(a,c)||equal(a,d)||equal(b,c)||equal(b,d))&&o.some(x=>Math.abs(x)>1e-12))return false;return true}
  function geometry(ch){const rings=data.mapping[ch].map(r=>r.map((z,i)=>{const n=r[(i+1)%r.length][0],p=r[(i+r.length-1)%r.length][0];for(let k=0;k<2;k++)if(Math.abs(z[1][k]-(z[0][k]+(n[k]-z[0][k])/3))>1e-10||Math.abs(z[2][k]-(z[0][k]-(z[0][k]-p[k])/3))>1e-10)throw Error("nonlinear "+ch);return [z[0][0]*data.layout[0]+2,z[0][1]*data.layout[1]+3]}));
    for(let k=0;k<rings.length;k++){const a=rings[k];for(let i=0;i<a.length;i++)for(let l=k;l<rings.length;l++){const b=rings[l];for(let j=0;j<b.length;j++){if(k===l&&(i===j||(i+1)%a.length===j||(j+1)%a.length===i))continue;if(intersects(a[i],a[(i+1)%a.length],b[j],b[(j+1)%b.length],k===l))throw Error("unsupported ring intersection "+ch)}}}
    const areas=rings.map(area),parents=rings.map((r,i)=>{let p=-1;for(let j=0;j<rings.length;j++)if(j!==i&&areas[j]>areas[i]){const test=r.find(x=>!rings[j].some(y=>equal(x,y)));if(!test)throw Error("ambiguous nesting");if(inside(test,rings[j])&&(p<0||areas[j]<areas[p]))p=j}return p}),depths=parents.map(p=>{let n=0;while(p!==-1){n++;p=parents[p]}return n}),groups=rings.map((r,i)=>depths[i]%2===0?[i,...parents.flatMap((p,j)=>p===i?[j]:[])]:null).filter(Boolean),garea=g=>areas[g[0]]-g.slice(1).reduce((s,i)=>s+areas[i],0);
    groups.sort((a,b)=>garea(b)-garea(a));return {rings,depths,groups,nativeArea:groups.reduce((s,g)=>s+garea(g),0),coreArea:garea(groups[0])}}
  function clip(r,axis,threshold,sign){if(!r.length)return r;const out=[];let a=r[r.length-1],ain=sign*(a[axis]-threshold)>=0;for(const b of r){const bin=sign*(b[axis]-threshold)>=0;if(ain!==bin){const t=(threshold-a[axis])/(b[axis]-a[axis]);out.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])])}if(bin)out.push(b);a=b;ain=bin}return out}
  function render(g,scale){const w=CELL[0]*scale,h=CELL[1]*scale,full=new Float64Array(w*h),core=new Float64Array(w*h),coreIds=new Set(g.groups[0]);for(let k=0;k<g.rings.length;k++){const r=g.rings[k],sgn=g.depths[k]%2===0?1:-1,x0=Math.max(0,Math.floor(scale*Math.min(...r.map(p=>p[0])))),x1=Math.min(w,Math.ceil(scale*Math.max(...r.map(p=>p[0])))),y0=Math.max(0,Math.floor(scale*Math.min(...r.map(p=>p[1])))),y1=Math.min(h,Math.ceil(scale*Math.max(...r.map(p=>p[1]))));for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){const p=clip(clip(clip(clip(r,0,x/scale,1),0,(x+1)/scale,-1),1,y/scale,1),1,(y+1)/scale,-1),v=sgn*area(p)*scale*scale;full[y*w+x]+=v;if(coreIds.has(k))core[y*w+x]+=v}}
    const sum=a=>a.reduce((s,x)=>s+x,0);for(const a of [full,core])for(let i=0;i<a.length;i++){if(a[i]<-1e-9||a[i]>1+1e-9)throw Error("coverage bound");a[i]=Math.max(0,Math.min(1,a[i]))}if(Math.abs(sum(full)/scale**2-g.nativeArea)>1e-8||Math.abs(sum(core)/scale**2-g.coreArea)>1e-8)throw Error("mass parity");return {full,core,mass:sum(full),coreShare:sum(core)/sum(full)}}
  function blur(a,scale,sigma){const w=CELL[0]*scale,h=CELL[1]*scale,s=sigma*scale,r=Math.floor(4*s+.5),k=Array.from({length:2*r+1},(_,i)=>Math.exp(-.5*((i-r)/s)**2)),z=k.reduce((a,b)=>a+b,0);for(let i=0;i<k.length;i++)k[i]/=z;const t=new Float64Array(a.length),b=new Float64Array(a.length);for(let y=0;y<h;y++)for(let x=0;x<w;x++){let u=0;for(let i=Math.max(-r,-x);i<=Math.min(r,w-x-1);i++)u+=k[i+r]*a[y*w+x+i];t[y*w+x]=u}for(let y=0;y<h;y++)for(let x=0;x<w;x++){let u=0;for(let i=Math.max(-r,-y);i<=Math.min(r,h-y-1);i++)u+=k[i+r]*t[(y+i)*w+x];b[y*w+x]=u}return b}
  function canon(g,onlyCore){
 const ids=onlyCore?g.groups[0]:g.rings.map((_,i)=>i),rings=ids.map(i=>g.rings[i]),depths=ids.map(i=>g.depths[i]%2),groups=onlyCore?[ids.map((_,i)=>i)]:g.groups;
 let a=0,x=0,y=0;
 for(let i=0;i<rings.length;i++){const r=rings[i];let z=0,u=0,v=0;for(let j=0;j<r.length;j++){const p=r[j],q=r[(j+1)%r.length],w=p[0]*q[1]-q[0]*p[1];z+=w;u+=(p[0]+q[0])*w;v+=(p[1]+q[1])*w}const m=Math.abs(z)/2*(depths[i]?-1:1);a+=m;x+=m*u/(3*z);y+=m*v/(3*z)}
 x/=a;y/=a;let d=0;const all=rings.flat();for(let i=0;i<all.length;i++)for(let j=0;j<i;j++)d=Math.max(d,Math.hypot(all[i][0]-all[j][0],all[i][1]-all[j][1]));const s=16/d;
 return {rings:rings.map(r=>r.map(p=>[(p[0]-x)*s+12,(p[1]-y)*s+18])),depths,groups,nativeArea:a*s*s,coreArea:(onlyCore?a:g.coreArea)*s*s}
}
const g=Array.from(chars,geometry),out=[];
 for(const scale of [1,2]){
   const full=g.map(x=>render(canon(x,false),scale).full),core=g.map(x=>render(canon(x,true),scale).full),a=[...full,...core],n=chars.length;
   for(const sigma of [.6,1.2]){
     const v=a.map(q=>{const t=blur(q,scale,sigma),z=Math.sqrt(dot(t,t));return blur(t.map(x=>x/z),scale,sigma)}),rows=[];
     for(let i=0;i<n;i++){
       let rivals="",margin=[],state=[];
       for(let j=0;j<n;j++){
         if(i===j)continue;
         rivals+=chars[j];const best=Array(fractions.length).fill(Infinity),which=Array(fractions.length).fill(-1);
         for(let u=0;u<2;u++)for(let w=0;w<2;w++){
           const q=a[i+n*u],m=q.reduce((s,x)=>s+x,0),c=v[i+n*u].map((x,k)=>x-v[j+n*w][k]),initial=dot(q,c),order=Array.from(q.keys()).filter(k=>q[k]>0&&c[k]>0).sort((a,b)=>c[b]-c[a]);
           for(let b=0;b<fractions.length;b++){let left=fractions[b]*m,z=initial;for(const k of order){if(left<=0)break;const d=Math.min(left,q[k]);z-=d*c[k];left-=d}if(z<best[b]){best[b]=z;which[b]=2*u+w}}
         }
         margin.push(best);state.push(which);
       }
       rows.push({query:chars[i],rivals,margin,state,core_mass_share:g[i].coreArea/g[i].nativeArea})
     }
     out.push({scale,sigma,rows})
   }
 }
 return {scope:"all four full/core variant pairs; worst per ordered identity and budget; centered structural, not physical optics",characters:chars,conditions:out}
}

module.exports=historicalMargin;
if(require.main===module){const fs=require('node:fs');const x=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));process.stdout.write(JSON.stringify(historicalMargin(x))+'\n')}
