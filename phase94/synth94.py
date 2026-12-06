"""Joint conflict-directed planar graph synthesis, no alphabet seeds."""
import argparse,copy,json,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter,distance_transform_edt,shift
from scipy.spatial import Delaunay,ConvexHull,distance
from scipy.sparse.csgraph import shortest_path
from skimage.morphology import skeletonize
from shapely.geometry import Polygon,LineString,Point
from shapely.errors import GEOSException
from shapely.ops import unary_union
import cairocffi as cairo
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase93'),str(ROOT/'phase92')]
from joint import S,A,P,CH,assign
from export_geometry import convert,check
N=36;I,J=np.triu_indices(N,1);IDX=np.arange(N);TRI=np.triu_indices(13,1)
FLOORS=np.array([.075,.095,.035,.070],np.float32)
CHANNELS=['physical','orientation silhouette','open path chord','dominant silhouette']
def parts(z):
    if z.geom_type=='Polygon':return [z] if not z.is_empty else []
    return list(z.geoms) if z.geom_type=='MultiPolygon' else []
def shape(g):
    p=np.array(g['p']);w=np.array(g['w']);out=[];adj=[[] for _ in p]
    for a,b in sorted({tuple(sorted(e)) for e in g['e']}):adj[a].append(b);adj[b].append(a)
    used=set()
    for a in sorted(range(len(p)),key=lambda i:len(adj[i])==2):
        for b in adj[a]:
            if tuple(sorted((a,b))) in used:continue
            path=[a,b];used.add(tuple(sorted((a,b))))
            while len(adj[path[-1]])==2:
                c=next(x for x in adj[path[-1]] if x!=path[-2]);e=tuple(sorted((path[-1],c)))
                if e in used:break
                used.add(e);path.append(c)
                if c==a:break
            q=p[path];ww=w[path];closed=path[0]==path[-1];pts=[];ws=[];rr=g['round']
            for i in range(len(q)-int(closed)):
                if not closed and i in (0,len(q)-1) or rr<.03:pts.append(q[i]);ws.append(ww[i]);continue
                prev=(i-1)%(len(q)-1) if closed else i-1;nxt=(i+1)%(len(q)-1) if closed else i+1
                u=q[i]+rr*(q[prev]-q[i]);v=q[i]+rr*(q[nxt]-q[i]);t=np.linspace(0,1,7)[:,None];pts.extend((1-t)**2*u+2*t*(1-t)*q[i]+t*t*v);ws.extend([ww[i]]*len(t))
            if closed:pts.append(pts[0]);ws.append(ws[0])
            for i in range(len(pts)-1):
                u,v=pts[i:i+2];d=v-u;L=np.linalg.norm(d)
                if L<1e-7:continue
                n=np.array([-d[1],d[0]])/L;out.append(Polygon([u+n*ws[i],v+n*ws[i+1],v-n*ws[i+1],u-n*ws[i]]))
            for i,(u,wwi) in enumerate(zip(pts,ws)):
                if g['cap'] or closed or 0<i<len(pts)-1 or len(adj[path[0 if i==0 else -1]])>1:out.append(Point(u).buffer(wwi,quad_segs=8))
    for f in g['faces']:
        z=Polygon(p[f['ids']]);rr=f['round']
        if not z.is_valid:return None
        if rr:z=z.buffer(-rr).buffer(rr,quad_segs=12)
        if z.is_empty:return None
        if f['wall']:
            inner=z.buffer(-f['wall'])
            if len(parts(inner))!=1:return None
            z=z.difference(inner)
        out.append(z)
    if not out:return None
    z=unary_union(out);return z if z.is_valid and parts(z) else None

