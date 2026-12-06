import sys,json,copy,argparse,math
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter,distance_transform_edt,convolve
from skimage.morphology import skeletonize
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
import cairocffi as cairo
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase91'))
import synth as S
A,P=15.,29.;CH=S.CH
oldgeometry=S.geometry

def geometry(g):
    p=np.array(g['points']);adj=[[] for _ in p]
    for i,j,k in g['edges']:adj[i].append(j);adj[j].append(i)
    tang={i:p[adj[i][1]]-p[adj[i][0]] for i in g.get('smooth',[]) if len(adj[i])==2}
    out=[]
    for i,j,k in g['edges']:
        a,b=p[i],p[j];d=b-a;L=np.linalg.norm(d);u=d/max(L,1e-8)
        def t(k):
            v=tang.get(k,u);v=v/max(np.linalg.norm(v),1e-8);return v if v@u>=0 else -v
        out.append(np.array([a,a+t(i)*L/3,b-t(j)*L/3,b]) if i in tang or j in tang else S.curve(a,b,k))
    return out
S.geometry=geometry

def face(g):
    adj=[[] for _ in g['points']]
    for i,j,k in g['edges']:adj[i].append(j);adj[j].append(i)
    def dfs(path):
        for j in adj[path[-1]]:
            if j==path[0] and len(path)>=3:return path
            if j not in path:
                q=dfs(path+[j]);
                if q:return q
    for i in range(len(adj)):
        q=dfs([i]);
        if q:return q
    return []

def region(g):
    cy=face(g) if g.get('filled') else [];lookup={(i,j):q for (i,j,k),q in zip(g['edges'],geometry(g))};return [lookup[(i,j)] if (i,j) in lookup else lookup[(j,i)][::-1] for i,j in zip(cy,cy[1:]+cy[:1])]

def raster(g,A=15.,scale=2):
    w,h=round(A*scale),round(P*scale);s=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(s);c.scale(scale,scale);c.set_source_rgba(1,1,1,1);c.set_line_width(g.get('width',2.));c.set_line_cap(cairo.LINE_CAP_ROUND)
    reg=region(g)
    if reg:
        c.move_to(*reg[0][0]);
        for q in reg:c.curve_to(*q[1:].ravel())
        c.close_path();c.fill()
    for q in geometry(g):c.move_to(*q[0]);c.curve_to(*q[1:].ravel())
    c.stroke();s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(h,s.get_stride())[:,:w].copy().astype(np.float32)/255
S.raster=raster

def valid(g):
    if not g['edges'] or len(g['points'])>11 or len(g['edges'])>12:return False
    if not S.valid(g,A):return False
    reg=region(g)
    if reg and not Polygon(np.concatenate([S.samples(q) for q in reg])).is_valid:return False
    a=raster(g);y,x=np.where(a>.5);return 65<=a.sum()/4<=150 and np.ptp(x)>=12 and np.ptp(y)>=14

def fresh(r):
    # Construct from generic primitives, no call to the old proposal generator.
    p=r.uniform([3.6,6],[11.4,23]);t=r.uniform(0,2*np.pi);d=r.uniform(5,10)*np.array([np.cos(t),np.sin(t)]);g={'points':[p.tolist(),(p+d).tolist()],'edges':[[0,1,0.]],'width':float(r.uniform(2.2,3.4)),'smooth':[],'filled':False}
    if r.random()<.48:
        n=int(r.integers(3,7));t=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi);rad=r.uniform([3.5,3.8],[5.1,6.8]);p=np.array([A/2,r.uniform(9,20)])+rad*np.stack([np.cos(t),np.sin(t)],1);g['points']=p.tolist();g['edges']=[[i,(i+1)%n,0.] for i in range(n)];g['smooth']=list(range(n)) if r.random()<.7 else [];g['filled']=bool(r.random()<.22)
    if not S.valid(g,A):return None
    for _ in range(int(r.integers(1,7))):
        for k in range(8):
            q=rewrite(g,r,op=int(r.choice([0,0,0,1,2,5,9,10,11])));
            if len(q['points'])<=11 and len(q['edges'])<=12 and S.valid(q,A):g=q;break
    p=np.array(g['points']);p+=np.array([A/2,P/2])-(p.min(0)+p.max(0))/2;g['points']=p.tolist();return g

