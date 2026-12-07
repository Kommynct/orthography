// Exact pinned Phase152 negative geometry; never a new synthesis seed.
function check(x,m){if(!x)throw Error(m)}
function replace(s,a,b){check(s.split(a).length===2,"archive patch mismatch");return s.replace(a,b)}
function selected(D,B,raw){
 const base=Function(B)(),sha=base.blob(raw);check(sha==="759bf2ade2171ecf410e5f445dd2117f5d5d4299","archive digest");
 let s=D;
 s=replace(s,'b.length===56984','b.length===178504');
 s=replace(s,'let pos=24,out=[],ctrl=b[pos++];check(ctrl===226,"chunk control");','let pos=32,out=[],ctrl=b[pos++];check(ctrl===229,"chunk control");');
 s=replace(s,'let lm=lenModel(),rm=lenModel(),range=0xffffffff,code=0;','let lm=lenModel(),rm=lenModel(),range=0xffffffff,code=0;let total=0;');
 s=replace(s,'while(out.length<size){','for(let chunk=0;chunk<3;chunk++){if(chunk){ctrl=b[pos++];check(ctrl=== (chunk===1?134:128),"continuation");size=((ctrl&31)<<16)+(b[pos++]<<8)+b[pos++]+1;packed=(b[pos++]<<8)+b[pos++]+1;end=pos+packed;range=0xffffffff;code=0;check(b[pos++]===0,"continuation range marker");for(let j=0;j<4;j++)code=((code<<8)|b[pos++])>>>0;}total+=size;size=total;while(out.length<size){');
 s=replace(s,'check(out.length===size&&b[end]===0,"xz size");','check(out.length===size,"chunk size");pos=end;}check(out.length===839680&&b[end]===0,"xz size");');
 s=replace(s,'crc===0x6957f2b811655033n','crc===0x727283b6ed88689bn');
 const t=Function(s)().xzTar(raw),b=t["phase152/selected.json"];check(b.length===83639,"selected size");
 let str="";for(let i=0;i<b.length;i++)str+=String.fromCharCode(b[i]);const j=JSON.parse(str);
 check(j.phase===152&&j.qualification==="none"&&j.width===14&&j.height===24&&j.regions.length===36&&new Set(j.score.mapping).size===36,"fixture identity");
 return {j,blob:base.blob(b),archive:sha};
}
function area(p){let z=0;for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length];z+=a[0]*b[1]-a[1]*b[0]}return Math.abs(z)/2}
function clip(p,axis,edge,greater){
 const inside=v=>greater?v[axis]>=edge:v[axis]<=edge;let q=[];
 if(!p.length)return q;let a=p.at(-1),ins=inside(a);
 for(let b of p){let cur=inside(b);if(cur!==ins){let t=(edge-a[axis])/(b[axis]-a[axis]),v=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];v[axis]=edge;q.push(v)}if(cur)q.push(b);a=b;ins=cur}return q;
}
function raster(g,s=2,n=48){
 let a=new Float64Array(n*n),polys=g.type==="Polygon"?[g.coordinates]:g.type==="MultiPolygon"?g.coordinates:null;check(polys,"geometry type "+g.type);
 let areaSum=0;
 for(let poly of polys)for(let k=0;k<poly.length;k++){
  const p=poly[k].slice(0,-1).map(v=>[(v[0]+5)*s,v[1]*s]),sign=k===0?1:-1;check(poly[k].length>3&&p.every(v=>v.every(x=>x>=-1e-8&&x<=n+1e-8)),"geometry domain");areaSum+=sign*area(p);
  let l=Math.max(0,Math.floor(Math.min(...p.map(v=>v[0])))),r=Math.min(n,Math.ceil(Math.max(...p.map(v=>v[0])))),t=Math.max(0,Math.floor(Math.min(...p.map(v=>v[1])))),b=Math.min(n,Math.ceil(Math.max(...p.map(v=>v[1]))));
  for(let y=t;y<b;y++){let row=clip(clip(p,1,y,true),1,y+1,false);for(let x=l;x<r;x++)a[y*n+x]+=sign*area(clip(clip(row,0,x,true),0,x+1,false))}
 }
 check(a.every(v=>v>=-1e-8&&v<=1+1e-8),"pixel coverage");
 a=Float64Array.from(a,v=>Math.min(1,Math.max(0,v)));let err=Math.abs(a.reduce((s,v)=>s+v,0)-areaSum);check(err<1e-6,"area conservation "+err);return {a,area:areaSum/s**2,error:err};
}
function run(j,S,E,f){
 const names=["cost","credit","no_rarity","no_relative","spatial_credit","context_credit","joint_credit"],CH="abcdefghijklmnopqrstuvwxyz0123456789",rr=j.score.mapping.map(i=>raster(JSON.parse(j.regions[i]))),rd=Function(S)().makeReader(E,rr.map(x=>x.a),f,2,48),ids=Array.from({length:36},(_,i)=>i);
 let rows=ids.map(i=>rd.row(i,ids));let matrices=Object.fromEntries(names.map(n=>[n,rows.map((r,i)=>r.map((x,j)=>j===i?null:x[n]-r[i][n]))]));
 const families=["bmstw346d","ij","cl","ahp2","k01v","grxy9"],family=(i,j)=>families.some(s=>s.includes(CH[i])&&s.includes(CH[j])),results={};
 for(let [n,m] of Object.entries(matrices)){
  let pairs=[];for(let i=0;i<36;i++)for(let j=i+1;j<36;j++)pairs.push({pair:CH[i]+CH[j],margin:Math.min(m[i][j],m[j][i]),family:family(i,j)});
  pairs.sort((a,b)=>a.margin-b.margin);let inside=pairs.filter(x=>x.family),outside=pairs.filter(x=>!x.family);
  let auc=inside.reduce((z,x)=>z+outside.reduce((s,y)=>s+(x.margin<y.margin?1:x.margin===y.margin?.5:0),0),0)/(inside.length*outside.length);
  results[n]={minimum:pairs[0].margin,family_rank_auc:auc,closest:pairs.slice(0,20),inside:inside.length,outside:outside.length,rows:m.map((r,i)=>{let v=r.map((x,j)=>j===i?Infinity:x),p=Math.min(...v);return {id:CH[i],rival:CH[v.indexOf(p)],margin:p}}),all_pairs:pairs};
 }
 return {mapping:j.score.mapping,area:rr.map(x=>x.area),max_area_error:Math.max(...rr.map(x=>x.error)),results};
}
return {selected,raster,run};
