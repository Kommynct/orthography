"""Raster-to-filled-cubic fit; no stroke primitives or learned model."""
import json,sys
from pathlib import Path
import numpy as np
from skimage.measure import find_contours, approximate_polygon
from scipy.ndimage import label
from PIL import Image
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'orthography_phase58'))
import outline58 as O

def fit_open(p,tol):
    a,b=p[0],p[-1]
    ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if len(p)<4 or ds[-1]==0:
        return [np.array([a,a+(b-a)/3,a+2*(b-a)/3,b])]
    t=ds/ds[-1];u=1-t
    mat=np.stack([3*u*u*t,3*u*t*t],axis=1)
    ctr=np.linalg.lstsq(mat,p-u[:,None]**3*a-t[:,None]**3*b,rcond=None)[0]
    err=np.linalg.norm(mat@ctr+u[:,None]**3*a+t[:,None]**3*b-p,axis=1)
    k=int(np.argmax(err[1:-1]))+1
    if err[k]<=tol and np.max(np.linalg.norm(ctr-a,axis=1))<=2*ds[-1]:
        return [np.array([a,*ctr,b])]
    return fit_open(p[:k+1],tol)+fit_open(p[k:],tol)

def convert(alpha,tol=.5,cubic=True):
    h,w=alpha.shape;g=[]
    # Padding also allows explicit recognition of boundary-touching contours.
    for p in find_contours(np.pad(alpha,1),.5):
        p=p[:,::-1]-.5
        if len(p)<4:continue
        if not cubic:
            q=approximate_polygon(p,tolerance=tol)[:-1]
            if len(q)<3:continue
            g.append(O.lines(q/np.array([w,h])));continue
        k=int(np.argmax(np.linalg.norm(p-p[0],axis=1)))
        seg=np.array(fit_open(p[:k+1],tol)+fit_open(p[k:],tol))/np.array([w,h])
        g.append(np.stack([seg[:,0],seg[:,1],np.roll(seg[:,2],1,axis=0)],axis=1))
    return g if O.valid(g) else None

def topology(a):
    v=a>.5;return [int(label(v,structure=np.ones((3,3)))[1]),int(label(~np.pad(v,1))[1]-1)]

def main():
    source=json.loads((R.parent/'orthography_phase58'/'birth58.json').read_text())
    rows=[]; examples=[]
    for group,genomes in source.items():
        for i,g in enumerate(genomes[:36]):
            g=[np.array(c) for c in g];a=O.raster(g,144,240,ss=4)
            # Quantized raster input; original geometry is not available to the fitter.
            a=np.uint8(np.round(a*255));png=Image.fromarray(a);a=np.asarray(png).astype(float)/255
            for cubic in (False,True):
                q=convert(a,.5,cubic);d={'group':group,'index':i,'cubic':cubic,'valid':q is not None}
                if q:
                    b=O.raster(q,144,240,ss=4);d.update(mae=float(np.mean(abs(a-b))),segments=sum(map(len,q)),topology_equal=topology(a)==topology(b),native_mae=float(np.mean(abs(O.raster(g,9,15,ss=8)-O.raster(q,9,15,ss=8)))))
                    if cubic and i<3:examples.append((a,b,q,group,i))
                rows.append(d)
    (R/'fit59.json').write_text(json.dumps(rows,indent=2))
    for cubic in (False,True):
        s=[r for r in rows if r['cubic']==cubic];v=[r for r in s if r['valid']];print(cubic,len(v),len(s),{k:float(np.mean([r[k] for r in v])) for k in ('mae','segments','topology_equal','native_mae')})
    for a,b,q,g,i in examples:
        Image.fromarray(np.uint8(np.round(a*255))).save(R/f'{g}_{i}_alpha.png');(R/f'{g}_{i}.svg').write_text(O.svg(q,144,240))
if __name__=='__main__':main()