def rewrite(g,r,op=None):
    g=copy.deepcopy(g);p=g['points'];e=g['edges'];n=len(p);deg=np.bincount([v for i,j,k in e for v in (i,j)],minlength=n);ids=np.where((deg>0)&(deg<4))[0];op=int(r.integers(12)) if op is None else op
    if op==0 and len(ids):
        i=int(r.choice(ids));t=r.uniform(0,2*np.pi);p.append((np.array(p[i])+r.uniform(4,9)*np.array([np.cos(t),np.sin(t)])).tolist());e.append([i,n,0.])
    elif op==1 and len(ids)>1:
        i,j=map(int,r.choice(ids,2,replace=False));
        if not any(set((a,b))=={i,j} for a,b,k in e):e.append([i,j,0.])
    elif op==2:
        k=int(r.integers(len(e)));i,j,_=e.pop(k);a,b=np.array(p[i]),np.array(p[j]);d=b-a;p.append(((a+b)/2+r.uniform(-.4,.4)*np.array([-d[1],d[0]])).tolist());e.extend([[i,n,0.],[n,j,0.]]);g['smooth'].append(n)
    elif op==3 and len(e)>1:e.pop(int(r.integers(len(e))))
    elif op==4 and len(ids)>1:
        k=int(r.integers(len(e)));i,j,_=e[k];v=int(r.choice(ids));
        if v!=i and not any({a,b}=={i,v} for a,b,_ in e):e[k]=[i,v,0.]
    elif op==5 and np.any(deg==2):
        i=int(r.choice(np.where(deg==2)[0]));g['smooth']=list(set(g['smooth'])^{i})
    elif op==6:g['filled']=not g['filled']
    elif op==7:g['width']=float(np.clip(g['width']+r.normal(0,.25),2.,3.8))
    elif op==8 and np.any(deg==2):
        i=int(r.choice(np.where(deg==2)[0]));a,b=[j if k==i else k for k,j,_ in e if i in (k,j)];
        if a!=b and not any({k,j}=={a,b} for k,j,_ in e):g['edges']=[q for q in e if i not in q[:2]]+[[a,b,0.]]
    elif op==10:
        a=r.uniform([3,5],[12,24]);t=r.uniform(0,2*np.pi);b=a+r.uniform(4,8)*np.array([np.cos(t),np.sin(t)]);p.extend([a.tolist(),b.tolist()]);e.append([n,n+1,0.])
    elif op==11 and len(ids):
        i=int(r.choice(ids));a=r.uniform(0,2*np.pi);d=r.uniform(4,8)*np.array([np.cos(a),np.sin(a)]);p.append((np.array(p[i])+d).tolist());e.append([i,n,float(r.uniform(-.5,.5))])
    else:
        i=int(r.integers(n));p[i]=(np.array(p[i])+r.normal(0,1.4,2)).tolist()
    used=sorted(set(v for i,j,k in g['edges'] for v in (i,j)));mp={v:i for i,v in enumerate(used)};g['points']=[p[i] for i in used];g['edges']=[[mp[i],mp[j],k] for i,j,k in g['edges']];g['smooth']=[mp[i] for i in g['smooth'] if i in mp];return g

def structural(views):
    masks=[];dts=[];land=[]
    for v in views:
        sk=skeletonize(v>.42);nn=convolve(sk.astype(np.int16),np.ones((3,3),np.int16),mode='constant')-sk
        ends=sk&(nn==1);junction=sk&(nn>=3);holes=~(v>.42);lab,_=label(holes);holes&=lab!=lab[0,0]
        masks.append(sk.ravel()/max(sk.sum(),1));dts.append(distance_transform_edt(~sk).ravel()/10)
        f=np.concatenate([gaussian_filter(x.astype(float),1.6).ravel() for x in (sk,ends,junction,holes)]);land.append(f/max(np.linalg.norm(f),1e-8))
    return np.asarray(masks,np.float32),np.asarray(dts,np.float32),np.asarray(land,np.float32)

