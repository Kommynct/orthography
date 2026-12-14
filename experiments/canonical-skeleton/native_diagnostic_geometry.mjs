// Geometry-only replay; no source outcomes or model changes.
import {readFileSync,writeFileSync} from 'node:fs';
const [selected,out]=process.argv.slice(2);
const read=p=>readFileSync(p,'utf8'),load=p=>JSON.parse(read(p));
const N=Function(read('phase163/negative.js'))(), E=read('phase161/elastic_replay.js');
const S=Function(read('phase163/structural.js'))(), fit=load('phase161/ARCHIVE.json').fit;
const j=load(selected), old=load('phase163/negative-results.json');
if(j.phase!==152||j.qualification!=='none'||j.width!==14||j.height!==24||j.regions.length!==36||new Set(j.score.mapping).size!==36||JSON.stringify(j.score.mapping)!==JSON.stringify(old.mapping))throw Error('negative fixture mismatch');
const rasters={};
let maxArea=0;
for(const n of [12,18,24,48]){
 const s=n/24;
 rasters[n]=j.score.mapping.map((i,k)=>{
  const r=N.raster(JSON.parse(j.regions[i]),s,n);
  maxArea=Math.max(maxArea,Math.abs(r.area-old.area[k]),r.error);
  return Array.from(r.a);
 });
}
if(maxArea>1e-7)throw Error('area parity');
const fresh=S.fixtures(E,fit), archived=load('phase163/fixtures.json');
let count=0,delta=0;
function compare(a,b){
 if(typeof a==='number'){if(typeof b!=='number'||!Number.isFinite(a)||!Number.isFinite(b))throw Error('numeric parity');delta=Math.max(delta,Math.abs(a-b));count++;return}
 if(Array.isArray(a)){if(!Array.isArray(b)||a.length!==b.length)throw Error('array parity');a.forEach((x,i)=>compare(x,b[i]));return}
 if(a&&typeof a==='object'){if(!b||Object.keys(a).sort().join()!==Object.keys(b).sort().join())throw Error('key parity');Object.keys(a).forEach(k=>compare(a[k],b[k]));return}
 if(a!==b)throw Error('value parity');
}
compare(fresh,archived);
if(count<100||delta>1e-8)throw Error('structural fixture parity '+delta);
const elastic=Object.fromEntries(Object.entries(old.results).map(([k,v])=>[k,{minimum:v.minimum,family_rank_auc:v.family_rank_auc,closest:v.closest,rows:v.rows}]));
writeFileSync(out,JSON.stringify({rasters,area_max_error:maxArea,fixture_numeric_count:count,fixture_max_error:delta,fixtures:fresh,archived_phase152_elastic:elastic})+'\n');
