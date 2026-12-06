"""Joint incremental construction from empty programs with coupled MILP rewrites."""
import argparse,copy,json,sys,time,multiprocessing as mp
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'phase95'),str(ROOT/'phase94')]
import synth95e as E
from synth94g import optical
import combined as C
from solver import solve
Q=E.Q;N=36;I,J=np.triu_indices(N,1);IDX=np.arange(N);REF=C.references()

def empty():return {'p':[],'w':[],'e':[],'faces':[],'round':0.,'cap':1,'curved':True,'bend':{},'smooth':[]}
def edge(q,a,b,bend=0.):
    i,j=sorted((int(a),int(b)));q['e'].append([i,j]);q['bend'][f'{i}:{j}']=float(bend)
def node(q,p,w,smooth=False):
    i=len(q['p']);q['p'].append(np.asarray(p).tolist());q['w'].append(float(w));q['smooth'].append(bool(smooth));return i

def primitive(r):
    q=empty();q['cap']=int(r.integers(2));center=np.array([Q.A/2,Q.P/2])+r.uniform([-.8,-2.],[.8,2.]);theta=float(r.uniform(0,np.pi));w=float(r.uniform(1.2,2.8))
    if r.random()<.72:
        v=r.uniform(5,11)*np.array([np.cos(theta),np.sin(theta)]);a=node(q,center-v,w);b=node(q,center+v,float(np.clip(w*r.uniform(.65,1.3),.95,2.8)));edge(q,a,b,r.choice([0.,0.,r.uniform(-.34,.34)]))
    else:
        # Add a single region, not a preconstructed glyph. The boundary
        # topology, coordinates, width and curvature are free variables.
        n=int(r.integers(3,8));t=np.sort(r.uniform(0,2*np.pi,n));t=2*np.pi*np.arange(n)/n+theta+r.uniform(-.35,.35,n) if r.random()<.7 else t
        p=np.stack([np.cos(t),np.sin(t)],1)*r.uniform(.7,1.2,(n,1));p*=r.uniform([3.5,4.5],[5.2,9.5]);p+=center
        ids=[node(q,x,w) for x in p];q['faces']=[{'ids':ids,'round':0.,'wall':float(r.uniform(1.35,2.4)) if r.random()<.4 else 0.,'tension':float(r.choice([0.,0.,r.uniform(.5,1.4)])),'smooth':0.}]
    return q

def proposal(g,r,step,rounds):
    if not g['p']:return primitive(r)
    q=copy.deepcopy(g);p=np.asarray(q['p']);n=len(p);rad=1.5*(.40/1.5)**(step/max(1,rounds));j=int(r.integers(n));mode=int(r.choice([0,0,0,1,1,2,3,4,5,6,6,7,8,9,10]))
    if mode==0 and n<12:
        if q['e'] and r.random()<.38:
            k=int(r.integers(len(q['e'])));a,b=q['e'].pop(k);j=node(q,(p[a]+p[b])/2,(q['w'][a]+q['w'][b])/2);edge(q,a,j);edge(q,j,b);p=np.asarray(q['p'])
        theta=float(r.choice([0.,np.pi/2,np.pi,3*np.pi/2,r.uniform(0,2*np.pi)]));v=p[j]+r.uniform(4.8,11)*np.array([np.cos(theta),np.sin(theta)]);k=node(q,v,r.uniform(1.,2.45));edge(q,j,k,r.choice([0.,0.,r.uniform(-.3,.3)]))
    elif mode==1 and n<10:
        a=r.uniform([2.7,5],[Q.A-2.7,Q.P-5]);t=r.uniform(0,2*np.pi);b=a+r.uniform(4.,9.)*np.array([np.cos(t),np.sin(t)]);i=node(q,a,r.uniform(1.,2.2));k=node(q,b,q['w'][i]);edge(q,i,k)
    elif mode==2 and n>=3:
        k=int(r.integers(n));e=sorted([j,k]);
        if j==k or e in [sorted(x) for x in q['e']]:return None
        edge(q,j,k)
    elif mode==3 and n>=3:
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();q['faces']=[{'ids':ids,'round':0.,'wall':float(r.uniform(1.35,2.4)) if r.random()<.4 else 0.,'tension':float(r.choice([0.,0.,r.uniform(.5,1.4)])),'smooth':0.}];q['e']=q['e'][:int(r.integers(min(len(q['e']),2)+1))]
    elif mode==4 and q['faces']:
        f=q['faces'][int(r.integers(len(q['faces'])))];f['wall']=0. if f['wall'] else float(r.uniform(1.35,2.4))
    elif mode==5 and len(q['e'])>=2:q['e'].pop(int(r.integers(len(q['e']))))
    elif mode==6:
        p[j]+=r.normal(0,rad,2);q['p']=p.tolist()
    elif mode==7:
        p=p.mean(0)+(p-p.mean(0))*np.exp(r.normal(0,.09*rad,2));q['p']=p.tolist();q['w']=(np.array(q['w'])*np.exp(r.normal(0,.08*rad))).clip(.9,2.8).tolist()
    elif mode==8:
        q['w'][j]=float(np.clip(q['w'][j]+r.normal(0,.35*rad),.9,2.8));q['cap']=int(r.integers(2)) if r.random()<.3 else q['cap']
    elif mode==9 and q['e']:
        a,b=sorted(q['e'][int(r.integers(len(q['e'])))]);q['bend'][f'{a}:{b}']=float(np.clip(q['bend'].get(f'{a}:{b}',0)+r.normal(0,.15*rad),-.4,.4));q['smooth'][j]=not q['smooth'][j]
    elif mode==10:
        # Restart is a single primitive operation on an empty local graph,
        # not a replacement with a separately generated complete glyph.
        return primitive(r)
    else:return None
    return E.D.canonical(q)

