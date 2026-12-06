"""Full lexical one-edit audit, including different lengths and transposition.
Exact finite rendered-field comparison with left alignment, no open reader.
"""
from context85 import *

def edit_edges(kind):
    rows=L.read(kind);groups={};degree={}
    # All actual deletion/insertion and adjacent transposition edges. Repeated
    # letters may give identical edit outcomes; count each pair once.
    for w,n in rows.items():
        neighbors={w[:i]+w[i+1:] for i in range(len(w))}
        for v in neighbors:
            if v in rows:groups.setdefault(('length',len(w)),[]).append((w,v,n,rows[v]))
        neighbors={w[:i]+w[i+1]+w[i]+w[i+2:] for i in range(len(w)-1)}
        for v in neighbors:
            if v>w and v in rows:groups.setdefault(('transpose',len(w)),[]).append((w,v,n,rows[v]))
    out={}
    for (kind,l),g in groups.items():
        x=np.array([[CH.index(c) for c in w] for w,v,n,m in g],np.int16);y=np.full_like(x,36)
        for i,(w,v,n,m) in enumerate(g):y[i,:len(v)]=[CH.index(c) for c in v]
        out[(kind,l)]=(x,y,np.array([[n,m] for w,v,n,m in g],np.int64))
    return out

def cross(op,x,y):
    assert x.shape==y.shape
    e,_,_=op.energy_dots(x);f,_,_=op.energy_dots(y)
    dot=op.G[0][x,y].sum(1)
    for d in range(1,min(op.span,x.shape[1]-1)+1):
        dot+=op.G[d][x[:,:-d],y[:,d:]].sum(1)+op.G[-d][x[:,d:],y[:,:-d]].sum(1)
    den=np.sqrt(np.maximum(e*f,0));q=np.divide(dot,den,out=np.zeros_like(dot),where=den>1e-14);dist=np.maximum(0,2-2*q)
    dist=np.where((e<=1e-14)^(f<=1e-14),1,dist);return np.where((e<=1e-14)&(f<=1e-14),0,dist)

def eval_edges(op,data):
    out={};err=0
    for (kind,l),(x,y,wt) in data.items():
        bucket=out.setdefault(kind,[[],[]])
        for i in range(0,len(x),1024):
            a,b=x[i:i+1024],y[i:i+1024];d=cross(op,a,b);bucket[0].extend(d);bucket[1].extend(wt[i:i+1024].sum(1))
        for i in range(min(2,len(x))):err=max(err,abs(float(np.sum((op.full(x[i])-op.full(y[i]))**2))-cross(op,x[i:i+1],y[i:i+1])[0]))
    assert err<1e-10,err
    return {k:{'unique_undirected_pairs':len(v[0]),**stats(*v)} for k,v in out.items()},err

def main():
    b=load(ROOT/'orthography_phase83/alphabet83004.json');banks={'rejected83d':b,**{n:old.control(n,b.shape[1]) for n in old.NAMES}};data={k:edit_edges(k) for k in ('word','number_strict','mixed')};out={}
    for n,b in banks.items():
        out[n]={}
        for s in (1.2,2.5):
            op=Optics(b,s);res={k:eval_edges(op,v) for k,v in data.items()};out[n][str(s)]=res
    (R/'edits85.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['rejected83d'],indent=2))
if __name__=='__main__':main()
