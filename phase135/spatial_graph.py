"""Spatially retained, mass-weighted medial clearance and interior-path contexts."""
import sys,json
from pathlib import Path
import numpy as np
import shapely as S
from scipy.spatial.distance import cdist
from scipy.ndimage import gaussian_filter
from medial import ROOT,Canvas,parts,support,graph,moments,bins

DB=np.linspace(0,4,6); PB=np.linspace(0,4,5); RB=np.linspace(0,1.5,4)
class Spatial:
    def __init__(self,w=14,scale=2,radial=10,angles=36,nuisance=True):
        self.c=Canvas(w,scale=scale);self.nr=radial;self.na=angles;self.nuisance=nuisance;self.cache={}
    def field(self,g,ref):
        nr,na=self.nr,self.na;C=2*len(DB)*len(PB)*len(RB)
        out=np.zeros((2,C,nr,na),np.float32)
        if g.is_empty:return out,{'mass':0.,'overflow':0.}
        _,mu,cov=moments(ref);R=np.sqrt(np.trace(cov));c=self.c
        gap=support(g,.43*R).intersection(c.domain);x=c.raster(g);y=c.raster(gap);a=graph(x>.5,x,c.scale);b=graph(y>.5,y,c.scale);total=a[-1]+b[-1]
        if total<=1e-12:return out,{'mass':0.,'overflow':0.}
        overflow=0.
        for i,u in enumerate((a,b)):
            p,w,r,G,P,_=u
            if not len(p):continue
            features=[]
            for j,v in enumerate((a,b)):
                q,z,s,*_=v
                if not len(q):features.append(np.zeros((len(p),C//2),np.float32));continue
                d=cdist(p,q)/R
                if i==j:
                    det=np.maximum(0,G/R-d)+.20*np.maximum(0,P-d*R/(.5+R));det=np.nan_to_num(det,posinf=PB[-1]);det=np.minimum(det,PB[-1])
                else:det=np.zeros_like(d)
                radius=(r[:,None]+s[None,:])/(2*R);dim=(len(p),len(q),-1)
                D=bins(d.ravel(),DB).reshape(dim);T=bins(det.ravel(),PB).reshape(dim);B=bins(radius.ravel(),RB).reshape(dim)
                qf=np.einsum('abk,abl,abm,b->aklm',D,T,B,z.astype(np.float32)/total,optimize=True).reshape(len(p),-1)
                features.append(qf)
            f=np.concatenate(features,axis=1)*(w/total)[:,None];uv=(p-mu)/R;rpos=np.linalg.norm(uv,axis=1);theta=(np.arctan2(uv[:,1],uv[:,0])+2*np.pi)%(2*np.pi);ar=theta*na/(2*np.pi);ai=ar.astype(int)%na;af=ar-np.floor(ar)
            overflow+=float(w[rpos>4.5].sum()/total)
            rr=np.clip(rpos*(nr-1)/4.5,0,nr-1);ri=rr.astype(int);rf=rr-ri
            # Bilinear quadrature, one absolute support measure for all channels.
            for k in range(len(p)):
                for l,wl in ((ri[k],1-rf[k]),(min(ri[k]+1,nr-1),rf[k])):
                    if rpos[k]<.18:
                        out[i,:,l,:]+=f[k,:,None]*wl/na
                    else:
                        for t,wt in ((ai[k],1-af[k]),((ai[k]+1)%na,af[k])):out[i,:,l,t]+=f[k]*wl*wt
        assert np.isclose(out.sum(),1,atol=2e-5)
        # Fixed physical/canonical tolerances; one shared scale, not per-feature normalization.
        out=gaussian_filter(out,(0,0,.22*(nr-1)/4.5,.16*na/(2*np.pi)),mode=('nearest','nearest','constant','wrap'))
        return out,{'mass':float(total),'ink':a[-1],'gap':b[-1],'overflow':overflow}
    def rep(self,g):
        key=S.to_wkb(g)
        if key not in self.cache:
            ts=[0.,-.18,.18] if self.nuisance else [0.];qs=[0.,-.35,.35];ref=g
            def shape(r):return g if not r or g.is_empty else g.buffer(r,quad_segs=12).intersection(self.c.domain)
            t=[];q=[];info=[]
            for r in ts:
                f,d=self.field(shape(r),ref);t.append(f);info.append(d)
            for r in qs:
                f,d=self.field(shape(r),ref);q.append(f);info.append(d)
            if not g.is_empty:
                for p in parts(g):
                    if len(parts(g))>1 and p.area<.35*g.area:
                        f,d=self.field(g.difference(p),ref);q.append(f);info.append(d)
            def fmt(x):
                a=np.asarray(x);norm=np.sum(a*a,axis=(1,2,3,4));f=np.fft.rfft(a,axis=-1).reshape(len(a),-1,self.na//2+1);return f,norm
            self.cache[key]=(fmt(t),fmt(q),info)
        return self.cache[key]
    def dist(self,a,b):
        q,qn=a;t,tn=b
        # Shared alignment for every sign and feature channel. Reflect the
        # angular coordinate of the entire candidate, not individual parts.
        cc=np.einsum('qcf,tcf->qtf',q,np.conj(t),optimize=True)
        cr=np.einsum('qcf,tcf->qtf',q,t,optimize=True)
        v=np.maximum(np.fft.irfft(cc,n=self.na,axis=-1).max(-1),np.fft.irfft(cr,n=self.na,axis=-1).max(-1))
        return np.maximum(qn[:,None]+tn[None]-2*v,0).min(1)*(self.nr*self.na)
    def matrix(self,gs):
        reps=[self.rep(g) for g in gs];m=np.full((len(gs),len(gs)),np.inf)
        for i,(t,q,_) in enumerate(reps):
            own=self.dist(q,t)
            for j,(v,_,_) in enumerate(reps):
                if i!=j:m[i,j]=np.min(self.dist(q,v)-own)
        return m
    def summary(self,gs):
        m=self.matrix(gs);v=m.min(1);return {'worst':float(v.min()),'wrong':int((v<=1e-10).sum()),'median':float(np.median(v)),'rows':v.tolist(),'pair':list(map(int,np.unravel_index(m.argmin(),m.shape))),'overflow':max(d['overflow'] for g in gs for d in self.rep(g)[2])}

if __name__=='__main__':
    from controls import fixture,frozen,font
    c=Canvas();gs,moved,weak=fixture(c)
    def read(p):return [S.from_geojson(g) for g in json.loads(p.read_text())['regions']]
    sets={'coherent':gs,'moved':moved,'weak':weak,'square_disk':[S.box(3,8,11,16),S.Point(7,12).buffer(5)],'ring_crescent':[gs[1],gs[3]],'prior132':read(ROOT/'phase132/restored_curve/design.json'),'prior133':read(ROOT/'phase133/design/after_edit1.json'),'prior129':frozen(129),'font':font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')}
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True);s=int(sys.argv[2]);obs=Spatial(scale=s,radial=10 if s==2 else 15,angles=36 if s==2 else 72)
    for name in sys.argv[3:]:
        g=sets[name];r=obs.summary(g);(out/f'{name}_{s}.json').write_text(json.dumps(r,indent=2)+'\n');print(s,name,r['worst'],r['wrong'],r['median'],r['pair'],flush=True)
