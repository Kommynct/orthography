import sys,json,math,argparse
from pathlib import Path
import numpy as np
from scipy.spatial import Delaunay
from scipy.ndimage import gaussian_filter,affine_transform,zoom,label
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
import cairocffi as cairo
import cairosvg
ROOT=Path(__file__).resolve().parent.parent
for x in ('orthography_phase58','orthography_phase59','orthography_phase69','orthography_phase85'):sys.path.insert(0,str(ROOT/x))
import outline58 as O,fit59 as fit,render69,lexicon69 as L
CH=L.CH; P=29.; WIDTH=2.
def curve(a,b,k):
    d=b-a;n=np.array([-d[1],d[0]]);return np.array([a,a+d/3+k*n,b-d/3+k*n,b])
def samples(q,n=21):
    t=np.linspace(0,1,n)[:,None];u=1-t;return u**3*q[0]+3*u*u*t*q[1]+3*u*t*t*q[2]+t**3*q[3]
def geometry(g):
    p=np.array(g['points']);return [curve(p[i],p[j],k) for i,j,k in g['edges']]
def raster(g,A=15.,scale=3):
    w,h=round(A*scale),round(P*scale);s=cairo.ImageSurface(cairo.FORMAT_A8,w,h);c=cairo.Context(s);c.scale(w/A,h/P);c.set_line_width(g.get('width',WIDTH));c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_source_rgba(1,1,1,1)
    for q in geometry(g):c.move_to(*q[0]);c.curve_to(*q[1:].ravel())
    c.stroke();s.flush();return np.frombuffer(s.get_data(),np.uint8).reshape(h,s.get_stride())[:,:w].copy()/255.
def valid(g,A=15.):
    q=geometry(g);e=g['edges'];width=g.get('width',WIDTH);radius=width/2
    if not q:return False
    z=[samples(v) for v in q];p=np.concatenate(z)
    if np.any(p.min(0)<[radius+.65,radius+3]) or np.any(p.max(0)>[A-radius-.65,P-radius-3]):return False
    if any(np.linalg.norm(v[0]-v[-1])<3.5 for v in z):return False
    lines=[LineString(v) for v in z]
    for i,(a,b,k) in enumerate(e):
        for j,(c,d,l) in enumerate(e[:i]):
            shared=set((a,b))&set((c,d))
            if not shared:
                if lines[i].distance(lines[j])<width+1.05:return False
            else:
                v=next(iter(shared));u=z[i][1]-z[i][0] if a==v else z[i][-2]-z[i][-1];t=z[j][1]-z[j][0] if c==v else z[j][-2]-z[j][-1]
                if np.dot(u,t)/np.linalg.norm(u)/np.linalg.norm(t)>math.cos(math.radians(48)):return False
                if lines[i].intersection(lines[j]).geom_type not in ('Point','LineString'):return False
    ink=unary_union([l.buffer(radius,quad_segs=8) for l in lines]);parts=[ink] if ink.geom_type=='Polygon' else list(ink.geoms)
    return min(x.area for x in parts)>=7 and all(Polygon(h).area>=6 for x in parts for h in x.interiors)
def propose(r,A):
    # Incremental constraint-satisfying graph construction. Optional cycle closure
    # is an ordinary edge operation, not a glyph template.
    target=int(r.integers(3,9));p=[np.array([r.uniform(4,A-4),r.uniform(9,20)])];e=[]
    if r.random()<.42:
        # A cycle is a generic graph operation; sample size, rotation, number of nodes,
        # curvature and proportions independently, then optionally attach more edges.
        for _ in range(12):
            n=int(r.integers(3,7));theta=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi);center=np.array([A/2,r.uniform(10,19)]);rad=r.uniform([3.2,3.5],[min(A/2-2,5.2),6.8]);q=center+np.stack([np.cos(theta),np.sin(theta)],1)*rad
            k=0. if r.random()<.38 else -math.tan(math.pi/n)/3
            es=[(i,(i+1)%n,k) for i in range(n)];g={'points':q.tolist(),'edges':es}
            if valid(g,A):p=list(q);e=es;break
        if e and r.random()<.25:target=0
        elif e:target=int(r.integers(1,5))
    def add(a,b,k,new=None):
        q=p if new is None else p+[new];g={'points':[x.tolist() for x in q],'edges':e+[(a,b,k)]}
        if not valid(g,A):return False
        if new is not None:p.append(new)
        e.append((a,b,k));return True
    for step in range(target):
        ok=False
        for _ in range(32):
            degrees=np.bincount([v for a,b,k in e for v in (a,b)],minlength=len(p))
            ids=np.where(degrees<4)[0];a=int(r.choice(ids));k=0. if r.random()<.66 else float(r.uniform(-.55,.55))
            if len(p)>=3 and r.random()<.38:
                b=int(r.choice(ids))
                if a==b or any({a,b}=={i,j} for i,j,_ in e):continue
                if add(a,b,k):ok=True;break
            else:
                angle=(r.integers(8)*np.pi/4 if r.random()<.72 else r.uniform(0,2*np.pi));length=r.uniform(4.3,9.5);b=len(p);new=p[a]+length*np.array([np.cos(angle),np.sin(angle)])
                if add(a,b,k,new):ok=True;break
        if not ok:break
    if not e:return None
    # Optional separate component, grown under the same clearance and salience checks.
    if r.random()<.10:
        for _ in range(12):
            a=r.uniform([2,5],[A-2,24]);theta=r.uniform(0,2*np.pi);b=a+r.uniform(4.5,7)*np.array([np.cos(theta),np.sin(theta)]);g={'points':[x.tolist() for x in p+[a,b]],'edges':e+[(len(p),len(p)+1,0.)]}
            if valid(g,A):p.extend([a,b]);e=g['edges'];break
    p=np.array(p);p+=np.array([A/2,P/2])-.5*(p.min(0)+p.max(0));g={'points':p.tolist(),'edges':e}
    if not valid(g,A):return None
    if np.ptp(p[:,1])<5 or np.ptp(p[:,0])<3:return None
    return g
