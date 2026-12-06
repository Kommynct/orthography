"""Direct differentiation through the shared graph, not independent glyph alternatives.
Invariant sampled path relations are a proposal model, not observer validation.
"""
import itertools
import torch as T

def signatures(model):
    c,r,g=model.controls();n,e=g.shape;k=model.k
    # Filled boundaries remain evidence even when their stroke gates are off.
    ids={tuple(p):j for j,p in enumerate(model.ij.tolist())};weights=g.clone()
    for (ident,cycle),fill in zip(model.cycles,model.fill):
        edge_ids=[ids[tuple(sorted((a,b)))] for a,b in zip(cycle,cycle[1:]+cycle[:1])]
        extra=T.zeros_like(g);extra[ident,edge_ids]=fill.sigmoid();weights=1-(1-weights)*(1-extra)
    z,_=model.curve(c,7)
    lengths=z.diff(dim=-2).norm(dim=-1).sum(-1).clamp_min(1e-6)
    total=(weights*lengths).sum(-1).clamp_min(1e-6)
    paths=[z];mass=[weights*lengths/total[:,None]]
    # Two-edge paths through every possible junction. All active edges and
    # their relational geometry contribute, regardless of primitive labels.
    chains=[];wm=[]
    for b in range(k):
        for a,d in itertools.combinations([x for x in range(k) if x!=b],2):
            i=ids[tuple(sorted((a,b)))];j=ids[tuple(sorted((b,d)))];p=z[:,i] if a<b else z[:,i].flip(-2);q=z[:,j] if b<d else z[:,j].flip(-2)
            # Uniformly resample by cumulative arc length, with interpolation.
            s=T.cat((p,q[:,1:]),-2);ds=s.diff(dim=-2).norm(dim=-1);arc=T.cat((T.zeros_like(ds[:,:1]),ds.cumsum(-1)),1);L=arc[:,-1].clamp_min(1e-6);v=T.linspace(0,1,7,dtype=s.dtype,device=s.device)[None]*L[:,None];ix=T.searchsorted(arc.contiguous(),v.contiguous(),right=True).clamp(1,s.shape[1]-1);lo=ix-1;hi=ix
            u=(v-arc.gather(1,lo))/(arc.gather(1,hi)-arc.gather(1,lo)).clamp_min(1e-6)
            sl=s.gather(1,lo[...,None].expand(-1,-1,2));sr=s.gather(1,hi[...,None].expand(-1,-1,2));chains.append(T.lerp(sl,sr,u[...,None]));wm.append((weights[:,i]*lengths[:,i]+weights[:,j]*lengths[:,j])/total*T.sqrt((weights[:,i]*weights[:,j]).clamp_min(1e-12)))
    if chains:paths.append(T.stack(chains,1));mass.append(T.stack(wm,1))
    p=T.cat(paths,1);m=T.cat(mass,1).clamp(0,1);dist=T.cdist(p,p);arc=p.diff(dim=-2).norm(dim=-1).sum(-1).clamp_min(1e-6);d=dist/arc[...,None,None];ix=T.triu_indices(7,7,1,device=d.device);f=d[...,ix[0],ix[1]];rev=d.flip((-1,-2))[...,ix[0],ix[1]]
    return f,rev,m

def shared_path(model):
    f,rev,w=signatures(model);i,j=T.triu_indices(model.n,model.n,1,device=f.device);out=[]
    for a,b in zip(i.split(32),j.split(32)):
        d=T.minimum(T.cdist(f[a],f[b]),T.cdist(f[a],rev[b]))/f.shape[-1]**.5;match=T.exp(-.5*(d/.055)**2);coverage=T.minimum(w[a,:,None],w[b,None,:]).clamp_min(1e-12).sqrt();out.append((match*coverage).amax((1,2)))
    return T.cat(out)

def residuals(model,pair_cap=.65,load_cap=None):
    s=shared_path(model);i,j=T.triu_indices(model.n,model.n,1,device=s.device);load=T.zeros(model.n,dtype=s.dtype,device=s.device);load=load.scatter_add(0,i,s**4).scatter_add(0,j,s**4)
    if load_cap is None:load_cap=max(1.,(model.n-1)*.15)
    return T.cat((s/pair_cap-1,load/load_cap-1))
