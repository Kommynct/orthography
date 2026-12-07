"""Mass-conserving signed medial-region relationships; engineering stress only."""
from pathlib import Path
import sys, json, itertools
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from scipy.ndimage import distance_transform_edt, label
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
from skimage.morphology import skeletonize, medial_axis
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase133'))
from events import moments, whiten
sys.path.insert(0,str(ROOT/'phase132'))
from observer import Canvas, parts, SetObserver, summarize, sequence, group_masks

# Finite quadrature over relation values, shared mass measure across every sign.
DB=np.linspace(0,4.5,9); PB=np.linspace(0,5.,9); RB=np.linspace(0,1.5,7)

def bins(x,center):
    t=np.clip((x-center[0])/(center[1]-center[0]),0,len(center)-1)
    i=t.astype(int); f=t-i
    a=np.zeros((len(t),len(center)),np.float32);z=np.arange(len(t))
    a[z,i]=1-f;a[z,np.minimum(i+1,len(center)-1)]+=f
    return a

def support(g,rad):
    if g.is_empty:return g
    holes=[Polygon(r) for p in parts(g) for r in p.interiors]
    # Only actual holes and locally closable gaps; no entire hull background.
    q=g.buffer(rad,quad_segs=8).buffer(-rad,quad_segs=8).difference(g)
    a=S.union_all([q,*holes]).difference(g)
    return S.union_all(parts(a)) if parts(a) else Polygon()

def graph(mask,coverage,scale,exact_axis=False):
    if not mask.any():return (np.empty((0,2)),np.empty(0),np.empty(0),np.empty((0,0)),np.empty((0,0)),0.)
    lab,n=label(mask,structure=np.ones((3,3),int));edt=distance_transform_edt(np.pad(mask,1))[1:-1,1:-1]/scale
    # The thinning path is used only as a fast quadrature; independent checks
    # use the radius-ordered medial-axis implementation.
    axis=medial_axis(mask,rng=135) if exact_axis else skeletonize(mask)
    for j in range(1,n+1):
        if not (axis&(lab==j)).any():
            i=np.argmax(np.where(lab==j,edt,-1));axis.flat[i]=True
    nodes=np.argwhere(axis);N=len(nodes);idx=np.full(mask.shape,-1,int);idx[tuple(nodes.T)]=np.arange(N)
    w=np.zeros(N)
    for j in range(1,n+1):
        inside=lab==j;sk=axis&inside
        _,near=distance_transform_edt(~sk,return_indices=True)
        ids=idx[tuple(near[:,inside])];assert (ids>=0).all()
        w+=np.bincount(ids,weights=coverage[inside]/scale**2,minlength=N)
    assert np.isclose(w.sum(),coverage[mask].sum()/scale**2,atol=1e-9)
    radii=edt[tuple(nodes.T)];ii=[];jj=[];length=[];cost=[]
    for dy,dx in [(1,0),(0,1),(1,1),(1,-1)]:
        t=nodes+np.array([dy,dx]);valid=((t>=0)&(t<np.array(mask.shape))).all(1);i=np.flatnonzero(valid);j=idx[tuple(t[valid].T)];good=j>=0;i=i[good];j=j[good]
        ell=np.hypot(dy,dx)/scale;ii.extend(i);jj.extend(j);length.extend([ell]*len(i));cost.extend(ell/(.25+np.minimum(radii[i],radii[j])))
    M=csr_matrix((length,(ii,jj)),shape=(N,N));C=csr_matrix((cost,(ii,jj)),shape=(N,N));G=shortest_path(M,directed=False);P=shortest_path(C,directed=False)
    # A missing numerical connection inside a true pixel component is a bug.
    same=lab[tuple(nodes.T)];assert np.array_equal(np.isfinite(G),same[:,None]==same[None,:])
    return (nodes[:,::-1]/scale+.5/scale,w,radii,G,P,float(w.sum()))