def normalized(a,n=28):
    y,x=np.where(a>.3);b=a[y.min():y.max()+1,x.min():x.max()+1];b=zoom(b,22/max(b.shape),order=1);out=np.zeros((n,n),np.float32);h,w=b.shape;out[(n-h)//2:(n-h)//2+h,(n-w)//2:(n-w)//2+w]=b;return out
def cell(x):
    b=zoom(x,26/x.shape[0],order=1);h,w=b.shape;o=np.zeros((28,28),np.float32);o[1:1+h,(28-w)//2:(28-w)//2+w]=b;return o
def feat(a):
    a=np.asarray(a,dtype=np.float32);z=np.concatenate([gaussian_filter(a,(0,s,s))[:,::2,::2].reshape(len(a),-1) for s in (1.,2.2)],1);return z/np.linalg.norm(z,axis=1,keepdims=True).clip(1e-6)
def transform(a,theta=0,sx=1,sy=1):
    t=math.radians(theta);m=np.array([[math.cos(t)/sy,-math.sin(t)/sy],[math.sin(t)/sx,math.cos(t)/sx]]);c=(np.array(a.shape)-1)/2;return affine_transform(a,m,c-m@c,order=1)
def pool(r,A,N):
    g=[];images=[];attempt=0
    while len(g)<N and attempt<N*180:
        attempt+=1;q=propose(r,A)
        if q is None:continue
        a=raster(q,A,2)
        if a.sum()<184 or a.sum()>480:continue
        g.append(q);images.append(a)
    print('pool',len(g),'attempts',attempt,flush=True);return g,np.asarray(images,dtype=np.float32)
def distances(a):
    norm=np.stack([normalized(x) for x in a]);f=feat(norm);physical=feat(np.stack([cell(x) for x in a]));d=np.minimum(1-f@f.T,1-physical@physical.T)
    for t,sx,sy in [(-32,1,1),(32,1,1),(0,.83,1.12),(0,1.13,.86)]:
        v=feat(np.stack([transform(x,t,sx,sy) for x in norm]));m=1-v@f.T;d=np.minimum(d,np.minimum(m,m.T))
    for b in (norm[:,:,::-1],norm[:,::-1,:],norm[:,::-1,::-1]):
        m=1-feat(b)@f.T;d=np.minimum(d,.045+np.minimum(m,m.T))
    cores=[]
    for x in a:
        lab,n=label(x>.4);mass=np.bincount(lab.ravel());mass[0]=0;cores.append(normalized(x*(lab==mass.argmax())))
    cf=feat(np.stack(cores)); own=np.sum(cf*f,axis=1);m=own[:,None]-cf@f.T;d=np.minimum(d,np.minimum(m,m.T))
    np.fill_diagonal(d,0);return d
def select(d,g,r):
    best=None;quality=np.array([len(q['edges']) for q in g]);n=len(g)
    for start in range(60):
        first=int(r.integers(n));s=[first];near=d[first].copy()
        for _ in range(35):
            i=int(np.argmax(near-.0015*quality));s.append(i);near=np.minimum(near,d[i])
        for _ in range(3):
            changed=False
            for k in np.argsort(np.min(d[np.ix_(s,s)]+np.eye(36)*10,axis=1)):
                other=s[:k]+s[k+1:];v=d[:,other].min(1);i=int(np.argmax(v-.0015*quality));old=s[k]
                if v[i]-.0015*quality[i]>v[old]-.0015*quality[old]+1e-6:s[k]=i;changed=True
            if not changed:break
        ds=d[np.ix_(s,s)][np.triu_indices(36,1)];key=(float(ds.min()),float(np.quantile(ds,.1)),float(ds.mean()))
        if best is None or key>best[0]:best=(key,s)
    print('selection',best[0],flush=True);return best[1],best[0]
def assign(g,a):
    freq=np.zeros(36);risk=np.zeros((36,36));adj=np.zeros((36,36));patterns={}
    for word,n in L.read('word').items():
        for i,c in enumerate(word):
            k=CH.index(c);freq[k]+=n;key=word[:i]+'*'+word[i+1:];patterns.setdefault(key,[]).append((k,n))
        for x,y in zip(word,word[1:]):adj[CH.index(x),CH.index(y)]+=n
    for group in patterns.values():
        for i,n in group:
            for j,m in group:
                if i!=j:risk[i,j]+=min(n,m)
    risk/=max(risk.sum(),1);adj/=max(adj.sum(),1);freq/=max(freq.sum(),1)
    nf=np.zeros(36);na=np.zeros((36,36))
    for word,n in L.read('number_strict').items():
        for c in word:nf[CH.index(c)]+=n
        for x,y in zip(word,word[1:]):na[CH.index(x),CH.index(y)]+=n
    freq+=.1*nf/max(nf.sum(),1);adj+=.1*na/max(na.sum(),1)
    f=feat(np.stack([cell(x) for x in a]));sim=f@f.T;np.fill_diagonal(sim,0);b=gaussian_filter(np.pad(a,((0,0),(0,0),(a.shape[-1],a.shape[-1]))),(0,2.5,2.5));w=a.shape[-1];u=b[:,:,w:].reshape(36,-1);v=b[:,:,:-w].reshape(36,-1);cross=u@v.T/np.maximum(np.linalg.norm(u,axis=1)[:,None]*np.linalg.norm(v,axis=1)[None,:],1e-9)
    complexity=np.array([len(x['edges']) for x in g],float);perm=np.empty(36,int);perm[np.argsort(-freq)]=np.argsort(-a.sum((1,2)))
    def cost(p):return float((risk*sim[np.ix_(p,p)]).sum()+.5*(adj*cross[np.ix_(p,p)]).sum())
    initial=cost(perm)
    for _ in range(15):
        best=(cost(perm),None)
        for i in range(36):
            for j in range(i+1,36):
                q=perm.copy();q[i],q[j]=q[j],q[i];c=cost(q)
                if c<best[0]-1e-10:best=(c,q)
        if best[1] is None:break
        perm=best[1]
    print('assignment',initial,cost(perm),flush=True);return [g[i] for i in perm],{'initial':initial,'final':cost(perm)}
def export(g,A,out,meta):
    out.mkdir(parents=True,exist_ok=True);mapping={};report=[]
    for c,q in zip(CH,g):
        a=raster(q,A,16);z=fit.convert(a,1.3)
        if z is None:raise RuntimeError(c)
        b=O.raster(z,a.shape[1],a.shape[0],ss=2);report.append({'id':c,'segments':sum(map(len,z)),'mae':float(np.abs(b-a).mean()),'topology_stroke':fit.topology(a),'topology_cubic':fit.topology(b)});mapping[c]=[v.tolist() for v in z]
    (out/'programs.json').write_text(json.dumps({'layout':[A,P],'mapping':dict(zip(CH,g)),'meta':meta},indent=2));(out/'alphabet91.json').write_text(json.dumps({'layout':[A,P],'mapping':mapping},separators=(',',':')));(out/'export.json').write_text(json.dumps(report,indent=2));render69.render(out/'alphabet91.json')
    paths={c:' '.join('M '+' '.join(map(str,z[0]))+' C '+' '.join(map(str,z[1:].ravel())) for z in geometry(q)) for c,q in zip(CH,g)}
    def draw(c,x,y,s):return '' if c==' ' else f'<g transform="translate({x} {y}) scale({s/P})"><path d="{paths[c]}" stroke="black" stroke-width="{g[CH.index(c)].get("width",WIDTH)}" stroke-linecap="round" fill="none"/></g>'
    for kind,lines,s,cw,rh,labels in [('program_chart',[CH[i:i+12] for i in range(0,36,12)],76,66,98,True),('program_specimen',['quick nymph bugs vex fjord waltz','0123456789'],42,42*A/P,42,False)]:
        body='';w=16+max(map(len,lines))*cw;h=16+len(lines)*rh
        for i,line in enumerate(lines):
            for j,c in enumerate(line):
                x=8+j*cw;y=8+i*rh;body+=draw(c,x+(cw-s*A/P)/2,y,s)
                if labels:body+=f'<text x="{x+cw/2}" y="{y+rh-5}" font-family="sans-serif" font-size="14" text-anchor="middle">{c}</text>'
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{math.ceil(w)}" height="{math.ceil(h)}"><rect width="100%" height="100%" fill="white"/>{body}</svg>'; (out/(kind+'.svg')).write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/(kind+'.png')))
    print('export',max(x['mae'] for x in report),'segments',sum(x['segments'] for x in report),'topology mismatches',sum(x['topology_stroke']!=x['topology_cubic'] for x in report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=91001);p.add_argument('--width',type=float,default=15);p.add_argument('--pool',type=int,default=1800);a=p.parse_args();r=np.random.default_rng(a.seed);g,b=pool(r,a.width,a.pool);d=distances(b);s,key=select(d,g,r);out=Path(__file__).parent/str(a.seed);out.mkdir(exist_ok=True);g=[g[i] for i in s];(out/'selected.json').write_text(json.dumps(g));g,assignment=assign(g,b[s]);export(g,a.width,out,{'seed':a.seed,'pool':len(b),'selection':key,'assignment':assignment})