def valid(z):
    if z is None:return False
    x,y,X,Y=z.bounds
    if x<.65 or X>A-.65 or y<2.1 or Y>P-2.1 or not 36<=z.area<=205 or max(X-x,Y-y)<8:return False
    ps=parts(z)
    for i,p in enumerate(ps):
        if p.area<8 or any(p.distance(q)<1.1 for q in ps[:i]):return False
        core=p.buffer(-.5)
        if len(parts(core))!=1 or core.area<.26*p.area:return False
        if p.difference(core.buffer(.5)).area>max(3.2,.055*p.area):return False
        for h in p.interiors:
            q=Polygon(h)
            if q.area<7 or q.buffer(-.65).is_empty:return False
    return True

def raster(z,ss=2):
    s=cairo.ImageSurface(cairo.FORMAT_A8,round(A*ss),round(P*ss));c=cairo.Context(s);c.scale(ss,ss);c.set_source_rgba(1,1,1,1);c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    for p in parts(z):
        for ring in [p.exterior,*p.interiors]:
            v=list(ring.coords);c.move_to(*v[0]);
            for q in v[1:]:c.line_to(*q)
            c.close_path()
    c.fill();s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(round(P*ss),s.get_stride())[:,:round(A*ss)].copy().astype(np.float32)/255

def planar(p):
    if len(p)==2:return [[0,1]]
    try:t=Delaunay(p).simplices
    except Exception:return []
    return sorted({tuple(sorted((int(x),int(y)))) for q in t for x,y in zip(q,np.roll(q,1))})
def fresh(r):
    n=int(r.integers(2,9));theta=np.sort(r.uniform(0,2*np.pi,n));rad=r.uniform(.55,1.25,n)
    p=np.stack([np.cos(theta),np.sin(theta)],1)*rad[:,None] if r.random()<.54 else r.uniform(-1,1,(n,2))
    if n>2 and r.random()<.35:
        ax=int(r.integers(2));p[1,ax]=p[0,ax]
    size=r.uniform([3.4,6.5],[10.4,21.]);p=(p-(p.min(0)+p.max(0))/2)/np.maximum(np.ptp(p,axis=0),.4)*size+np.array([A/2,P/2])+r.uniform([-.7,-1.3],[.7,1.3]);w=.5*r.uniform(.9,2.5,n)+.5*r.uniform(.9,2.4);g={'p':p.tolist(),'w':w.tolist(),'e':[],'faces':[],'round':float(r.choice([0.,0.,r.uniform(.16,.43)])),'cap':int(r.integers(2))}
    es=planar(p)
    if not es:return None
    if n>=3 and r.random()<.5:
        try:ids=ConvexHull(p).vertices.tolist()
        except Exception:return None
        g['faces']=[{'ids':ids,'round':float(r.uniform(0,1.7)),'wall':float(r.uniform(1.25,2.3)) if r.random()<.54 else 0.}]
        if r.random()<.5:g['e']=[list(es[int(i)]) for i in r.choice(len(es),size=min(len(es),int(r.integers(1,4))),replace=False)]
    else:
        m=int(r.integers(max(1,min(n-2,len(es))),min(len(es),n+3)+1));g['e']=[list(es[int(i)]) for i in r.choice(len(es),m,replace=False)]
    return g

