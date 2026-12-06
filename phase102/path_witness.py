"""Native path evidence, mass anchored to unblurred graph.
Diagnostic, not a replacement release gate or Bayesian inference."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase97'))
import latent
SCALES=(0.,.6,1.2,2.5)
def describe(a):
    views=[];base=None
    for sigma in SCALES:
        z=gaussian_filter(np.pad(a,12),2*sigma);m=z>.5
        _,g,_=latent.graph(m);total=g.sum()/2
        if base is None:base=total
        f,w=latent.path_features(m)
        anchored=w*min(1.,total/max(base,1e-12))
        views.append((f,w,anchored,float(total),float(z.max())))
    return views
def pair(a,b):
    raw=[];anchored=[];witness=[]
    for i,(x,y) in enumerate(zip(a,b)):
        p,w,u,_,_=x;q,v,t,_,_=y
        if not len(p) or not len(q):raw.append(0.);anchored.append(0.);witness.append(None);continue
        k=np.exp(-.5*(cdist(p,q)/np.sqrt(p.shape[1])/.055)**2)
        old=k*np.sqrt(np.minimum(w[:,None],v[None,:]));new=k*np.sqrt(np.minimum(u[:,None],t[None,:]));ii,jj=np.unravel_index(new.argmax(),new.shape)
        raw.append(float(old.max()));anchored.append(float(new[ii,jj]));witness.append({'scale':SCALES[i],'path_indices':[int(ii),int(jj)],'original_mass':[float(u[ii]),float(t[jj])],'surviving_mass':[float(w[ii]),float(v[jj])],'kernel':float(k[ii,jj])})
    return np.array([max(raw),max(anchored),raw[0],max(anchored[:3])]),witness
def test():
    f=np.zeros((1,55));w=np.ones(1);u=w*.1;empty=(f[:0],w[:0],w[:0],0.,0.)
    a=[empty,empty,empty,(f,w,u,1.,.8)];b=[empty,empty,empty,(f,w,u,1.,.8)]
    r,_=pair(a,b);assert np.allclose(r,[1.,np.sqrt(.1),0.,0.]);a[0]=b[0]=(f,w,w,10.,1.);r,_=pair(a,b);assert np.allclose(r,1.)
if __name__=='__main__':test();print('mass anchor fixture passed')
