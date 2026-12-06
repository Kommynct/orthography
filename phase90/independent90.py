import sys,json,math
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt,label
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize
from solve90 import CH,P
import outline58 as O

def stroke(a,layout):
    A,p=layout;h,w=a.shape[-2:];dy=p/h;dx=A/w;parts=[];pts=[];allw=[]
    for c,z in zip(CH,a):
        b=z>.5;sk=skeletonize(b);l,n=label(b);area=np.bincount(l.ravel());area[0]=0;v=2*distance_transform_edt(b,sampling=(dy,dx))[sk];allw.extend(v.tolist());y,x=np.where(sk);xy=np.stack([x*dx,y*dy],1);xy-=xy.mean(0);xy/=np.sqrt(np.mean(np.sum(xy*xy,1))).clip(.01);xy=xy[np.round(np.linspace(0,len(xy)-1,min(96,len(xy)))).astype(int)];pts.append(xy);parts.append({'id':c,'width_q10':float(np.quantile(v,.1)),'width_q50':float(np.median(v)),'width_q90':float(np.quantile(v,.9)),'width_cv':float(np.std(v)/np.mean(v)),'components':int(n),'largest_fraction':float(area.max()/area.sum()),'height':float(np.ptp(np.where(b)[0])*dy),'holes':int(label(~np.pad(b,1))[1]-1)})
    return {'width_q05_q10_q50_q90_q95':np.quantile(allw,[.05,.1,.5,.9,.95]).tolist(),'width_cv_max':max(v['width_cv'] for v in parts),'width_cv_median':float(np.median([v['width_cv'] for v in parts])),'components_total':sum(v['components'] for v in parts),'holes_total':sum(v['holes'] for v in parts),'largest_fraction_min':min(v['largest_fraction'] for v in parts),'height_max':max(v['height'] for v in parts),'per_identity':parts},pts

def chamfer(x,y):
    d=cdist(x,y);return .5*(d.min(1).mean()+d.min(0).mean())
def pair_stress(pts):
    eye=np.eye(2);mats=[eye];flip=[np.diag([-1,1]),np.diag([1,-1]),-eye]
    for a in (-15,15):
        t=math.radians(a);mats.append(np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]]))
    for s in (.8,1.25):mats.append(np.diag([s,1/s]))
    def norm(x):return x/np.sqrt(np.mean(np.sum(x*x,1))).clip(.01)
    views=[[norm(x@m) for m in mats] for x in pts];mirror=[[x@m for m in flip] for x in pts];out=[]
    for i in range(36):
        for j in range(i+1,36):
            direct=chamfer(pts[i],pts[j]);deform=min(min(chamfer(z,pts[j]) for z in views[i]),min(chamfer(z,pts[i]) for z in views[j]));reflect=min(chamfer(z,pts[j]) for z in mirror[i]);out.append({'pair':CH[i]+CH[j],'direct':direct,'deformation':deform,'reflection':reflect})
    return {k:{'min':min(z[k] for z in out),'q05':float(np.quantile([z[k] for z in out],.05)),'closest':sorted(out,key=lambda z:z[k])[:10]} for k in ('direct','deformation','reflection')}
def main(d):
    j=json.loads((d/'alphabet90.json').read_text());A,p=j['layout'];g=[[np.array(c) for c in j['mapping'][k]] for k in CH];raw=np.stack([O.raster(q,round(A*5),round(p*5),ss=4) for q in g]);r={}
    for name,b,layout in [(d.name,raw,[A,p])]+[(n,P.control(n,145),[P.control(n,145).shape[-1]/5,29.]) for n in P.NAMES]:
        a,pts=stroke(b,layout);a['skeleton_pairs']=pair_stress(pts);r[name]=a;print(name, 'stroke',a['width_q05_q10_q50_q90_q95'],a['width_cv_max'],a['width_cv_median'],'components',a['components_total'],'holes',a['holes_total'],'skeleton pairs',[(k,v['min'],v['closest'][0]['pair']) for k,v in a['skeleton_pairs'].items()],flush=True)
    (d/'independent90.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
