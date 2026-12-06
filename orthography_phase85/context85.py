"""Exact linear-optical whole-word substitutions, not human fluency."""
from pathlib import Path
import sys,json,time,itertools
import numpy as np
from scipy.ndimage import gaussian_filter
R=Path(__file__).resolve().parent;ROOT=R.parent
for p in (83,69,58):sys.path.insert(0,str(ROOT/f'orthography_phase{p}'))
import physical85 as old,lexicon69 as L
CH=old.CH
class Collision(ValueError):pass

def exact_gate(a):
    # Compare delivered observations, not source coordinates or genealogy.
    seen={}
    for i,x in enumerate(np.concatenate([a,np.zeros_like(a[:1])])):
        k=x.tobytes()
        if k in seen:raise Collision(f'identical observations: {(CH+" ")[seen[k]]}/{(CH+" ")[i]}')
        seen[k]=i

class Optics:
    def __init__(self,a,sigma):
        a=np.asarray(a,dtype=np.float64);exact_gate(a)
        self.w=a.shape[-1];self.h=a.shape[-2];self.r=int(4*sigma+.5);self.sigma=sigma
        self.raw=np.concatenate([a,np.zeros_like(a[:1])]);b=np.pad(self.raw,((0,0),(self.r,self.r),(self.r,self.r)))
        self.b=gaussian_filter(b,(0,sigma,sigma),mode='constant',radius=(0,self.r,self.r));self.k=len(b)
        self.span=(self.b.shape[-1]-1)//self.w
        self.G={};self.G[0]=self.b.reshape(self.k,-1)@self.b.reshape(self.k,-1).T
        for d in range(1,self.span+1):
            shift=d*self.w;self.G[d]=self.b[:,:,shift:].reshape(self.k,-1)@self.b[:,:,:-shift].reshape(self.k,-1).T;self.G[-d]=self.G[d].T
        self.diag=self.G[0].diagonal();self.delta=self.diag[:,None]+self.diag[None,:]-2*self.G[0]
    def energy_dots(self,x):
        n,l=x.shape;dot=self.G[0][x].copy()
        for d in range(1,min(self.span,l-1)+1):
            dot[:,:-d]+=self.G[-d][x[:,d:]];dot[:,d:]+=self.G[d][x[:,:-d]]
        own=np.take_along_axis(dot,x[...,None],axis=2)[...,0]
        return own.sum(1),dot,own
    def substitutions(self,x):
        e,dot,own=self.energy_dots(x);s=dot-own[...,None];v=e[:,None,None]+2*s+self.delta[x]
        den=np.sqrt(np.maximum(e[:,None,None]*v,0));q=np.divide(e[:,None,None]+s,den,out=np.zeros_like(s),where=den>1e-14)
        dist=np.maximum(0,2-2*q);dist=np.where((v<=1e-14)^(e[:,None,None]<=1e-14),1,dist);dist=np.where((v<=1e-14)&(e[:,None,None]<=1e-14),0,dist)
        return dist
    def full(self,x):
        a=np.zeros((self.h+2*self.r,len(x)*self.w+2*self.r))
        for i,k in enumerate(x):a[:,i*self.w:i*self.w+self.b.shape[-1]]+=self.b[k]
        n=np.linalg.norm(a);return a/n if n>1e-14 else a
    def parity(self):
        rng=np.random.default_rng(85);err=0.
        for n in (1,2,3,8,17):
            x=rng.integers(0,37,(5,n));d=self.substitutions(x)
            for j,row in enumerate(x):
                a=self.full(row)
                raw=np.concatenate([self.raw[k] for k in row],axis=1);direct=gaussian_filter(np.pad(raw,self.r),self.sigma,mode="constant",radius=self.r);dn=np.linalg.norm(direct);direct=direct/dn if dn>1e-14 else direct;err=max(err,float(np.max(np.abs(a-direct))))
                for i in range(n):
                    for k in (0,9,23,36):
                        y=row.copy();y[i]=k;b=self.full(y);err=max(err,abs(float(np.sum((a-b)**2))-d[j,i,k]))
        assert err<1e-10,err;return err
    def stress(self):
        # Every ordered (left,target,right), blank included. Known position,
        # not open recognition or a biological crowding model.
        x=np.indices((37,37,37)).reshape(3,-1).T;pair=np.full((37,37),np.inf)
        for i in range(0,len(x),512):
            z=x[i:i+512];d=self.substitutions(z)[:,1];np.minimum.at(pair,z[:,1],d)
        np.fill_diagonal(pair,np.inf);return pair