def relation(g,c,ref=None,exact_axis=False,details=False):
    if g.is_empty:return np.zeros(3*len(DB)*len(PB)*len(RB),np.float32),{'ink':0.,'gap':0.,'nodes':0,'missing':0.}
    A,mu,cov=moments(g if ref is None else ref);R=np.sqrt(np.trace(cov))
    if R<1e-6:raise ValueError('degenerate region')
    gap=support(g,.43*R).intersection(c.domain)
    x=c.raster(g);y=c.raster(gap);a=graph(x>.5,x,c.scale,exact_axis);b=graph(y>.5,y,c.scale,exact_axis)
    total=a[-1]+b[-1];out=[]
    if total<=0:return np.zeros(3*len(DB)*len(PB)*len(RB),np.float32),{'ink':0.,'gap':0.,'nodes':0,'missing':float(g.area+gap.area)}
    for ia,ib in ((0,0),(0,1),(1,1)):
        u,v=(a,b)[ia],(a,b)[ib];p,w,r,G,P,_=u;q,z,s,_,_,_=v
        if not len(p) or not len(q):out.append(np.zeros((len(DB),len(PB),len(RB)),np.float32));continue
        d=cdist(p,q)/R
        if ia==ib:
            # Interior path detour and clearance-weighted path; the latter
            # exposes thin connections without counting branches or components.
            det=np.maximum(0,G/R-d)+.20*np.maximum(0,P-d*R/(.25+R))
            det=np.nan_to_num(det,posinf=PB[-1]);det=np.minimum(det,PB[-1])
        else:det=np.zeros_like(d)
        rad=(r[:,None]+s[None,:])/(2*R);weight=(w[:,None]*z[None,:]/total**2)*(2 if ia!=ib else 1)
        D=bins(d.ravel(),DB);P0=bins(det.ravel(),PB);B=bins(rad.ravel(),RB)
        # Avoid independent histogram normalization: every pair contributes its
        # physical support product to one joint distribution over sign/relations.
        hist=np.einsum('ni,nj,nk,n->ijk',D,P0,B,weight.ravel().astype(np.float32),optimize=True)
        out.append(hist)
    f=np.concatenate([h.ravel() for h in out]);assert abs(float(f.sum())-1)<2e-5
    return f,{'ink':a[-1],'gap':b[-1],'nodes':len(a[0])+len(b[0]),'missing':float(g.area+gap.area-total)}

class Observer:
    def __init__(self,w=14,scale=2,exact_axis=False,variants=True):
        self.c=Canvas(w,scale=scale);self.exact=exact_axis;self.variants=variants;self.cache={}
    def desc(self,g):
        k=S.to_wkb(g)
        if k not in self.cache:
            q,info=relation(g,self.c,exact_axis=self.exact);xs=[q];names=['intact']
            if not g.is_empty and self.variants:
                for rad in (-.35,.35):
                    p=g.buffer(rad,quad_segs=12).intersection(self.c.domain)
                    xs.append(relation(p,self.c,g,self.exact)[0]);names.append(str(rad))
                # Hypothetical weak-part removal at actual erosion cores and
                # exact disconnected components, not largest-only selection.
                for p in parts(g):
                    if len(parts(g))>1 and p.area<.35*g.area:
                        xs.append(relation(g.difference(p),self.c,g,self.exact)[0]);names.append('part_loss')
            self.cache[k]=(np.asarray(xs),info,names)
        return self.cache[k]
    def matrix(self,gs):
        a=[self.desc(g) for g in gs];t=np.stack([x[0][0] for x in a]);m=[]
        for i,(q,_,_) in enumerate(a):
            # Total variation of mass-conserving relation evidence. Same
            # intact reference for all variants; no re-whitening tiny residue.
            d=cdist(q,t,metric='cityblock')*.5;v=np.min(d-d[:,i,None],axis=0);v[i]=np.inf;m.append(v)
        return np.array(m)
    def summary(self,gs):
        m=self.matrix(gs);v=m.min(1);return {'worst':float(v.min()),'wrong':int((v<=0).sum()),'median':float(np.median(v)),'pair':list(map(int,np.unravel_index(m.argmin(),m.shape))),'rows':v.tolist(),'mass': [self.desc(g)[1] for g in gs]}

if __name__=='__main__':
    from controls import fixture,frozen,font
    from shapely.affinity import translate,affine_transform
    c=Canvas();gs,moved,weak=fixture(c);root=ROOT
    def read(p):return [S.from_geojson(g) for g in json.loads(p.read_text())['regions']]
    sets={'coherent':gs,'moved':moved,'weak':weak,'square_disk':[S.box(3,8,11,16),S.Point(7,12).buffer(5)],'ring_crescent':[gs[1],gs[3]],'prior132':read(root/'phase132/restored_curve/design.json'),'prior133':read(root/'phase133/design/after_edit1.json'),'prior129':frozen(129),'font':font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')}
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
    for s,exact in [(2,False),(4,True)]:
        obs=Observer(scale=s,exact_axis=exact)
        for name,g in sets.items():
            r=obs.summary(g);(out/f'{name}_{s}.json').write_text(json.dumps(r,indent=2)+'\n');print(s,name,r['worst'],r['wrong'],r['median'],r['pair'],flush=True)
