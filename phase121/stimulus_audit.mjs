// Audit original VBT stimuli, not synthesis seeds. Inflate is supplied by a pinned,
 // transient Pako 2.1.0 dependency; no downloaded experimental code is executed.
const SIG=[137,80,78,71,13,10,26,10];
const crcTable=Uint32Array.from({length:256},(_,n)=>{
  let c=n;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0);return c>>>0;
});
function crc(b,start,end){
  let c=0xffffffff;for(let i=start;i<end;i++)c=(c>>>8)^crcTable[(c^b[i])&255];
  return (c^0xffffffff)>>>0;
}
function paeth(a,b,c){
  const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);
  return pa<=pb&&pa<=pc?a:pb<=pc?b:c;
}
function decodePng(raw,inflate){
  if(raw.length<45||SIG.some((v,i)=>raw[i]!==v))throw Error('PNG signature');
  const d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
  let width=0,height=0,channels=0,parts=[],end=false,idatBytes=0;
  for(let i=8;i<raw.length;){
    if(i+12>raw.length)throw Error('truncated PNG chunk');
    const n=d.getUint32(i),j=i+12+n;
    if(j>raw.length||crc(raw,i+4,j-4)!==d.getUint32(j-4))throw Error('PNG chunk CRC or size');
    const type=String.fromCharCode(...raw.subarray(i+4,i+8));
    if(type==='IHDR'){
      if(i!==8||n!==13)throw Error('invalid IHDR');
      width=d.getUint32(i+8);height=d.getUint32(i+12);
      const ct=raw[i+17];
      channels=ct===2?3:ct===6?4:0;
      if(!width||!height||width*height>1000000||!channels||raw[i+16]!==8||raw[i+18]||raw[i+19]||raw[i+20])throw Error('unsupported PNG encoding');
    }else if(type==='IDAT'){
      if(!channels)throw Error('missing IHDR');
      parts.push(raw.subarray(i+8,j-4));idatBytes+=n;
    }else if(type==='IEND'){
      if(n!==0||j!==raw.length)throw Error('invalid IEND');end=true;break;
    }else if(type==='tRNS'||/^[A-Z]/.test(type))throw Error('unsupported PNG critical or transparency chunk');
    i=j;
  }
  if(!end||!idatBytes)throw Error('incomplete PNG');
  const input=new Uint8Array(idatBytes);let off=0;
  for(const p of parts){input.set(p,off);off+=p.length;}
  const stride=width*channels,n=(stride+1)*height;
  const f=inflate(input,n);if(f.length!==n)throw Error('PNG scanline size');
  const pixels=new Uint8Array(stride*height);
  for(let y=0;y<height;y++){
    const k=y*(stride+1),filter=f[k];
    if(filter>4)throw Error('invalid PNG filter');
    for(let i=0;i<stride;i++){
      const j=y*stride+i,a=i>=channels?pixels[j-channels]:0,b=y?pixels[j-stride]:0,c=y&&i>=channels?pixels[j-stride-channels]:0;
      pixels[j]=(f[k+1+i]+(filter===0?0:filter===1?a:filter===2?b:filter===3?Math.floor((a+b)/2):paeth(a,b,c)))&255;
    }
  }
  return {width,height,channels,pixels};
}
function monochrome(im){
  const {width:w,height:h,channels:c,pixels:p}=im,ink=new Float64Array(w*h);
  let maxRgbDifference=0,alphaMin=255,alphaMax=0,area=0,sx=0,sy=0,box=[w,h,-1,-1];
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const k=y*w+x,j=k*c,a=c===4?p[j+3]:255,r=p[j],g=p[j+1],b=p[j+2];
    maxRgbDifference=Math.max(maxRgbDifference,Math.max(r,g,b)-Math.min(r,g,b));alphaMin=Math.min(alphaMin,a);alphaMax=Math.max(alphaMax,a);
    const v=(r+g+b)/(3*255)*(a/255);ink[k]=v;area+=v;sx+=v*(x+.5);sy+=v*(y+.5);
    if(v>=.5){box[0]=Math.min(box[0],x);box[1]=Math.min(box[1],y);box[2]=Math.max(box[2],x);box[3]=Math.max(box[3],y);}
  }
  if(!area||box[2]<0)throw Error('empty stimulus');
  return {width:w,height:h,ink,properties:{width:w,height:h,channels:c,maxRgbDifference,alphaMin,alphaMax,ink_area:area,ink_centroid:[sx/area,sy/area],bbox_half_intensity:box}};
}
function pool2(im){
  if(im.width%2||im.height%2)throw Error('odd word dimensions');
  const w=im.width/2,h=im.height/2,ink=new Float64Array(w*h);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=2*y*im.width+2*x;ink[y*w+x]=(im.ink[i]+im.ink[i+1]+im.ink[i+im.width]+im.ink[i+im.width+1])/4;}
  return {width:w,height:h,ink};
}
function bilinear(im,x,y){
  const ix=Math.floor(x),iy=Math.floor(y),dx=x-ix,dy=y-iy;
  let v=0;
  for(let j=0;j<2;j++)for(let i=0;i<2;i++){
    const xx=ix+i,yy=iy+j;
    if(xx>=0&&xx<im.width&&yy>=0&&yy<im.height)v+=im.ink[yy*im.width+xx]*(i?dx:1-dx)*(j?dy:1-dy);
  }
  return v;
}
// Layout reconstruction: one scale, pitch, common x/y offsets for a whole word.
function wordLoss(word,wordIm,letters,v){
  const [scale,pitch,dx,dy]=v,w=wordIm.width,h=wordIm.height;
  if(scale<.65||scale>1.4||pitch<40||pitch>105||Math.abs(dx)>20||Math.abs(dy)>20||pitch<scale*50)return Infinity;
  let loss=wordIm.energy;
  for(let i=0;i<word.length;i++){
    const im=letters[word[i]];if(!im)throw Error('missing letter mapping');
    const cx=w/2+(i-(word.length-1)/2)*pitch+dx,cy=h/2+dy;
    const ox=cx-im.width*scale/2,oy=cy-im.height*scale/2;
    for(let y=Math.max(0,Math.floor(oy)-1);y<Math.min(h,Math.ceil(oy+im.height*scale)+1);y++)
      for(let x=Math.max(0,Math.floor(ox)-1);x<Math.min(w,Math.ceil(ox+im.width*scale)+1);x++){
        const a=bilinear(im,(x+.5-ox)/scale-.5,(y+.5-oy)/scale-.5);
        loss+=a*a-2*a*wordIm.ink[y*w+x];
      }
  }
  return Math.max(0,loss/wordIm.energy);
}
function fitLayout(word,im,letters){
  const wordIm=pool2(im);wordIm.energy=wordIm.ink.reduce((a,b)=>a+b*b,0);
  let best=[1,70,0,0],score=wordLoss(word,wordIm,letters,best);
  for(const s of [.8,.9,1,1.1,1.2])for(const p of [50,60,70,80,90])for(const x of [-6,0,6])for(const y of [-5,0,5]){
    const v=[s,p,x,y],a=wordLoss(word,wordIm,letters,v);
    if(a<score){best=v;score=a;}
  }
  for(const steps of [[.05,3,2,2],[.02,1,.5,.5],[.005,.25,.125,.125]]){
    for(let k=0;k<12;k++){
      let improved=false;
      for(let j=0;j<4;j++)for(const sign of [-1,1]){
        const v=best.slice();v[j]+=steps[j]*sign;const a=wordLoss(word,wordIm,letters,v);
        if(a<score){best=v;score=a;improved=true;}
      }
      if(!improved)break;
    }
  }
  return {parameters:best,relative_squared_error:score};
}
function evaluateLayout(word,im,letters,params){
  const wordIm=pool2(im);wordIm.energy=wordIm.ink.reduce((a,b)=>a+b*b,0);
  return wordLoss(word,wordIm,letters,params);
}
function selftest(inflate){
  const tests=[
    ['iVBORw0KGgoAAAANSUhEUgAAAAcAAAAFCAIAAAAG+GGPAAAAG0lEQVR4nGNkYGBQ5RZEQyyc2rKc3IJoiHJRAG7MBlTfYF1NAAAAAElFTkSuQmCC',3],
    ['iVBORw0KGgoAAAANSUhEUgAAAAcAAAAFCAYAAACJmvbYAAAAIUlEQVR4nGNkYGBgUOUWFMeGWTi1ZTU5uQXFsWHaSGoCAMzaCbwSRsq/AAAAAElFTkSuQmCC',4]
  ];
  for(const [encoded,c] of tests){
    const raw=Uint8Array.fromBase64(encoded),im=decodePng(raw,inflate);
    if(im.width!==7||im.height!==5||im.channels!==c)throw Error('Pillow fixture dimensions');
    for(let y=0;y<5;y++)for(let x=0;x<7;x++){
      const p=[(x*37+y*9)%256,(x*11+y*43)%256,(x*17+y*29)%256,(x*23+y*41)%256];
      for(let j=0;j<c;j++)if(im.pixels[(y*7+x)*c+j]!==p[j])throw Error('Pillow fixture pixel mismatch');
    }
    raw[20]^=1;let refused=false;try{decodePng(raw,inflate);}catch(e){refused=true;}if(!refused)throw Error('CRC error undetected');
  }
  return {pillow_rgb_pixels:105,pillow_rgba_pixels:140,all_exact:true,crc_rejection:true};
}
export {decodePng,monochrome,fitLayout,evaluateLayout,selftest};
