const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=__dirname,read=p=>fs.readFileSync(path.join(root,p)),hash=b=>crypto.createHash('sha1').update(Buffer.from('blob '+b.length+'\0')).update(b).digest('hex');
const src=read('elastic_replay.js');if(hash(src)!=='5bd3c9f67d9aa075075f073f8a8e9e35918d7f39')throw Error('source hash');
const E=Function(src.toString())(),fit=JSON.parse(read('fit.json')),key=process.argv[2],buf=read(key+'.f64');
if(buf.length!==26*96*96*8)throw Error('raster size');
const images=Array.from({length:26},(_,i)=>Float64Array.from({length:96*96},(_,j)=>buf.readDoubleLE(8*(i*96*96+j))));
const refs=Array.from({length:26},(_,i)=>i),r=E.reader(images,fit),ret={cost:[],gcost:[],credit:[]};
for(let i=0;i<26;i++){const row=r.row(i,refs);for(const k of Object.keys(ret)){let a=row.map(v=>v[k]);if(!a.every(Number.isFinite))throw Error('nonfinite');ret[k].push(a)}if(i%5===0)console.log(key,i,r.cache.size)}
if(r.cache.size!==676)throw Error('incomplete pairs');
fs.writeFileSync(path.join(root,key+'.json'),JSON.stringify(ret)+'\n');console.log(key,'complete');
