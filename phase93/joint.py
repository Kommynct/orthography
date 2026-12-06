"""One joint geometric program state; all identities propose against same incumbent."""
import argparse,copy,json,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter,shift,distance_transform_edt
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase92'))
import search_v6 as V
import search_v4 as W
import search as B
import assign
from search import S,A,P,CH
N=36;I,J=np.triu_indices(N,1)
WORST=0.0
VIS_WEIGHT=.025
VIS_TARGET=75.
OPTIONS=1

def fresh(r):
    for _ in range(9):
        n=int(r.integers(2,9));cy=r.random()<.35 and n>=3
        if cy:
            t=np.arange(n)*2*np.pi/n+r.uniform(0,2*np.pi)+r.uniform(-.26,.26,n);p=r.uniform(.55,1.3,(n,1))*np.stack([np.cos(t),np.sin(t)],1);e=[[i,(i+1)%n,0.] for i in range(n)]
        else:
            p=r.uniform(-1,1,(n,2))
            if r.random()<.45:
                axis=int(r.integers(2));p[1,axis]=p[0,axis]
                if n>=4 and r.random()<.6:p[3,axis]=p[2,axis]
            tree=minimum_spanning_tree(cdist(p,p)).tocoo();e=[[int(i),int(j),float(r.uniform(-.32,.32)) if r.random()<.22 else 0.] for i,j in zip(tree.row,tree.col)]
        size=r.uniform([5.,9.],[11.5,22.]);p=(p-(p.min(0)+p.max(0))/2)/np.ptp(p,axis=0).clip(.15)*size;p+=np.array([A/2,P/2])+r.uniform([-.65,-1.2],[.65,1.2]);degree=np.bincount([v for i,j,k in e for v in (i,j)],minlength=n)
        g={'points':p.tolist(),'edges':e,'width':float(r.uniform(1.6,3.1 if n>=5 else 5.1)),'smooth':[int(i) for i in np.where(degree==2)[0] if r.random()<.57],'filled':bool(cy and r.random()<.43),'cap':int(r.integers(3)),'contrast':float(r.uniform(-.60,.60)),'angle':float(r.uniform(0,np.pi)),'taper':float(r.uniform(-.8,.8)),'marks':[]}
        if not W.valid(g,True):continue
        for _ in range(int(r.integers(0,5))):
            q=W.rewrite(g,r,int(r.choice([0,1,2,5,6,8,10,11,12,13,14,15,16,19,20,23])))
            if W.valid(q,True):g=q
        if r.random()<.12:g=W.addmark(g,r)
        if valid(g):return g
    return None

def valid(g):return W.valid(g) and W.raster(g).sum()/4>=40

def features(a):
    n=S.normalized(a);p=S.cell(a);lab,k=label(a>.4);mass=np.bincount(lab.ravel());mass[0]=0;mask=lab==mass.argmax();core=S.normalized(a*mask)
    def views(x):return np.stack([x,S.transform(x,-15),S.transform(x,15),S.transform(x,0,.84,1.12),S.transform(x,0,1.12,.84),x[:,::-1],x[::-1],x[::-1,::-1],np.rot90(x),np.rot90(x,-1)])
    v=views(n);cv=views(core);at=S.feat(np.stack([S.normalized(a*(.45+.55*mask)),S.normalized(a*(1-.45*mask))]) if k>1 else np.stack([n,n]));f=S.feat(v)
    m=[];t=[]
    for x in cv:
        sk=skeletonize(x>.42);m.append(sk.ravel()/max(sk.sum(),1));t.append(distance_transform_edt(~sk).ravel()/10)
    ph=S.feat(np.stack([p,shift(p,(0,1),order=1),shift(p,(0,-1),order=1),shift(p,(1,0),order=1),shift(p,(-1,0),order=1)]));raw=a.reshape(29,2,15,2).mean((1,3));pad=gaussian_filter(np.pad(raw,((0,0),(15,15))),2.5);norm=np.linalg.norm(pad).clip(1e-8)
    return f,S.feat(cv),at,at@f[0],ph,np.asarray(m,np.float32),np.asarray(t,np.float32),pad[:,:30].ravel()/norm,pad[:,15:].ravel()/norm,float(a.sum()/4)

PEN=np.array([0,0,0,0,0,.055,.055,.06,.07,.07],np.float32)
def distances(f):
    v,c,at,own,p,m,t,l,r,ink=map(np.stack,zip(*f));n=len(f)
    def mat(x,y):return (x.reshape(-1,x.shape[-1])@y[:,0].T).reshape(n,x.shape[1],n)
    def sym(z):return np.minimum(z,z.T)
    def sim(x,pen):return sym((1-mat(x,x)+pen[None,:,None]).min(1))
    full=sim(v,PEN);core=sim(c,PEN);physical=sim(p,np.zeros(5));atten=sym((own[:,:,None]-mat(at,v)).min(1));sk=sym((.5*(mat(m,t)+mat(t,m))+PEN[None,:,None]).min(1));rel=.65*core+.35*np.minimum(1,2.2*sk)
    return np.minimum.reduce([full,physical+.025,atten+.07,.30*full+.70*rel]),r@l.T,ink