def rewrite(g,r,rad,structural):
    if structural and r.random()<.42:return fresh(r)
    q=copy.deepcopy(g);p=np.array(q['p']);n=len(p);k=int(r.integers(n));mode=int(r.integers(12 if structural else 7))
    if mode==0:p[k]+=r.normal(0,rad,2)
    elif mode==1:p+=r.normal(0,.5*rad,2)
    elif mode==2:p=(p-p.mean(0))*np.exp(r.normal(0,.09*rad,2))+p.mean(0)
    elif mode==3:
        t=r.normal(0,.13*rad);p=(p-p.mean(0))@np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])+p.mean(0)
    elif mode==4:q['w'][k]=float(np.clip(q['w'][k]+r.normal(0,.36*rad),.78,2.8))
    elif mode==5:q['round']=float(np.clip(q['round']+r.normal(0,.1*rad),0,.45))
    elif mode==6:
        if q['faces']:
            f=q['faces'][int(r.integers(len(q['faces'])))];f['round']=float(np.clip(f['round']+r.normal(0,.35*rad),0,2.));
            if f['wall']:f['wall']=float(np.clip(f['wall']+r.normal(0,.25*rad),1.1,3.0))
        else:q['w']=np.clip(np.array(q['w'])+r.normal(0,.24*rad),.78,2.8).tolist()
    elif mode==7:
        cand=[e for e in planar(p) if tuple(e) not in {tuple(sorted(x)) for x in q['e']}]
        if cand:q['e'].append(list(cand[int(r.integers(len(cand)))]))
    elif mode==8:
        if q['e']:q['e'].pop(int(r.integers(len(q['e']))))
    elif mode==9:
        if n<10:
            if q['e'] and r.random()<.55:
                j=int(r.integers(len(q['e'])));a,b=q['e'].pop(j);v=(p[a]+p[b])/2+r.normal(0,rad,2);q['e'] += [[a,n],[n,b]]
            else:
                t=r.uniform(0,2*np.pi);v=p[k]+r.uniform(3,8)*np.array([np.cos(t),np.sin(t)]);q['e'].append([k,n])
            p=np.vstack([p,v]);q['w'].append(float(r.uniform(.9,2.2)))
    elif mode==10:
        if q['faces']:
            f=q['faces'][int(r.integers(len(q['faces'])))];f['wall']=0. if f['wall'] else float(r.uniform(1.3,2.3))
        elif n>=3:
            try:q['faces'].append({'ids':ConvexHull(p).vertices.tolist(),'round':float(r.uniform(0,1.5)),'wall':float(r.uniform(1.3,2.3)) if r.random()<.5 else 0.})
            except Exception:pass
    else:q['cap']=1-q['cap']
    q['p']=p.tolist();return q

def targeted(g,r,rad,structural,channel):
    return rewrite(g,r,rad,structural)

def motif(a):
    lab,_=label(a>.38);mass=np.bincount(lab.ravel());mass[0]=0;core=S.normalized(a*(lab==mass.argmax()));mask=gaussian_filter(core,.45)>.39;sk=skeletonize(mask);yx=np.argwhere(sk);holes=label(~mask)[1]-1
    if len(yx)<2:return np.zeros(78),np.zeros(78),np.array([0,0,holes,0,1,1],float)
    e=distance.cdist(yx,yx);g=np.where((e>0)&(e<1.43),e,0.);loc={tuple(p) for p in yx}
    for i,j in zip(*np.where(g>1.1)):
        p,q=yx[i],yx[j]
        if (p[0],q[1]) in loc or (q[0],p[1]) in loc:g[i,j]=0
    d,pred=shortest_path(g,directed=False,return_predecessors=True);df=np.where(np.isfinite(d),d,0);i,j=np.unravel_index(df.argmax(),df.shape);diam=df[i,j];length=g.sum()/2;path=[j]
    while path[-1]!=i and len(path)<=len(yx):
        k=int(pred[i,path[-1]])
        if k<0:break
        path.append(k)
    pts=yx[path];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))];u=np.linspace(0,t[-1],13);co=np.stack([np.interp(u,t,pts[:,k]) for k in range(2)],1);chord=distance.cdist(co,co)/max(t[-1],1);deg=(g>0).sum(1);junction=np.zeros_like(sk);junction[tuple(yx[deg>2].T)]=True
    extent=np.ptp(np.argwhere(mask),axis=0)+1;fill=np.clip(mask.sum()/np.prod(extent),0,1);thick=np.clip(distance_transform_edt(mask)[sk].mean()/max(extent),0,1)
    stats=np.array([min((deg==1).sum()/6,1),min(label(junction,np.ones((3,3)))[1]/4,1),min(holes,3),diam/max(length,1),fill,thick]);return chord[TRI],chord[::-1,::-1][TRI],stats
