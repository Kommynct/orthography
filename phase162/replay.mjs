// Offline replay of the completed, now-exposed Phase162 holdout. No raw rows emitted.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
const root=dirname(dirname(fileURLToPath(import.meta.url)));
const [source,start,out]=process.argv.slice(2);
if(!source||!out)throw Error('source dir, shard start/combine/tie, output required');
const bytes=p=>readFileSync(join(root,p)),txt=p=>bytes(p).toString('utf8'),load=p=>JSON.parse(txt(p));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const f=load('phase160/FROZEN.json'),i=load('phase161/INPUTS.json'),c=load('phase162/source-bundle.json');
for(const [p,h] of Object.entries({'phase160/FROZEN.json':i.phase160_frozen_blob,'phase161/INPUTS.json':'ba5be6969485d42a19d434b3fc257da24de4e34e','phase162/source-bundle.json':'2a20e714d0e6f2551c877e3405dde4b2c7335d98'}))if(blob(bytes(p))!==h)throw Error('source hash '+p);
for(const [p,v] of Object.entries(c.sources))if(blob(Buffer.from(v.content))!==v.sha)throw Error('bundle hash '+p);
const B=c.sources['phase160/benchmark.js'].content,H=c.sources['phase160/shards.js'].content,S=c.sources['phase161/score.js'].content,A=Function(c.sources['phase162/holdout.js'].content)();
let result;
if(start==='combine'){
 const shards=[0,10,20,30,40,50,60,70].map(n=>load('phase162/shard-'+n+'.json'));
 if(shards.flatMap(s=>s.provenance.readers).join()!==f.hold.map(x=>x.sha).join())throw Error('hold manifest mismatch');
 result=A.combine(f,B,H,S,shards);
}else if(start==='tie'){
 result=Function(txt('phase162/tie_audit.js'))().audit(load('phase162/results.json'));
}else{
 const n=Number(start);
 if(![0,10,20,30,40,50,60,70].includes(n))throw Error('invalid start');
 const d=Function(c.sources['phase159/decode.js'].content)(),e=Function(c.sources['phase161/elastic_replay.js'].content)(),r=Function(c.sources['phase161/render.js'].content)();
 const z=readFileSync(join(source,'2_shape_LoT/stimuli.zip'));
 if(blob(z)!==i.zip_blob)throw Error('stimuli zip hash');
 const g=r.render96(B,new Uint8Array(z),new Map(Object.entries(i.image_blobs)),d);
 if(g.paths.join()!==f.paths.join())throw Error('image order');
 const rd=e.reader(g.images,i.fit);
 const inputs=f.hold.slice(n,n+10).map(x=>{const b=readFileSync(join(source,x.path));if(blob(b)!==x.sha)throw Error('reader hash');return b.toString('utf8')});
 result=A.score(f,B,H,S,inputs,n,rd,i.near_tie_diagnostic);
}
writeFileSync(out,JSON.stringify(result,null,2)+'\n');