def record(q):
    if q is None or not E.D.B.M.clean(q):return None
    try:
        z=Q.shape(q)
        if not Q.valid(z):return None
        if len(q['e'])>=3 or (q['faces'] and q['e']):
            for k in range(len(q['e'])):
                other=Q.shape(dict(q,e=q['e'][:k]+q['e'][k+1:]))
                if other is not None and z.difference(other).area<1.8:return None
        a=Q.raster(z);return a,C.describe(a)
    except (Q.GEOSException,ValueError):return None

_WORK=None
def work(task):
    i,j=task;return i,j,C.pair(_WORK[i],_WORK[j])

def matrices(a,f,owners,prev=None,workers=4):
    global _WORK
    n=len(f);d=np.zeros((len(C.CHANNELS),n,n),np.float64)
    if prev is not None:d[:,:N,:N]=prev
    tasks=[(i,j) for i in range(n) for j in range(i) if owners[i]!=owners[j] and (prev is None or i>=N)]
    _WORK=f
    with mp.get_context('fork').Pool(workers) as pool:
        for i,j,v in pool.imap_unordered(work,tasks,chunksize=8):d[:,i,j]=d[:,j,i]=v
    _WORK=None
    risk=C.risk(d,REF);np.fill_diagonal(risk,0)
    raw=np.stack(a).reshape(n,29,2,15,2).mean((2,4));blurs=[]
    for sigma in (2.5,1.2):
        r=int(4*sigma+.5);blurs.append(np.stack([gaussian_filter(np.pad(x,r),sigma,mode='constant',radius=r) for x in raw]))
    opt=np.stack([optical(b) for b in blurs]);return d,risk,opt

def main(seed,rounds,workers):
    r=np.random.default_rng(seed);out=Path(__file__).parent/str(seed);out.mkdir(exist_ok=True);arrays=[Q.assign.stats(k,30000) for k in ('word','number_strict','mixed')];lex=arrays[0][0]+.05*arrays[1][0];lex+=lex.T;adj=arrays[0][1]+.05*arrays[1][1];freq=arrays[0][2]+.05*arrays[1][2];g=[empty() for _ in IDX];a=[];f=[];prev=None;trace=[];tested=0
    def new(g,step):
        nonlocal tested
        for _ in range(60 if step==0 else 14):
            q=proposal(g,r,step,rounds);v=record(q);tested+=1
            if v is not None and q!=g:return q,*v
        return None
    def save(step):
        meta={'seed':seed,'round':step,'tested':tested,'trace':trace,'channels':C.CHANNELS,'risk_version':C.RISK_VERSION,'layout':[Q.A,Q.P],'corpus_coverage':[x[-1] for x in arrays],'construction':'36 empty graphs; simultaneous first primitive additions; subsequent ephemeral single-operator local proposals and coupled MILP; no finite catalog or prior glyph seeds','limitations':'experimental risk, sampled optical contexts, no human validation; random local proposal directions, not gradient-constrained continuous optimizer'}
        (out/'programs.json').write_text(json.dumps({'layout':[Q.A,Q.P],'mapping':dict(zip(Q.CH,g)),'meta':meta},indent=2))
        np.savez_compressed(out/'native_structural.npz',d=prev)
    for step in range(rounds):
        t=time.monotonic();gs=list(g) if step else [];aa=list(a);ff=list(f);owners=list(IDX) if step else []
        if not step:
            for i in IDX:
                v=new(g[i],step)
                if v is None:raise RuntimeError(('initial primitive',i))
                q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        for i in IDX:
            v=new(g[i],step)
            if v is not None:q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        owners=np.asarray(owners);d,risk,opt=matrices(aa,ff,owners,prev,workers)
        # Corpus-weighted visual confusability separate from all-rival risk;
        # exact numerical floors apply equally to every identity.
        context=lex[owners[:,None],owners[None,:]]*np.exp(-opt[0]/.045)
        p,rec=solve(risk,opt,context,owners,IDX,initial=not step,seconds=7)
        if not step and not rec['accepted']:raise RuntimeError('initial joint solve failed to produce an integer solution')
        g=[gs[i] for i in p];a=[aa[i] for i in p];f=[ff[i] for i in p];prev=d[:,p[:,None],p[None,:]]
        rec.update(round=step+1,options=len(owners),seconds=round(time.monotonic()-t,2),tested=tested);trace.append(rec);save(step+1);print(json.dumps(rec),flush=True)
    Q.export(out)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=97001);ap.add_argument('--rounds',type=int,default=15);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--export',type=Path);v=ap.parse_args();Q.export(v.export) if v.export else main(v.seed,v.rounds,v.workers)
