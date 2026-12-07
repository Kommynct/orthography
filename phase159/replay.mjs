// Replay exact Phase159 fit; no participant-level output.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
const dir=dirname(fileURLToPath(import.meta.url));
if(process.argv.length!==5)throw Error('usage: node phase159/replay.mjs phase158/evidence.tar.xz PRIVATE.bin OUT.json');
const [archive,packet,out]=process.argv.slice(2),a=readFileSync(archive),b=readFileSync(packet);
const hash=x=>createHash('sha256').update(x).digest('hex');
if(hash(a)!=='3bbcb09e011d0bace01e9550f8797dca374611874b28602ad166007501a4be3b'||hash(b)!=='a04393580291cc0835ac42e0eac541a4fab86748edd7ce25c5c45d8d8354b514')throw Error('input hash mismatch');
const load=n=>Function(readFileSync(join(dir,n),'utf8'))();
const d=load('decode.js'),f=d.npz(d.xzTar(a)['phase158/out/predictions.npz']);
const result=load('calibrate.js').run(f,b,d.check);
const blob=x=>createHash('sha1').update('blob '+x.length+'\0').update(x).digest('hex');
result.provenance={archive_blob:blob(a),decode_blob:blob(readFileSync(join(dir,'decode.js'))),calibrate_blob:blob(readFileSync(join(dir,'calibrate.js'))),packet_sha256:hash(b),packet_crc32:d.crc32(b)};
writeFileSync(out,JSON.stringify(result,null,2)+'\n');
