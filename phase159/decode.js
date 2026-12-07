/* Exact, narrow XZ/LZMA2 -> TAR -> NPZ/NPY reader for the frozen Phase158 archive.
 * No external dependencies. Reject unrecognized layout; CRC64 and per-ZIP-entry CRC32 checked.
 * Node replay can extract the same archive with tar and numpy independently. */
function check(x,msg){if(!x)throw Error(msg)}
function b64(s){const a="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let b=[],v=0,n=0;for(const c of s){let q=a.indexOf(c);if(q<0){check(/\s|=/.test(c),"base64");continue}v=(v<<6)|q;n+=6;if(n>=8){n-=8;b.push((v>>>n)&255)}}return Uint8Array.from(b)}
function ascii(a){let s="";for(let i=0;i<a.length;i++)s+=String.fromCharCode(a[i]);return s}
function xzTar(b){
 check(b.length===56984 && ascii(b.slice(1,6))==="7zXZ\0","archive layout");
 let pos=24,out=[],ctrl=b[pos++];check(ctrl===226,"chunk control");
 let size=((ctrl&31)<<16)+(b[pos++]<<8)+b[pos++]+1,packed=(b[pos++]<<8)+b[pos++]+1,prop=b[pos++],end=pos+packed;
 let lc=prop%9,lp=Math.floor(prop/9)%5,pb=Math.floor(prop/45),mask=(1<<pb)-1;
 const probs=n=>new Uint16Array(n).fill(1024);
 let match=probs(192),rep=probs(12),g0=probs(12),g1=probs(12),g2=probs(12),short=probs(192),slot=probs(256),dist=probs(114),align=probs(16),lit=probs(768<<(lc+lp));
 function lenModel(){return {choice:probs(2),low:probs(128),mid:probs(128),high:probs(256)}}
 let lm=lenModel(),rm=lenModel(),range=0xffffffff,code=0;
 check(b[pos++]===0,"range marker");for(let j=0;j<4;j++)code=((code<<8)|b[pos++])>>>0;
 function norm(){if(range<0x1000000){check(pos<end,"range end");range=(range<<8)>>>0;code=((code<<8)|b[pos++])>>>0}}
 function bit(p,i){check(i>=0&&i<p.length,"prob index");let pr=p[i],bound=(range>>>11)*pr,x;if(code<bound){range=bound;p[i]=pr+((2048-pr)>>>5);x=0}else{range=(range-bound)>>>0;code=(code-bound)>>>0;p[i]=pr-(pr>>>5);x=1}norm();return x}
 function tree(p,k,off=0){let a=1;for(let j=0;j<k;j++)a=(a<<1)|bit(p,off+a);return a-(1<<k)}
 function rev(p,k,off=0){let a=1,s=0;for(let j=0;j<k;j++){let x=bit(p,off+a);a=(a<<1)|x;s|=x<<j}return s}
 function direct(k){let a=0;for(let j=0;j<k;j++){range>>>=1;let x=code>=range?1:0;if(x)code=(code-range)>>>0;a=a*2+x;norm()}return a}
 function len(m,ps){return bit(m.choice,0)===0?tree(m.low,3,ps*8):bit(m.choice,1)===0?8+tree(m.mid,3,ps*8):16+tree(m.high,8)}
 let state=0,r0=0,r1=0,r2=0,r3=0;
 function copy(k){check(r0<out.length&&out.length+k<=size,"LZ distance");for(let j=0;j<k;j++)out.push(out[out.length-r0-1])}
 while(out.length<size){
  let ps=out.length&mask;
  if(!bit(match,state*16+ps)){
   let prev=out.length?out[out.length-1]:0,off=768*((out.length&((1<<lp)-1))*(1<<lc)+(prev>>>(8-lc))),s=1;
   if(state>=7){let mb=out[out.length-r0-1];check(mb!==undefined,"literal");while(s<256){let m=(mb>>>7)&1;mb=(mb<<1)&255;let x=bit(lit,off+((1+m)<<8)+s);s=(s<<1)|x;if(x!==m)break}}
   while(s<256)s=(s<<1)|bit(lit,off+s);
   out.push(s-256);state=state<4?0:state<10?state-3:state-6;
  }else if(bit(rep,state)){
   if(!bit(g0,state)){
    if(!bit(short,state*16+ps)){state=state<7?9:11;copy(1);continue}
   }else{
    let d;if(!bit(g1,state))d=r1;else {if(!bit(g2,state))d=r2;else{d=r3;r3=r2}r2=r1}r1=r0;r0=d
   }
   let k=len(rm,ps)+2;state=state<7?8:11;copy(k);
  }else{
   r3=r2;r2=r1;r1=r0;let k=len(lm,ps)+2;state=state<7?7:10;let s=tree(slot,6,Math.min(k-2,3)*64);
   if(s<4)r0=s;else{let nb=(s>>>1)-1;r0=(2+(s&1))*2**nb;if(s<14)r0+=rev(dist,nb,r0-s-1);else r0+=direct(nb-4)*16+rev(align,4)}
   copy(k)
  }
 }
 check(out.length===size&&b[end]===0,"xz size");
 let crc=0xffffffffffffffffn;for(let x of out){crc^=BigInt(x);for(let j=0;j<8;j++)crc=(crc>>1n)^((crc&1n)?0xc96c5795d7870f42n:0n)}crc^=0xffffffffffffffffn;
 let crcPos=12+Math.ceil((end+1-12)/4)*4,expected=0n;for(let j=7;j>=0;j--)expected=(expected<<8n)|BigInt(b[crcPos+j]);check(crc===expected&&crc===0x6957f2b811655033n,"xz CRC64");
 const entries={};let at=0;while(at+512<=out.length){let h=out.slice(at,at+512),name=ascii(h.slice(0,100)).split("\0")[0];if(!name)break;let z=parseInt(ascii(h.slice(124,136)).split("\0")[0].trim(),8);check(Number.isInteger(z)&&z>=0&&at+512+z<=out.length,"tar entry");entries[name]=Uint8Array.from(out.slice(at+512,at+512+z));at+=512+Math.ceil(z/512)*512}
 return entries;
}
function inflate(b,expected){
 let pos=0,acc=0,nb=0,out=new Uint8Array(expected),at=0;
 function bits(n){while(nb<n){check(pos<b.length,"deflate EOF");acc|=b[pos++]<<nb;nb+=8}let v=acc&((1<<n)-1);acc>>>=n;nb-=n;return v}
 function huff(ls){
  let counts=Array(16).fill(0),next=Array(16).fill(0),tables=Array.from({length:16},()=>new Map());for(let l of ls){check(l>=0&&l<=15,"code length");if(l)counts[l]++}
  let c=0;for(let l=1;l<=15;l++){c=(c+counts[l-1])<<1;next[l]=c;check(c+counts[l]<=1<<l,"oversubscribed tree")}
  ls.forEach((l,i)=>{if(l)tables[l].set(next[l]++,i)});
  return ()=>{let v=0;for(let l=1;l<=15;l++){v=v*2+bits(1);if(tables[l].has(v))return tables[l].get(v)}throw Error("invalid Huffman symbol")}
 }
 let fin=0;
 while(!fin){
  fin=bits(1);let type=bits(2);
  if(type===0){acc=0;nb=0;let len=bits(16);check((len^65535)===bits(16),"stored length");check(at+len<=expected,"stored output");for(let j=0;j<len;j++)out[at++]=bits(8);continue}
  let L,D;
  if(type===1){L=huff(Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8));D=huff(Array(32).fill(5))}
  else if(type===2){
   let nl=bits(5)+257,nd=bits(5)+1,nc=bits(4)+4,cl=Array(19).fill(0),order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
   for(let j=0;j<nc;j++)cl[order[j]]=bits(3);
   let read=huff(cl),ls=[];
   while(ls.length<nl+nd){let v=read();if(v<16)ls.push(v);else{let n=v===16?3+bits(2):v===17?3+bits(3):11+bits(7);check(v!==16||ls.length>0,"repeat code");let x=v===16?ls[ls.length-1]:0;while(n--)ls.push(x)}}
   check(ls.length===nl+nd&&ls[256]>0,"dynamic codes");L=huff(ls.slice(0,nl));D=huff(ls.slice(nl));
  }else throw Error("reserved block");
  const LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],LE=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
  while(true){let v=L();if(v<256){check(at<expected,"literal overflow");out[at++]=v;continue}if(v===256)break;check(v<=285,"length code");let k=LB[v-257]+bits(LE[v-257]),d=D();check(d<30,"distance code");let n=d<4?0:(d>>1)-1,off=d<4?d+1:(2+(d&1))*2**n+1+bits(n);check(off<=at&&at+k<=expected,"copy bounds");while(k--){out[at]=out[at-off];at++}}
 }
 check(at===expected,"deflate output length");return out;
}
function crc32(b){let v=0xffffffff;for(let x of b){v^=x;for(let j=0;j<8;j++)v=(v>>>1)^((v&1)?0xedb88320:0)}return (v^0xffffffff)>>>0}
function npz(b){
 let d=new DataView(b.buffer,b.byteOffset,b.byteLength),e=b.length-22;
 check(d.getUint32(e,true)===0x06054b50&&d.getUint16(e+20,true)===0,"zip end");let n=d.getUint16(e+10,true),p=d.getUint32(e+16,true),result={};
 for(let j=0;j<n;j++){check(d.getUint32(p,true)===0x02014b50,"central directory");let crc=d.getUint32(p+16,true),c=d.getUint32(p+20,true),u=d.getUint32(p+24,true),nl=d.getUint16(p+28,true),xl=d.getUint16(p+30,true),cl=d.getUint16(p+32,true),q=d.getUint32(p+42,true),name=ascii(b.slice(p+46,p+46+nl));
 check(d.getUint32(q,true)===0x04034b50&&d.getUint16(q+8,true)===8,"zip local deflate");let start=q+30+d.getUint16(q+26,true)+d.getUint16(q+28,true),raw=inflate(b.slice(start,start+c),u);check(crc32(raw)===crc,"zip CRC "+name);result[name]=npy(raw);p+=46+nl+xl+cl}
 check(p===e,"central length");return result;
}
function npy(b){let d=new DataView(b.buffer,b.byteOffset,b.byteLength);check(b[0]===147&&ascii(b.slice(1,6))==="NUMPY"&&b[6]===1,"NPY v1");let n=d.getUint16(8,true),h=ascii(b.slice(10,10+n));let f=h.includes("'fortran_order': True");check(f||h.includes("'fortran_order': False"),"array order");
 let dtype=h.match(/'descr': '([^']+)'/)[1],shape=h.match(/'shape': \(([^)]+)\)/)[1].split(",").map(s=>s.trim()).filter(Boolean).map(Number),count=shape.reduce((a,b)=>a*b,1),p=10+n;
 let size=dtype==="<f8"||dtype==="<i8"?8:dtype==="|b1"?1:0;check(size&&p+count*size===b.length,"dtype/size "+dtype);
 let values=Array.from({length:count},(_,i)=>dtype==="<f8"?d.getFloat64(p+i*8,true):dtype==="<i8"?Number(d.getBigInt64(p+i*8,true)):b[p+i]);if(f){check(shape.length===2,"Fortran rank");let [m,n]=shape;return {shape,dtype,values:values.map((_,i)=>values[(i%n)*m+Math.floor(i/n)])}}return {shape,values,dtype};
}
return {check,b64,xzTar,inflate,npz,crc32};
