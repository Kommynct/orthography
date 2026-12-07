from pathlib import Path
import sys,json
import numpy as np
from scipy.special import softmax
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/'phase181'),str(ROOT.parent/'phase178'),str(ROOT.parent/'phase184')]
from experiment181 import load_counts,metrics,nll,normalise,FAMILIES,N,OFF,TGRID,LGRID,sha
from experiment182 import conditional_orientation
from experiment184 import SIGMAS

def run():
    c,valid,_=load_counts(ROOT.parent/'phase181');pred={f:{} for f in FAMILIES};fit={f:{} for f in FAMILIES}
    for f in FAMILIES:
        for state in ('clean','blur'):
            d=json.loads((ROOT/f'{state}_{f}.json').read_text())
            for k,a in d.items():
                a=np.asarray(a);a=a-a.diagonal()[:,None];assert a.shape==(26,26) and np.isfinite(a).all();s=float(np.median(a[OFF&(a>0)]));assert s>0
                key=state+'_'+k;pred[f][key]={str(t):normalise(softmax(-a/(s*t),axis=1)) for t in TGRID};fit[f][key]={'scale':s,'negative_offdiag':int((a[OFF]<-1e-9).sum())}
        z=np.load(ROOT.parent/'phase184'/f'{f}_pred.npz');pred[f]['dino']={str(t):normalise(z['intact_'+str(t)][0]) for t in SIGMAS};fit[f]['dino']={}
    result={}
    for f,h in zip(FAMILIES,FAMILIES[::-1]):
        result[f]={};cal={};p={}
        for k,vs in pred[f].items():
            opts=[(nll(c[f][valid[f]],((1-l)*a+l/N)[valid[f]]),float(t),l,t) for t,a in vs.items() for l in LGRID];loss,t,l,key=min(opts);cal[k]=(1-l)*vs[key]+l/N;p[k]=(1-l)*pred[h][k][key]+l/N;result[f][k]={'fit_nll':loss,'fit_param':t,'fit_lapse':l,'fit_audit':fit[f][k],'held_geometry_audit':fit[h][k]}
        for state in ('clean','blur'):
            k=state+'_cost';loss,a=min((nll(c[f][valid[f]],(a*cal[k]+(1-a)*cal['dino'])[valid[f]]),a) for a in (0,.25,.5,.75,1));name=state+'_blend';p[name]=a*p[k]+(1-a)*p['dino'];result[f][name]={'fit_nll':loss,'elastic_weight':a}
        for k,a in p.items():
            a=normalise(a);m=metrics(c[h],a,valid[h]);m['orientation_nll'],m['orientation_errors']=conditional_orientation(c[h],a,valid[h]);result[f][k].update(m);print(f,h,k,*(round(m[v],6) for v in ('full_nll','wrong_nll','wrong_rank','absolute_l1','orientation_nll')),m['largest_underprediction'],m['worst_observed'],result[f][k].get('elastic_weight'),flush=True)
    (ROOT/'results185.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