def features(a):
    n=S.normalized(a);phys=S.cell(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;core=S.normalized(a*(lab==mass.argmax()));views=np.stack([n,S.transform(n,-18),S.transform(n,18),S.transform(n,0,.83,1.12),S.transform(n,0,1.13,.86),n[:,::-1],n[::-1],n[::-1,::-1],core]);return S.feat(views),S.feat(phys[None])[0],structural(views)

def distances(f,bank):
    if not bank:return np.empty(0)
    v,p,(m,t,l)=f;vs=np.stack([b[0] for b in bank]);ps=np.stack([b[1] for b in bank]);pen=np.array([0,0,0,0,0,.08,.08,.08,.025]);a=(1-v@vs[:,0].T+pen[:,None]).min(0);b=(1-np.einsum('nvd,d->nv',vs,v[0])+pen).min(1)
    ms,ts,ls=(np.stack([b[2][i] for b in bank]) for i in range(3));ch1=.5*(m@ts[:,0].T+t@ms[:,0].T);ch2=.5*(np.einsum('nvd,d->nv',ms,t[0])+np.einsum('nvd,d->nv',ts,m[0]));ch=np.minimum((ch1+pen[:,None]).min(0),(ch2+pen).min(1))
    lm1=(1-l@ls[:,0].T+pen[:,None]).min(0);lm2=(1-np.einsum('nvd,d->nv',ls,l[0])+pen).min(1)
    return np.minimum.reduce([a,b,1-ps@p,1.45*ch,np.minimum(lm1,lm2)*1.4])

def record(g):
    a=raster(g);return a,features(a)

def search(seed,attempts,steps):
    r=np.random.default_rng(seed);g=[];a=[];f=[];trace=[];tested=0;validn=0
    for i in range(36):
        best=None
        for k in range(attempts):
            q=fresh(r);tested+=1
            if q is None or not valid(q):continue
            validn+=1;x,z=record(q);d=distances(z,f);score=float(d.min()) if len(d) else float(x.sum()/400)
            if best is None or score>best[0]:best=(score,q,x,z)
        while best is None:
            q=fresh(r);tested+=1
            if q is not None and valid(q):
                validn+=1;x,z=record(q);d=distances(z,f);best=(float(d.min()) if len(d) else 0,q,x,z)
        score,q,x,z=best;g.append(q);a.append(x);f.append(z);print('construct',i,round(score,4),flush=True)
    D=np.stack([distances(z,f) for z in f]);np.fill_diagonal(D,10);initial=float(D.min());accepted=0
    for step in range(steps):
        i=int(np.argmin(D.min(1))) if step%3!=2 else int(r.choice(np.argsort(D.min(1))[:10]));other=[j for j in range(36) if i!=j];base=float(D[i].min());best=None
        for k in range(12):
            q=fresh(r) if k%5==0 else rewrite(g[i],r);tested+=1
            if q is None or not valid(q):continue
            validn+=1;x,z=record(q);d=distances(z,[f[j] for j in other]);score=float(d.min())
            if score>base+1e-5 and (best is None or score>best[0]):best=(score,q,x,z,d)
        if best:score,g[i],a[i],f[i],d=best;D[i,other]=D[other,i]=d;accepted+=1
        if step%20==0:trace.append([step,float(D.min()),accepted]);print('rewrite',trace[-1],flush=True)
    geometry_trace=[]
    for radius in (1.,.5,.25):
        count=0
        for i in np.argsort(D.min(1)):
            other=[j for j in range(36) if i!=j];base=float(D[i].min());best=None
            for k in range(6):
                q=copy.deepcopy(g[i]);p=np.asarray(q['points']);v=int(r.integers(len(p)));axis=int(r.integers(2));p[v,axis]+=radius*r.choice([-1,1]);q['points']=p.tolist()
                if not valid(q):continue
                x,z=record(q);d=distances(z,[f[j] for j in other]);score=float(d.min())
                if score>base+1e-5 and (best is None or score>best[0]):best=(score,q,x,z,d)
            if best:score,g[i],a[i],f[i],d=best;D[i,other]=D[other,i]=d;count+=1
        geometry_trace.append([radius,float(D.min()),count]);print('geometry',geometry_trace[-1],flush=True)
    return g,np.stack(a),{'seed':seed,'tested':tested,'valid':validn,'initial':initial,'final':float(D.min()),'rewrite_trace':trace,'geometry_trace':geometry_trace,'accepted_rewrites':accepted}

def export(g,out,meta):
    out.mkdir(parents=True,exist_ok=True);mapping={};report=[]
    for c,q in zip(CH,g):
        a=raster(q,A,16);z=S.fit.convert(a,1.3)
        if z is None:raise RuntimeError(c)
        b=S.O.raster(z,a.shape[1],a.shape[0],ss=2);report.append({'id':c,'segments':sum(map(len,z)),'mae':float(np.abs(b-a).mean()),'topology_native':S.fit.topology(a),'topology_cubic':S.fit.topology(b)});mapping[c]=[v.tolist() for v in z]
    (out/'programs.json').write_text(json.dumps({'layout':[A,P],'mapping':dict(zip(CH,g)),'meta':meta},indent=2));(out/'alphabet92.json').write_text(json.dumps({'layout':[A,P],'mapping':mapping},separators=(',',':')));(out/'export.json').write_text(json.dumps(report,indent=2));S.render69.render(out/'alphabet92.json');print('export',max(x['mae'] for x in report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=92001);p.add_argument('--attempts',type=int,default=40);p.add_argument('--steps',type=int,default=80);args=p.parse_args();g,a,meta=search(args.seed,args.attempts,args.steps);out=Path(__file__).parent/str(args.seed);out.mkdir(exist_ok=True);(out/'checkpoint.json').write_text(json.dumps({'g':g,'meta':meta}));export(g,out,meta)