def encode_corpus(kind):
    rows=L.read(kind);alphabet=CH[:26] if kind=='word' else CH[26:] if kind.startswith('number') else CH
    table={};bylen={}
    for w,n in rows.items():
        for i,c in enumerate(w):
            key=w[:i]+'*'+w[i+1:];table[key]=table.get(key,0)|(1<<CH.index(c))
    for w,n in rows.items():
        x=[CH.index(c) for c in w];m=[table[w[:i]+'*'+w[i+1:]]&~(1<<k) for i,k in enumerate(x)];bylen.setdefault(len(w),[]).append((x,n,m))
    return [(np.array([x for x,n,m in rs],np.int16),np.array([n for x,n,m in rs],np.int64),np.array([m for x,n,m in rs],np.uint64)) for rs in bylen.values()],np.array([CH.index(c) for c in alphabet])

def stats(x,w):
    x=np.asarray(x);w=np.asarray(w);i=np.argsort(x);cw=np.cumsum(w[i]);return {'minimum':float(x.min()),'weighted_q01':float(x[i[np.searchsorted(cw,.01*cw[-1])]]),'weighted_q10':float(x[i[np.searchsorted(cw,.1*cw[-1])]]),'weighted_mean':float(np.average(x,weights=w))}

def corpus(op,data):
    chunks,eligible=data;mins=[];weights=[];lexmins=[];lexweights=[];nlex=nrival=positions=0;paircount=np.zeros((36,36),np.int64)
    for x,wt,mask in chunks:
        for j in range(0,len(x),512):
            z=x[j:j+512];w=wt[j:j+512];bits=mask[j:j+512];d=op.substitutions(z)[:,:,:36];np.put_along_axis(d,z[...,None],np.inf,axis=2)
            mins.extend(d[:,:,eligible].min((1,2)));weights.extend(w);positions+=z.size
            valid=((bits[...,None]>>np.arange(36,dtype=np.uint64))&1).astype(bool);nrival+=int(valid.sum());has=valid.any((1,2));nlex+=int(has.sum());v=np.where(valid,d,np.inf).min((1,2));lexmins.extend(v[has]);lexweights.extend(w[has]);ii,jj=np.nonzero(valid.reshape(-1,36));paircount+=np.bincount(z.ravel()[ii]*36+jj,minlength=1296).reshape(36,36)
    return {'types':len(mins),'tokens':int(sum(weights)),'positions':positions,'lexical_types':nlex,'lexical_directed_rivals':nrival,'lexical_pair_coverage':int(np.count_nonzero(np.triu(paircount+paircount.T,1))),'all_substitutions':stats(mins,weights),'real_lexical_substitutions':stats(lexmins,lexweights)}

def load(path):
    j=json.loads(path.read_text());w,h=j['layout'];g=[[np.array(c) for c in j['mapping'][k]] for k in CH];return np.stack([old.O.raster(q,w,h,ss=4) for q in g])

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');a=p.parse_args();t=time.monotonic();b=load(ROOT/'orthography_phase83/alphabet83004.json');banks={'rejected83d':b,**{n:old.control(n,b.shape[1]) for n in old.NAMES}};out={};dups=0
    for i,j in itertools.combinations(range(36),2):
        z=b.copy();z[j]=z[i]
        try:exact_gate(z)
        except Collision:dups+=1
    assert dups==630
    out['duplicate_counterfactuals_rejected']=dups;data={k:encode_corpus(k) for k in ('word','number_strict','mixed')} if a.full else {}
    for n,z in banks.items():
        out[n]={}
        for s in (1.2,2.5):
            op=Optics(z,s);e=op.parity();m=op.stress();tri=np.triu_indices(36,1);sym=np.minimum(m,m.T);order=np.argsort(sym[:36,:36][tri]);row={'parity_error':e,'layout':[z.shape[2],z.shape[1]],'contexts':37**3,'directed_center_substitution_tests':37**3*36,'worst_pair':float(sym[:36,:36][tri].min()),'worst_blank':float(sym[36,:36].min()),'closest_pairs':[(CH[tri[0][i]]+CH[tri[1][i]],float(sym[tri[0][i],tri[1][i]])) for i in order[:15]],'corpora':{}}
            for k,v in data.items():row['corpora'][k]=corpus(op,v)
            out[n][str(s)]=row;print(n,s,row['worst_pair'],row['closest_pairs'][:5],flush=True);(R/'context85.json').write_text(json.dumps(out,indent=2))
    out['seconds']=time.monotonic()-t;(R/'context85.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