def proposal(g,r,rad,structural):
    if structural and r.random()<.28:return fresh(r)
    q=copy.deepcopy(g)
    if structural and r.random()<.55:return W.rewrite(q,r)
    if r.random()<.20:q['width']=float(np.clip(q['width']+r.normal(0,.45*rad),1.5,5.6));return q
    p=np.asarray(q['points']);mode=int(r.integers(5))
    if mode==0:p+=r.normal(0,.4*rad,2)
    elif mode==1:p=(p-p.mean(0))*np.exp(r.normal(0,.09*rad,2))+p.mean(0)
    elif mode==2:
        theta=r.normal(0,.15*rad);M=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]]);p=(p-p.mean(0))@M+p.mean(0)
    else:p[int(r.integers(len(p)))]+=r.normal(0,rad,2)
    q['points']=p.tolist();return q

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,default=93001);ap.add_argument('--rounds',type=int,default=70);args=ap.parse_args();out=Path(__file__).parent/str(args.seed);out.mkdir(exist_ok=True);r=np.random.default_rng(args.seed)
    arrays=[assign.stats(k,30000) for k in ('word','number_strict','mixed')];risk=arrays[0][0]+.05*arrays[1][0];adj=arrays[0][1]+.05*arrays[1][1];freq=arrays[0][2]+.05*arrays[1][2];riskpair=risk[I,J]+risk[J,I];idx=np.arange(N)
    def score(dd,cc,ink,p,details=False):
        v=dd[p[I],p[J]];loss=np.exp(-v/.055);pair=loss.mean()+.12*np.exp(-v/.18).mean()+WORST*np.sort(loss)[-8:].mean();lex=riskpair@loss;ctx=(adj*cc[np.ix_(p,p)]).sum();vis=freq@np.maximum(0,(VIS_TARGET-ink[p])/VIS_TARGET)**2;cost=float(pair+.20*lex+.10*ctx+VIS_WEIGHT*vis)
        return (cost,[float(v.min()),float(np.quantile(v,.1)),float(v.mean()),float(pair),float(lex),float(ctx),float(vis)]) if details else cost
    g=[];f=[];tested=0;accepted=0;trace=[];block_sizes=[]
    for i in range(N):
        q=None
        while q is None:q=fresh(r);tested+=1
        g.append(q);f.append(features(W.raster(q)))
    value,stats=score(*distances(f),idx,True);trace.append([0,value,*stats]);print('initial',trace[-1],flush=True)
    def save():
        meta={'seed':args.seed,'rounds':args.rounds,'tested':tested,'accepted_changes':accepted,'trace':trace,'block_sizes':block_sizes,'corpus_coverage':[x[-1] for x in arrays],'objective_terms':['minimum','q10','mean','pair_loss','lexical','adjacency','visibility'],'note':'Single joint state, simultaneous proposals, all 630 pairs in global objective; block acceptance, no population or seed alphabet.'};(out/'checkpoint.json').write_text(json.dumps({'g':g,'meta':meta}));return meta
    for step in range(args.rounds):
        rad=1.6*(.25/1.6)**(step/max(1,args.rounds-1));structural=step<args.rounds*.82;qlist=[];flist=[];ids=[]
        for i in range(N):
            for _ in range(OPTIONS):
                for _ in range(4):
                    q=proposal(g[i],r,rad,structural);tested+=1
                    if q is not None and valid(q) and q!=g[i]:qlist.append(q);flist.append(features(W.raster(q)));ids.append(i);break
        if not ids:continue
        dd,cc,ink=distances(f+flist);n=len(ids);alts={i:[] for i in ids}
        for i,j in zip(ids,range(N,N+n)):alts[i].append(j)
        ids=list(alts);n=len(ids);alt={};best=value;choice=idx.copy();single=[]
        def cost(p):return score(dd,cc,ink,p)
        for i,js in alts.items():
            p=idx.copy();v,j=min((cost(np.where(idx==i,j,idx)),j) for j in js);alt[i]=j;single.append((v-value,i))
        ordered=[i for _,i in sorted(single)];starts=[ordered,ordered[:max(2,n//2)],[i for delta,i in single if delta<0]];starts += [list(r.choice(ids,size=min(n,k),replace=False)) for k in (3,8)]
        for subset in starts:
            p=idx.copy()
            for i in subset:p[i]=alt[i]
            v=cost(p)
            if v<best:best,choice=v,p.copy()
            for sweep in range(2):
                changed=False
                for i in r.permutation(ids):
                    prev=p[i];vv=v;chosen=prev
                    for opt in [i,*alts[i]]:
                        if opt==prev:continue
                        p[i]=opt;trial=cost(p)
                        if trial<vv-1e-12:vv,chosen=trial,opt
                    p[i]=chosen
                    if chosen!=prev:v=vv;changed=True
                if not changed:break
            if v<best:best,choice=v,p.copy()
        changed=np.where(choice!=idx)[0]
        for i in changed:
            j=choice[i]-N;g[i]=qlist[j];f[i]=flist[j]
        if len(changed):accepted+=len(changed);block_sizes.append(int(len(changed)))
        dc,cr,ik=distances(f);value,stats=score(dc,cr,ik,idx,True)
        if step%5==4:
            for _ in range(150):
                i,j=r.choice(N,2,replace=False);p=idx.copy();p[i],p[j]=p[j],p[i];v=score(dc,cr,ik,p)
                if v<value-1e-10:
                    g[i],g[j]=g[j],g[i];f[i],f[j]=f[j],f[i];dc=dc[np.ix_(p,p)];cr=cr[np.ix_(p,p)];ik=ik[p];value=v
            value,stats=score(dc,cr,ik,idx,True)
        if step%5==4 or step==args.rounds-1:
            trace.append([step+1,value,*stats]);print('joint',trace[-1],'accepted',accepted,'block',len(changed),flush=True);save()
    meta=save();B.export(g,out,meta)
if __name__=='__main__':main()