ANGLES=np.arange(0,360,30)
def features(a):
    n=S.normalized(a);p=S.cell(a);lab,_=label(a>.38);m=np.bincount(lab.ravel());m[0]=0;core=S.normalized(a*(lab==m.argmax()));frac=float(m.max()/max(m.sum(),1));rot=np.stack([S.transform(n,t) for t in ANGLES]+[S.transform(n[:,::-1],t) for t in ANGLES]);cv=np.stack([S.transform(core,t) for t in ANGLES]+[S.transform(core[:,::-1],t) for t in ANGLES]);ph=S.feat(np.stack([p,shift(p,(0,1),order=1),shift(p,(0,-1),order=1),shift(p,(1,0),order=1),shift(p,(-1,0),order=1)]));raw=a.reshape(29,2,15,2).mean((1,3));pad=gaussian_filter(np.pad(raw,((0,0),(15,15))),2.5);norm=np.linalg.norm(pad).clip(1e-8)
    return ph,S.feat(rot),S.feat(cv),*motif(a),frac,pad[:,:30].ravel()/norm,pad[:,15:].ravel()/norm,float(a.sum()/4)
def matrices(f):
    ph,v,c,p,rev,stat,frac,l,r,ink=map(np.stack,zip(*f));n=len(f)
    def d(x):
        z=(1-(x.reshape(-1,x.shape[-1])@x[:,0].T).reshape(n,x.shape[1],n)).min(1);return np.maximum(0,np.minimum(z,z.T))
    physical=d(ph);full=d(v);core=d(c)+.14*(1-np.maximum(frac[:,None],frac[None,:]));path=np.sqrt(np.minimum(distance.cdist(p,p,'sqeuclidean'),distance.cdist(p,rev,'sqeuclidean'))/len(TRI[0]));path=np.minimum(path,path.T);op=(stat[:,2]==0)&(stat[:,3]>.77)&(stat[:,5]<.19)&(stat[:,0]>.12);mot=np.where(op[:,None]&op[None,:],path,1.)
    return np.stack([physical,full,mot,core]),r@l.T,ink

def record(g):
    if g is None:return None
    try:
        z=shape(g)
        if not valid(z):return None
        return features(raster(z))
    except GEOSException:return None
