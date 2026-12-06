"""All-rival structural risk. Empirical ranks are diagnostics, not probabilities."""
from pathlib import Path
import numpy as np

def references(path):
    i,j=np.triu_indices(36,1)
    c=np.concatenate([np.load(f)['d'][:,i,j] for f in sorted(Path(path).glob('matrix_*Mono.npz'))],1)
    return [np.sort(row[np.isfinite(row)]) for row in c]

def ranks(d,ref):
    out=np.empty_like(d)
    for k,c in enumerate(ref):out[k]=np.where(np.isfinite(d[k]),np.searchsorted(c,d[k])/len(c),np.inf)
    return out

def risk(d,ref):
    # Bounded noncompensatory upper envelope of channel risks. No missing
    # channel can improve the risk; absence is neutral evidence.
    # Scale uses conventional controls only, with no fixture-dependent fit.
    scale=np.array([max(np.quantile(c,.1),1e-8) for c in ref])
    shape=(len(scale),)+(1,)*(d.ndim-1)
    r=np.where(np.isfinite(d),np.exp(-np.maximum(d,0)/scale.reshape(shape)),0)
    return r.max(0)

def rank_risk(d,ref):return np.exp(-ranks(d,ref)/.2).max(0)

def load(r):
    r=np.array(r,copy=True);np.fill_diagonal(r,0)
    return r.sum(1)

def group_report(path):
    import json
    p=Path(path);ref=references(p);ch='abcdefghijklmnopqrstuvwxyz0123456789';rng=np.random.default_rng(9)
    groups={'93':['i61','pxy'],'94':['adhiopqsvyz0578','gm14'],'95':['jx4567','cdv']}
    report={}
    for f in sorted(p.glob('matrix_*.npz')):
        n=f.stem[7:];d=np.load(f)['d'];r=rank_risk(d,ref);np.fill_diagonal(r,0);rs=risk(d,ref);np.fill_diagonal(rs,0);i,j=np.triu_indices(36,1)
        report[n]={'rank_risk_worst':float(r[i,j].max()),'rank_risk_worst_load':float(load(r).max()),'smooth_worst_load':float(load(rs).max()),'mean_rank_risk':float(r[i,j].mean()),'union_reference_10pct':int((r[i,j]>np.exp(-.5)).sum()),'groups':{}}
        for group in groups.get(n,[]):
            k=np.array([ch.index(c) for c in group]);a,b=np.triu_indices(len(k),1);obs=float(r[k[a],k[b]].mean());random=np.array([rng.choice(36,len(k),replace=False) for _ in range(20000)]);null=r[random[:,a],random[:,b]].mean(1)
            report[n]['groups'][group]={'cohesion':obs,'random_group_percentile':float((null<obs).mean()),'rival_load':{c:float(load(r)[ch.index(c)]) for c in group},'median_min_rank':float(np.median(ranks(d,ref)[:,k[a],k[b]].min(0)))}
    (p/'group_report.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':
    for k,v in group_report(Path(__file__).parent).items():print(k,v)
