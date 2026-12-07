// Offline replay from pinned public source checkout; source raw records not emitted.
// Usage: node phase161/replay.mjs SOURCE_DIR START OUTPUT
// START in 0,10,20,30,40. START=combine uses five stored Phase161 shards.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
const root=dirname(dirname(fileURLToPath(import.meta.url)));
const [source,start,out]=process.argv.slice(2);
if(!source||!out)throw Error('source dir, start or combine, output required');
const bytes=p=>readFileSync(join(root,p)),txt=p=>bytes(p).toString('utf8'),load=p=>JSON.parse(txt(p));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const f=load('phase160/FROZEN.json'),i=load('phase161/INPUTS.json');
const B=txt('phase160/benchmark.js'),H=txt('phase160/shards.js'),S=Function(txt('phase161/score.js'))();
if(start==='combine'){
 const shards=[0,10,20,30,40].map(n=>load('phase161/shard-'+n+'.json'));
 writeFileSync(out,JSON.stringify(S.combine(f,B,H,shards))+'\n');
}else{
 const n=Number(start);
 if(![0,10,20,30,40].includes(n))throw Error('invalid DEV shard start');
 for(let [p,h] of Object.entries({'phase160/FROZEN.json':i.phase160_frozen_blob,'phase160/benchmark.js':i.benchmark_blob,'phase159/decode.js':i.decoder_blob,'phase161/elastic_replay.js':i.elastic_blob,'phase161/render.js':i.renderer_blob}))if(blob(bytes(p))!==h)throw Error('source hash '+p);
 const d=Function(txt('phase159/decode.js'))(),e=Function(txt('phase161/elastic_replay.js'))(),r=Function(txt('phase161/render.js'))();
 const z=readFileSync(join(source,'2_shape_LoT/stimuli.zip'));
 if(blob(z)!==i.zip_blob)throw Error('stimuli zip hash');
 const g=r.render96(B,new Uint8Array(z),new Map(Object.entries(i.image_blobs)),d);
 if(g.paths.join()!==f.paths.join())throw Error('image order');
 const rd=e.reader(g.images,i.fit),records=f.dev.slice(n,n+10).map(x=>{const b=readFileSync(join(source,x.path));if(blob(b)!==x.sha)throw Error('DEV reader hash');return b.toString('utf8')});
 const result=S.score(f,B,H,records,n,rd,i.near_tie_diagnostic);
 writeFileSync(out,JSON.stringify(result)+'\n');
}
