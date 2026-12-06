"""Single-transform graph registration proposals; never a global absence proof."""
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.spatial import cKDTree
from scipy.optimize import minimize_scalar
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from native_backbone import describe,directed_bounds
from native_invariant import graph as intrinsic
from persistence import prune
from path_registration import parameter,sample,fit,fits,tree_paths,transform_points
from route import arc,compress,compare as route_compare
from registration import describe as canonical,proposals,domain


def shift_closed(q,phase):
    p,t=parameter(q);phase=float(phase%1.)
    if np.linalg.norm(p[0]-p[-1])>1e-10:raise ValueError('open loop')
    z=sample(p,t,[phase])[0];delta=(t[:-1]-phase)%1.;i=np.argsort(delta);inside=p[i[delta[i]>1e-12]]
    return np.vstack((z,inside,z))


def cycle_fits(a,b,n=128):
    p,t=parameter(a);x=sample(p,t,np.arange(n)/n)@np.array([1,1j]);x-=x.mean();out=[]
    for reverse in (False,True):
        q,s=parameter(b[::-1] if reverse else b);base=sample(q,s,np.arange(n)/n)@np.array([1,1j]);base-=base.mean()
        for reflect in (False,True):
            y=base.conj() if reflect else base
            z=abs(np.fft.ifft(np.fft.fft(x)*np.fft.fft(y).conj()));peaks=np.flatnonzero((z>=np.roll(z,1))&(z>=np.roll(z,-1)))
            for k in peaks[np.argsort(-z[peaks],kind='stable')[:4]]:
                phase=-k/n
                def evaluate(u):return fit(p,shift_closed(q,u),False,reflect)
                def loss(u):
                    f=evaluate(u);return float('inf') if f is None else max(f['rms'],f['rms']/f['scale'])
                best=min((phase,minimize_scalar(loss,bounds=(phase-1/n,phase+1/n),method='bounded',options={'xatol':1e-13}).x),key=loss);f=evaluate(best)
                if f is not None:f.update(phase=float(best%1),reverse=reverse);out.append(f)
    return out


def cycles(points,edges):
    adj=[[] for _ in points];parent={};depth={};tree=set();basis=[]
    for i,j in edges:adj[i].append(int(j));adj[j].append(int(i))
    for start in range(len(points)):
        if start in parent:continue
        parent[start]=-1;depth[start]=0;stack=[start]
        while stack:
            u=stack.pop()
            for v in adj[u]:
                if v in parent:continue
                parent[v]=u;depth[v]=depth[u]+1;tree.add(tuple(sorted((u,v))));stack.append(v)
    for u,v in edges:
        if (int(u),int(v)) in tree:continue
        i,j=int(u),int(v);a,b=[i],[j]
        while i!=j:
            if depth[i]>=depth[j]:i=parent[i];a.append(i)
            else:j=parent[j];b.append(j)
        ids=a+b[-2::-1]+[int(u)];basis.append(points[ids])
    return basis


def paths(g):
    x,e=g['points'],g['edges'];i,j=e.T;n=len(x);mat=csr_matrix((np.ones(2*len(e)),(np.r_[i,j],np.r_[j,i])),shape=(n,n));count,labels=connected_components(mat,directed=False);out=[];missing=[]
    for c in range(count):
        ids=np.flatnonzero(labels==c);m=np.full(n,-1,int);m[ids]=np.arange(len(ids));sub=m[e[np.all(labels[e]==c,axis=1)]];z={'points':x[ids],'edges':sub}
        if len(ids)<2:missing.append('point component');continue
        if len(sub)==len(ids)-1:
            p,err=tree_paths(z)
            if p is None:missing.append(err)
            else:out.extend(('open',q) for q in p)
        else:
            loop=cycles(z['points'],z['edges']);loop.sort(key=lambda p:-arc(p)[-1]);out.extend(('cycle',q) for q in loop[:4])
            if len(loop)>4:missing.append('cycle basis truncated')
    return out,missing


def samples(g,step=.0125):
    seg=g['points'][g['edges']];length=np.linalg.norm(seg[:,1]-seg[:,0],axis=1);n=np.maximum(1,np.ceil(length/step).astype(int));idx=np.repeat(np.arange(len(seg)),n);weight=np.repeat(length/n,n);k=np.arange(len(idx))-np.repeat(np.cumsum(n)-n,n);t=(k+.5)/n[idx]
    return seg[idx,0]+(seg[idx,1]-seg[idx,0])*t[:,None],weight/weight.sum()


def descriptor(p):
    c=canonical(p);raw=describe(c.p,.025,extractor=intrinsic)
    if raw['status']!='ok':return {'status':'unavailable','reason':raw['reason']}
    g=prune(raw,.025);p,missing=paths(g);x,w=samples(g) if len(g['edges']) else (np.empty((0,2)),np.empty(0));isolated=np.setdiff1d(np.arange(len(g['points'])),np.unique(g['edges']))
    return {'status':'ok','canonical':c,'raw':raw,'graph':g,'paths':p,'path_missing':missing,'sample':x,'weights':w,'isolated':g['points'][isolated]}


def affine(angle,scale,reflect,ca,cb):
    c,d=np.cos(angle)*scale,np.sin(angle)*scale;mat=np.array([[c,-reflect*d],[d,reflect*c]]);t=ca-mat@cb
    return [c,-reflect*d,d,reflect*c,*t]