def main(seed,rounds):
    r=np.random.default_rng(seed);out=Path(__file__).parent/str(seed);out.mkdir(exist_ok=True);arrays=[assign.stats(k,30000) for k in ('word','number_strict','mixed')];risk=arrays[0][0]+.05*arrays[1][0];adj=arrays[0][1]+.05*arrays[1][1];freq=arrays[0][2]+.05*arrays[1][2];riskpair=risk[I,J]+risk[J,I];g=[];f=[];tested=0;accepted=0;trace=[]
    for i in range(N):
        while True:
            q=fresh(r);v=record(q);tested+=1
            if v is not None:g.append(q);f.append(v);break
    def quality(dd,cc,ink,p):
        z=dd[:,p[I],p[J]]/FLOORS[:,None];bad=np.maximum(0,1-z).max(0);loss=np.exp(-dd[0,p[I],p[J]]/.075);ctx=(adj*cc[np.ix_(p,p)]).sum();vis=freq@np.maximum(0,(80-ink[p])/80)**2
        return (float(np.round(bad.max(),6)),float(np.round(np.sum(bad**2),6)),float(loss.mean()+.25*riskpair@loss+.1*ctx+.1*vis-.025*np.minimum(z,3).mean()))
    def save(step):
        dd,cc,ink=matrices(f);z=dd[:,I,J]/FLOORS[:,None];bad=np.maximum(0,1-z).max(0);meta={'seed':seed,'round':step,'tested':tested,'accepted':accepted,'floors':FLOORS.tolist(),'channels':CHANNELS,'trace':trace,'violating_pairs':[(CH[i]+CH[j],dd[:,i,j].tolist()) for i,j,b in zip(I,J,bad) if b>0],'min':dd[:,I,J].min(1).tolist(),'corpus_coverage':[x[-1] for x in arrays]};(out/'programs.json').write_text(json.dumps({'layout':[A,P],'mapping':dict(zip(CH,g)),'meta':meta},indent=2));return meta
    for step in range(rounds):
        dd,cc,ink=matrices(f);z=dd/FLOORS[:,None,None];bad=np.maximum(0,1-z).max(0);np.fill_diagonal(bad,0);pressure=bad.max(1)+.15*bad.sum(1);rad=1.6*(.35/1.6)**(step/max(1,rounds-1));alts={i:[i] for i in IDX};gs=list(g);fs=list(f)
        for i in IDX:
            budget=2+int(np.ceil(5*min(pressure[i],1)))
            rival=int(np.argmax(bad[i]));channel=int(np.argmin(z[:,i,rival])) if pressure[i]>0 else -1
            for _ in range(budget):
                for _ in range(3):
                    q=targeted(g[i],r,rad,step<rounds*.9,channel);v=record(q);tested+=1
                    if v is not None:alts[i].append(len(gs));gs.append(q);fs.append(v);break
        dd,cc,ink=matrices(fs);best=quality(dd,cc,ink,IDX);choice=IDX.copy();order=np.argsort(-pressure);single={}
        for i in IDX:single[i]=min(alts[i],key=lambda j:quality(dd,cc,ink,np.where(IDX==i,j,IDX)))
        for start in (IDX.copy(),np.array([single[i] for i in IDX])):
            p=start.copy();v=quality(dd,cc,ink,p)
            for sweep in range(2):
                for i in (order if sweep==0 else r.permutation(N)):
                    j=min(alts[i],key=lambda j:quality(dd,cc,ink,np.where(IDX==i,j,p)));p[i]=j
                v=quality(dd,cc,ink,p)
                if v<best:best=v;choice=p.copy()
        g=[gs[i] for i in choice];f=[fs[i] for i in choice];accepted+=int((choice!=IDX).sum())
        if step%5==4:
            d0,c0,k0=matrices(f);p=IDX.copy();v=quality(d0,c0,k0,p)
            for _ in range(80):
                i,j=r.choice(N,2,replace=False);q=p.copy();q[i],q[j]=q[j],q[i];new=quality(d0,c0,k0,q)
                if new<v:p=q;v=new
            g=[g[i] for i in p];f=[f[i] for i in p]
        if step%5==0 or step==rounds-1:
            trace.append([step+1,*best,int((choice!=IDX).sum()),tested]);m=save(step+1);print(trace[-1], 'violations',len(m['violating_pairs']),flush=True)
    save(rounds);export(out)
def export(out):
    p=json.loads((out/'programs.json').read_text());mapping={};report=[]
    for c,g in p['mapping'].items():
        z=shape(g);top=[len(parts(z)),sum(len(x.interiors) for x in parts(z))];a=raster(z,16);chosen=None
        for tol,simpl in ((.055,0),(.025,0),(.01,0),(0,0),(0,.001),(0,.003),(0,.01),(0,.025),(0,.05)):
            q=convert(z.simplify(simpl,preserve_topology=True) if simpl else z,tol)
            if not S.O.valid(q) or not check(q):continue
            b=S.O.raster(q,a.shape[1],a.shape[0],ss=2);err=float(np.abs(a-b).mean());t=S.fit.topology(b)
            if t==top and err<=.0045:chosen=(q,tol,simpl,err,t);break
        if chosen is None:raise RuntimeError((c,top))
        q,tol,simpl,err,t=chosen;mapping[c]=[x.tolist() for x in q];report.append({'id':c,'segments':sum(map(len,q)),'fit_tolerance':tol,'export_simplification_cell_units':simpl,'mae':err,'topology_native_geometry':top,'topology_cubic':t})
    (out/'alphabet94.json').write_text(json.dumps({'layout':[A,P],'mapping':mapping}));(out/'alphabet92.json').write_text((out/'alphabet94.json').read_text());(out/'export.json').write_text(json.dumps(report,indent=2));S.render69.render(out/'alphabet94.json')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=94001);ap.add_argument('--rounds',type=int,default=60);ap.add_argument('--export',type=Path);a=ap.parse_args();export(a.export) if a.export else main(a.seed,a.rounds)
