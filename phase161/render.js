// Reuse the frozen, verified PNG decoder, replacing only exact area integration.
// Inputs are the canonical 256px RGBA images. No fill, crop, or normalization.
function renderer(benchmarkSource){
 const old="let pooled=new Float64Array(4096);";
 const start=benchmarkSource.indexOf(old),end=benchmarkSource.indexOf(" return pooled;",start);
 if(start<0||end<0||benchmarkSource.indexOf(old,start+1)>=0)throw Error("unexpected pinned PNG decoder");
 const render=String.raw`let pooled=new Float64Array(96*96);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let i=(y*w+x)*ch,L=type===0||type===4?pix[i]:.2126*pix[i]+.7152*pix[i+1]+.0722*pix[i+2],alpha=type===6?pix[i+3]:type===4?pix[i+1]:255;
  let dark=(255-L)*alpha/(255*255);
  if(dark===0)continue;
  // Source pixels occupy 3x3 integer-area units, output pixels 8x8.
  let ya=3*y,yb=ya+3,xa=3*x,xb=xa+3;
  for(let yy=Math.floor(ya/8);yy<=Math.floor((yb-1)/8);yy++)for(let xx=Math.floor(xa/8);xx<=Math.floor((xb-1)/8);xx++){
   let ov=Math.max(0,Math.min(yb,8*yy+8)-Math.max(ya,8*yy))*Math.max(0,Math.min(xb,8*xx+8)-Math.max(xa,8*xx));
   pooled[yy*96+xx]+=dark*ov/64;
  }
 }
`;
 const src=benchmarkSource.slice(0,start)+render+benchmarkSource.slice(end);
 return Function(src.replace("return {check,csv,sha1,blob,geom,rdm,symbolic,schema,score};","return {check,csv,blob,unzip,png};"))();
}
function render96(benchmarkSource,zip,tree,d){
 let r=renderer(benchmarkSource),im=r.unzip(zip,d),paths=Object.keys(im).sort();
 r.check(paths.length===68&&paths.every(p=>tree.get("2_shape_LoT/"+p)===r.blob(im[p])),"exact individual PNG bytes");
 let images=paths.map(p=>r.png(im[p],d));
 r.check(images.every(a=>a.length===96*96&&a.some(v=>v>0)&&a.every(v=>Number.isFinite(v)&&v>=0&&v<=1+1e-12)),"raster");
 return {images,paths};
}
return {renderer,render96};
