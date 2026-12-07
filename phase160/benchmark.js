// Phase160 fixed source-transfer benchmark. No fitting, no held-reader outcomes.
const N=68,K=6,range=n=>Array.from({length:n},(_,i)=>i);
function check(x,msg){if(!x)throw Error(msg)}
const sum=a=>a.reduce((x,y)=>x+y,0),mean=a=>sum(a)/a.length;
function csv(s){
 let rows=[],row=[],v="",q=false;
 for(let i=0;i<s.length;i++){let c=s[i];if(q){if(c==='"'&&s[i+1]==='"'){v+='"';i++}else if(c==='"')q=false;else v+=c}else if(c==='"'){q=true}else if(c===','){row.push(v);v=""}else if(c==='\n'){row.push(v.replace(/\r$/,''));rows.push(row);row=[];v=""}else v+=c}
 check(!q,"unterminated CSV");if(row.length||v)rows.push([...row,v.replace(/\r$/,'')]);return rows;
}
function sha1(b){
 let n=b.length,padded=new Uint8Array(Math.ceil((n+9)/64)*64);padded.set(b);padded[n]=128;
 let v=new DataView(padded.buffer);v.setUint32(padded.length-8,Math.floor(n/536870912));v.setUint32(padded.length-4,(n*8)>>>0);
 let H=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0],w=new Uint32Array(80),rol=(x,n)=>(x<<n)|(x>>>(32-n));
 for(let p=0;p<padded.length;p+=64){
  for(let i=0;i<16;i++)w[i]=v.getUint32(p+4*i);
  for(let i=16;i<80;i++)w[i]=rol(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);
  let [a,b,c,d,e]=H;
  for(let i=0;i<80;i++){let f,k;if(i<20){f=(b&c)|(~b&d);k=0x5a827999}else if(i<40){f=b^c^d;k=0x6ed9eba1}else if(i<60){f=(b&c)|(b&d)|(c&d);k=0x8f1bbcdc}else{f=b^c^d;k=0xca62c1d6}let t=(rol(a,5)+f+e+k+w[i])|0;e=d;d=c;c=rol(b,30);b=a;a=t}
  H=H.map((x,i)=>(x+[a,b,c,d,e][i])>>>0);
 }
 return H.map(x=>x.toString(16).padStart(8,'0')).join('');
}
function blob(b){let s=Array.from("blob "+b.length+"\0",c=>c.charCodeAt(0)),a=new Uint8Array(s.length+b.length);a.set(s);a.set(b,s.length);return sha1(a)}
function unzip(z,d){
 let v=new DataView(z.buffer,z.byteOffset,z.byteLength),e=z.length-22;
 while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;
 check(e>=0&&e+22+v.getUint16(e+20,true)===z.length,"zip EOCD");
 let n=v.getUint16(e+10,true),p=v.getUint32(e+16,true),out={};
 for(let j=0;j<n;j++){
  check(v.getUint32(p,true)===0x02014b50,"zip central");
  let method=v.getUint16(p+10,true),crc=v.getUint32(p+16,true),c=v.getUint32(p+20,true),u=v.getUint32(p+24,true),nl=v.getUint16(p+28,true),xl=v.getUint16(p+30,true),cl=v.getUint16(p+32,true),q=v.getUint32(p+42,true),name=String.fromCharCode(...z.slice(p+46,p+46+nl));
  p+=46+nl+xl+cl;if(!/^stimuli\/cost-\d+\/[^/]+\.png$/.test(name))continue;
  check(v.getUint32(q,true)===0x04034b50&&v.getUint16(q+8,true)===method,"zip local");let start=q+30+v.getUint16(q+26,true)+v.getUint16(q+28,true);
  let raw=method===0?z.slice(start,start+c):method===8?d.inflate(z.slice(start,start+c),u):null;
  check(raw&&raw.length===u&&d.crc32(raw)===crc&&!out[name],"zip entry");out[name]=raw;
 }
 check(p===e&&Object.keys(out).length===N,"zip coverage");return out;
}
function png(b,d){
 let v=new DataView(b.buffer,b.byteOffset,b.byteLength);check(v.getUint32(0)===0x89504e47&&v.getUint32(4)===0x0d0a1a0a,"png signature");
 let at=8,w,h,chunks=[],type,ch;
 while(at<b.length){let l=v.getUint32(at),tag=String.fromCharCode(...b.slice(at+4,at+8));check(at+12+l<=b.length&&d.crc32(b.slice(at+4,at+8+l))===v.getUint32(at+8+l),"png CRC");let dat=b.slice(at+8,at+8+l);
  if(tag==="IHDR"){w=v.getUint32(at+8);h=v.getUint32(at+12);type=dat[9];ch=type===6?4:type===2?3:type===0?1:type===4?2:0;check(w===256&&h===256&&dat[8]===8&&ch&&dat[10]===0&&dat[11]===0&&dat[12]===0,"PNG layout")}
  if(tag==="IDAT")chunks.push(dat);at+=12+l;
  if(tag==="IEND")break;
 }
 check(at===b.length&&chunks.length>0,"png end");
 let z=new Uint8Array(sum(chunks.map(x=>x.length))),p=0;for(let x of chunks){z.set(x,p);p+=x.length}
 check((z[0]&15)===8&&((z[0]<<8)+z[1])%31===0&&!(z[1]&32),"zlib header");let stride=w*ch,raw=d.inflate(z.slice(2,-4),h*(stride+1)),pix=new Uint8Array(h*stride);
 let a1=1,a2=0;for(let x of raw){a1=(a1+x)%65521;a2=(a2+a1)%65521}check(((a2<<16)|a1)>>>0===new DataView(z.buffer).getUint32(z.length-4),"adler");
 function paeth(a,b,c){let p=a+b-c,x=Math.abs(p-a),y=Math.abs(p-b),z=Math.abs(p-c);return x<=y&&x<=z?a:y<=z?b:c}
 for(let y=0;y<h;y++){let f=raw[y*(stride+1)];check(f<=4,"PNG filter");
  for(let x=0;x<stride;x++){let i=y*stride+x,a=x>=ch?pix[i-ch]:0,b=y?pix[i-stride]:0,c=y&&x>=ch?pix[i-stride-ch]:0;pix[i]=(raw[y*(stride+1)+1+x]+(f===0?0:f===1?a:f===2?b:f===3?(a+b)>>1:paeth(a,b,c)))&255}
 }
 let pooled=new Float64Array(4096);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let i=(y*w+x)*ch,L=type===0||type===4?pix[i]:.2126*pix[i]+.7152*pix[i+1]+.0722*pix[i+2],alpha=type===6?pix[i+3]:type===4?pix[i+1]:255;pooled[(y>>2)*64+(x>>2)]+=(255-L)*alpha/(255*255*16)}
 return pooled;
}
const basename=s=>s.split('/').at(-1).replace(/\.png$/,'');
function geom(zip,tree,d){
 let im=unzip(zip,d),paths=Object.keys(im).sort(),labels=paths.map(basename),cost=paths.map(x=>+x.split('/')[1].slice(5));
 check(new Set(labels).size===N&&paths.every(p=>tree.get("2_shape_LoT/"+p)===blob(im[p])),"image bytes differ from pinned individual blobs");
 let p64=paths.map(p=>png(im[p],d)),p16=p64.map(a=>{let b=new Float64Array(256);for(let y=0;y<64;y++)for(let x=0;x<64;x++)b[(y>>2)*16+(x>>2)]+=a[y*64+x]/16;return b});
 let mat=fn=>range(N).map(i=>range(N).map(j=>fn(i,j)));
 let rms=(a,b)=>Math.sqrt(sum(Array.from(a,(x,k)=>(x-b[k])**2))/a.length);
 let ink=p64.map(a=>mean(Array.from(a)));
 check(ink.every(x=>x>0&&x<1),"blank/invalid PNG");
 return {labels,paths,cost,matrices:{pixel64:mat((i,j)=>rms(p64[i],p64[j])),pixel16:mat((i,j)=>rms(p16[i],p16[j])),ink:mat((i,j)=>Math.abs(ink[i]-ink[j])),MDL:mat((i,j)=>Math.abs(cost[i]-cost[j]))},ink};
}
function rdm(s,labels){
 let [head,...rows]=csv(s);check(head.length===N+1&&rows.length===N&&new Set(head.slice(1)).size===N&&labels.every(x=>head.includes(x)),"RDM columns");
 let rr=new Map(rows.map(r=>[r[0],r]));check(rr.size===N&&rows.every(r=>r.length===N+1)&&labels.every(x=>rr.has(x)),"RDM rows");
 let ix=labels.map(x=>head.indexOf(x));let a=labels.map(x=>ix.map(j=>{let v=rr.get(x)[j];check(v!==""&&Number.isFinite(+v)&&+v>=0,"RDM value");return +v}));
 check(a.every((r,i)=>r[i]===0&&r.every((x,j)=>Math.abs(x-a[j][i])<1e-8*Math.max(1,x))),"RDM symmetry/diagonal");return a;
}
function symbolic(s,g){
 let [h,...rows]=csv(s),keys=["Nex","Ni2","Ni3","Ni4","closure","Ndis"],ix=keys.map(x=>h.indexOf(x));check(h[0]==="reference"&&ix.every(x=>x>0),"symbolic header");
 let r=new Map(rows.map(x=>[basename(x[0]),x]));check(r.size===N&&rows.length===N&&g.labels.every(x=>r.has(x)),"symbolic coverage");
 let a=g.labels.map(n=>ix.map(j=>{let v=r.get(n)[j];check(v!==""&&Number.isInteger(+v)&&+v>=0,"symbolic counts");return +v}));
 return range(N).map(i=>range(N).map(j=>sum(a[i].map((x,k)=>Math.abs(x-a[j][k])))));
}
function schema(s,g){
 let [h,...rows]=csv(s),need=["trial_type","trial_index","ID","responses","reference","distractors","rot"];
 check(need.every(x=>h.includes(x))&&rows.every(x=>x.length===h.length),"trial schema");
 let col=Object.fromEntries(need.map(x=>[x,h.indexOf(x)])),id=new Set(),used=new Set(),out=[],practice=0,other=0,empty=0,illegal=0;
 const resolve=p=>{check(p.startsWith("./stimuli/"),"stimulus path");let j=g.paths.indexOf(p.slice(2));check(j>=0,"unknown stimulus path");return j};
 for(let r of rows){
  if(r[col.trial_type]!=="oddball-grid-img"){other++;continue}
  let ref=r[col.reference];if(ref.startsWith("./stimuli_train/")){practice++;continue}
  let t=resolve(ref),opts=r[col.distractors].split(",").map(resolve);check(opts.length===K&&new Set(opts).size===K&&opts.includes(t),"legal choice set");
  let rot=r[col.rot].split(",").map(x=>{check(x.trim()!==""&&Number.isFinite(+x),"rotation field");return +x});check(rot.length===K,"rotation length");
  let trial=r[col.trial_index];check(!used.has(trial),"duplicate trial index");used.add(trial);id.add(r[col.ID]);
  let v=r[col.responses],j=-1;
  if(v==="")empty++;
  else {check(v.startsWith("./stimuli/"),"unexpected response format");j=g.paths.indexOf(v.slice(2));if(j<0||!opts.includes(j)){illegal++;j=-1}}
  out.push({t,opts,j,rot});
 }
 check(id.size===1&&[...id][0]!==""&&out.length>0,"reader linkage");
 return {trials:out,practice,other,empty,illegal,targets:new Set(out.map(x=>x.t)).size};
}
function score(g,inputs,models){
 const modelNames=Object.keys(models),results={},R=inputs.length;check(R===50,"DEV reader count");
 const wrong=[],rotation={},offers=range(N).map(()=>Array(N).fill(0)),actual=range(N).map(()=>Array(N).fill(0)),coverage=Array(N).fill(0),readerCoverage=[];
 let total=0,valid=0,correct=0,empty=0,illegal=0,practice=0,other=0,zero=0;
 for(let k=0;k<R;k++){let r=schema(inputs[k],g);readerCoverage.push({reader:k,n:r.trials.length,targets:r.targets,empty:r.empty,illegal:r.illegal});practice+=r.practice;other+=r.other;empty+=r.empty;illegal+=r.illegal;
  for(let x of r.trials){total++;coverage[x.t]++;let iszero=x.rot.every(v=>v===0);zero+=+iszero;for(let a of x.rot)rotation[a]=(rotation[a]||0)+1;if(x.j<0)continue;valid++;
   if(x.j===x.t){correct++;continue}let rivals=x.opts.filter(v=>v!==x.t);actual[x.t][x.j]++;for(let j of rivals)offers[x.t][j]++;
   wrong.push({...x,rivals,reader:k,zero:iszero});
  }
 }
 check(total===valid+empty+illegal&&valid===correct+wrong.length&&wrong.length>0,"trial totals");
 function rankLower(a,x){let l=a.filter(v=>v<x).length,e=a.filter(v=>v===x).length;check(e>0,"rank");return l+(e-1)/2}
 function evalModel(mat,subset,matrices=true){
  let O=range(N).map(()=>Array(N).fill(0)),P=range(N).map(()=>Array(N).fill(0)),A=range(N).map(()=>Array(N).fill(0)),per=range(N).map(()=>[0,0,0]),reader=range(R).map(()=>[0,0,0]),top1=0,top2=0;
  for(let x of subset){
   let d=x.rivals.map(j=>mat?mat[x.t][j]:0),a=x.rivals.indexOf(x.j),dr=rankLower(d,d[a]),rk=1-dr/4;
   let w=d.map(v=>Math.exp(-rankLower(d,v))),q=w.map(v=>v/sum(w)),loss=-Math.log(q[a]),l=d.filter(v=>v<d[a]).length,t=d.filter(v=>v===d[a]).length;
   top1+=Math.max(0,Math.min(1,(1-l)/t));top2+=Math.max(0,Math.min(1,(2-l)/t));
   per[x.t][0]++;per[x.t][1]+=rk;per[x.t][2]+=loss;reader[x.reader][0]++;reader[x.reader][1]+=rk;reader[x.reader][2]+=loss;
   O[x.t][x.j]++;x.rivals.forEach((j,i)=>{P[x.t][j]+=q[i];A[x.t][j]++});
  }
  let n=subset.length;if(!n)return {n:0,status:"untested"};
  let t=range(N).filter(i=>per[i][0]),rows=t.map(i=>{
   let count=per[i][0],rivals=range(N).filter(j=>A[i][j]>0),highest=Math.max(...O[i]),tops=rivals.filter(j=>O[i][j]===highest),pred=rivals.map(j=>P[i][j]);
   let tailRank=rivals.length>1?mean(tops.map(j=>rankLower(pred,P[i][j])/(rivals.length-1))):null;
   return {target:i,wrong:count,rank:per[i][1]/count,nll:per[i][2]/count,offered_rivals:rivals.length,top_rivals:tops,top_count:highest,top_pred:tops.map(j=>P[i][j]),tail_rank:tailRank,row_L1:sum(O[i].map((x,j)=>Math.abs(x-P[i][j])))/count};
  });
  let ranked=rows.filter(x=>x.tail_rank!==null);
  let res={n,wrong_rank:sum(per.map(x=>x[1]))/n,wrong_nll:sum(per.map(x=>x[2]))/n,top1:top1/n,top2:top2/n,macro_rank:mean(rows.map(x=>x.rank)),worst_target_rank:Math.min(...rows.map(x=>x.rank)),targets_with_errors:rows.length,represented_pairs:sum(O.map(r=>r.filter(x=>x>0).length)),offered_pairs:sum(A.map(r=>r.filter(x=>x>0).length)),macro_tail_rank:ranked.length?mean(ranked.map(x=>x.tail_rank)):null,row_balanced_L1:mean(rows.map(x=>x.row_L1)),reader,rows};
  if(matrices){res.observed=O;res.predicted=P;res.offered=A}return res;
 }
 for(let name of modelNames){results[name]=evalModel(models[name],wrong);results[name].zero_rotation=evalModel(models[name],wrong.filter(x=>x.zero),false)}
 let rng=16001;function rand(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
 let boots=range(2000).map(()=>range(R).map(()=>Math.floor(rand()*R)));
 const quant=a=>{a.sort((x,y)=>x-y);return [.025,.5,.975].map(p=>a[Math.floor((a.length-1)*p)])};
 for(let name of modelNames){
  let m=results[name];m.bootstrap={};
  for(let base of ["uniform","pixel64"]){
   let b=results[base],diff=m.reader.map((r,i)=>[r[0],r[1]-b.reader[i][1],r[2]-b.reader[i][2]]);
   check(diff.every((x,i)=>x[0]===b.reader[i][0]),"bootstrap paired reader");
   let v=boots.map(s=>range(3).map(j=>sum(s.map(i=>diff[i][j])))).filter(x=>x[0]);m.bootstrap[base]={rank_delta:quant(v.map(x=>x[1]/x[0])),nll_delta:quant(v.map(x=>x[2]/x[0]))};
  }
 }
 for(let m of Object.values(results)){delete m.reader;if(m.zero_rotation.reader)delete m.zero_rotation.reader;}
 return {readers:R,total,valid,correct,wrong:wrong.length,empty,illegal,practice,other,zero_rotation_trials:zero,rotation_histogram:rotation,coverage,readerCoverage,labels:g.labels,paths:g.paths,cost:g.cost,results};
}
return {check,csv,sha1,blob,geom,rdm,symbolic,schema,score};
