"""Replay the exact Python observer parity fixtures from Phase161.
Extract phase153/code.tar.xz at repo root first. Source ZIP is the exact
public Phase160 stimuli.zip; no behavioral files needed.
"""
import argparse, hashlib, io, json, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from phase153.fast_reader import FastReader

def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

def raster(raw):
    p=np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'),dtype=float)
    assert p.shape==(256,256,4)
    d=(255-(.2126*p[:,:,0]+.7152*p[:,:,1]+.0722*p[:,:,2]))*p[:,:,3]/(255*255)
    a=np.zeros((96,96))
    for y,x in zip(*np.nonzero(d)):
        ya,yb=3*y,3*y+3;xa,xb=3*x,3*x+3
        for yy in range(ya//8,(yb-1)//8+1):
            for xx in range(xa//8,(xb-1)//8+1):
                a[yy,xx]+=d[y,x]*max(0,min(yb,8*yy+8)-max(ya,8*yy))*max(0,min(xb,8*xx+8)-max(xa,8*xx))/64
    return a

def fixtures():
    a=np.zeros((6,96,96));rect=lambda i,x0,y0,x1,y1,v=1:a[i,y0:y1,x0:x1].fill(v)
    rect(0,20,18,25,74);rect(0,20,18,70,23)
    rect(1,20,18,25,74);rect(1,20,69,70,74)
    rect(2,20,18,25,74);rect(2,62,20,69,27)
    rect(3,20,18,25,74);rect(3,62,65,69,72)
    rect(4,25,25,70,70);rect(4,30,30,65,65,0)
    rect(5,42,17,48,79);rect(5,17,42,79,48);rect(5,68,17,72,21,.5)
    return a

def evaluate(a,f):
    r=FastReader(4,frozen=f);refs=[r.add(x) for x in a];W=r.condition(refs)
    features=np.stack([r.row(x,refs,W,True) for x in refs])
    counts=[[[[len(q.mass),q.polarity] for q in lev] for _,lev in r.cache[x].levels] for x in refs]
    return features@r.beta,counts

def main():
    ap=argparse.ArgumentParser();ap.add_argument('stimuli_zip',type=Path);a=ap.parse_args()
    manifest=json.loads((ROOT/'phase161/INPUTS.json').read_text())
    for p,h in manifest['verified_sha256'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    f=json.loads((ROOT/'phase153/elasticfit/frozen.json').read_text());assert f==manifest['fit']
    assert blob(a.stimuli_zip.read_bytes())==manifest['zip_blob']
    with zipfile.ZipFile(a.stimuli_zip) as z:
        images=[]
        for p in manifest['parity']['original_pngs']['paths']:
            raw=z.read(p);assert blob(raw)==manifest['image_blobs']['2_shape_LoT/'+p]
            images.append(raster(raw))
    for key,img in [('synthetic',fixtures()),('original_pngs',images)]:
        actual,counts=evaluate(img,f);ref=manifest['parity'][key]
        expected=np.array(ref['python']);connector=np.array(ref['connector'])
        assert counts==ref['level_counts']
        print(json.dumps(dict(fixture=key,python_delta=float(np.max(abs(actual-expected))),connector_delta=float(np.max(abs(actual-connector))),rank_order_disagreements=int(np.count_nonzero(np.sign(actual[:,:,None]-actual[:,None,:])!=np.sign(connector[:,:,None]-connector[:,None,:]))//2),cost=actual.tolist())))
if __name__=='__main__':main()