def scale_of(m):return float(np.hypot(m[0],m[2]))


def moments(x,w):
    c=w@x;z=x-c;cov=(z*w[:,None]).T@z;r=float(np.sqrt(np.trace(cov)));v=np.linalg.eigh(cov)[1][:,-1];return c,r,float(np.arctan2(v[1],v[0]))


def weighted_fit(x,y,w,reflect):
    w=w/w.sum();z=x@np.array([1,1j]);q=y@np.array([1,1j]);q=q.conj() if reflect else q;mx=w@z;my=w@q;d=z-mx;e=q-my;den=float(w@(abs(e)**2))
    if den<=1e-18:return None
    c=(w@(d*e.conj()))/den
    if abs(c)<1e-9:return None
    tr=mx-c*my;f=-1 if reflect else 1
    return [c.real,-f*c.imag,c.imag,f*c.real,tr.real,tr.imag]


def graph_proposals(a,b):
    x,w,y,v=a['sample'],a['weights'],b['sample'],b['weights']
    if not len(x) or not len(y):return []
    ca,ra,aa=moments(x,w);cb,rb,ab=moments(y,v);out=[]
    for f in (-1,1):
        for angle in np.r_[np.arange(8)*np.pi/4,aa-f*ab,aa-f*ab+np.pi]:out.append(('moments',affine(angle,ra/rb,f,ca,cb)))
    for ta,p in a['paths']:
        for tb,q in b['paths']:
            if ta!=tb:continue
            z=fits(p,q) if ta=='open' else cycle_fits(p,q)
            z.sort(key=lambda v:max(v['rms'],v['rms']/v['scale']))
            out.extend((ta,v['matrix']) for v in z[:2])
    # Exact-native farthest-hull proposals retain complete shape information.
    for angle,s,r,tx,ty in proposals(a['canonical'],b['canonical'],domain(a['canonical'],b['canonical'],.1)):
        c,d=np.cos(angle)*s,np.sin(angle)*s;out.append(('native',[r*c,-d,r*d,c,tx,ty]))
    return out


def score(x,w,y,v,tree,m,details=False):
    z=transform_points(y,m);da,ia=cKDTree(z).query(x);db,ib=tree.query(z);s=scale_of(m);db=db/s
    value=(max(float(np.sqrt(w@(da**2))),float(np.sqrt(v@(db**2)))),max(float(da.max()),float(db.max())))
    return (value,ia,ib) if details else value


def component_ink(a,b):
    pa=list(a.geoms) if a.geom_type=='MultiPolygon' else [a];pb=list(b.geoms) if b.geom_type=='MultiPolygon' else [b]
    return [[{'mass':float(p.area/a.area),'matched':float(p.intersection(b).area/p.area)} for p in pa],[{'mass':float(p.area/b.area),'matched':float(p.intersection(a).area/p.area)} for p in pb]]


def compare(a,b,route=False):
    if a['status']!='ok' or b['status']!='ok':return {'status':'unavailable','a':a.get('reason'),'b':b.get('reason')}
    x,w,y,v=a['sample'],a['weights'],b['sample'],b['weights']
    if not len(x) or not len(y):return {'status':'unavailable','reason':'point-only graph','topology':[a['raw']['topology'],b['raw']['topology']]}
    tree=cKDTree(x);p=graph_proposals(a,b);unique={}
    for kind,m in p:unique.setdefault(tuple(np.round(m,11)),(kind,m))
    ranked=sorted((score(x,w,y,v,tree,m),kind,m) for kind,m in unique.values());original=ranked[0];best=original
    for _,kind,start in ranked[:4]:
        m=start;reflect=np.linalg.det(np.array(m[:4]).reshape(2,2))<0
        for _ in range(12):
            sc,ia,ib=score(x,w,y,v,tree,m,True)
            q=weighted_fit(np.vstack((x,x[ib])),np.vstack((y[ia],y)),np.r_[w,v/scale_of(m)**2],reflect)
            if q is None or not .25<=scale_of(q)<=4:break
            z=score(x,w,y,v,tree,q)
            if z>=sc:break
            m=q
            if (z,kind)<best[:2]:best=z,kind,m
    (rms,maximum),kind,m=best;s=scale_of(m);g=a['graph'];h={'points':transform_points(b['graph']['points'],m),'edges':b['graph']['edges']};pa=a['canonical'].p;pb=A.affine_transform(b['canonical'].p,m);tol=[.025,.05,.10]
    out={'status':'witness','matrix':m,'proposal':kind,'proposal_count':len(unique),'proposal_rms':rms,'proposal_max':maximum,'initial_rms':original[0][0],'scope':'constructive registration; not globally optimal','topology':[a['raw']['topology'],b['raw']['topology']],'support':[directed_bounds(g,h,tol,.00625),directed_bounds(h,g,[t*s for t in tol],.00625*s)],'ink_loss':float(1-pa.intersection(pb).area/max(pa.area,pb.area)),'component_ink':component_ink(pa,pb),'isolated':[a['isolated'].tolist(),transform_points(b['isolated'],m).tolist()],'path_missing':[a['path_missing'],b['path_missing']]}
    if route:out['routes']=route_compare(compress(g['points'],g['edges']),compress(h['points'],h['edges']),.05*min(1.,s),max_states=5000,max_routes=1000,time_limit=.25)
    return out
