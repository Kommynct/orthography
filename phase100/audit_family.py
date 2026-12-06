"""Compare maximum found cohesion at each group size, not random subsets."""
import numpy as np
from pathlib import Path
import json
import family as F
import observer as O
ROOT=Path(__file__).parent;CH='abcdefghijklmnopqrstuvwxyz0123456789'
SIZES=(3,4,5,6,8,10,12,15,18)
NAMES=('DejaVu_Sans_Mono','Liberation_Mono','Noto_Sans_Mono')
GROUPS={'93':['i61','pxy'],'94':['adhiopqsvyz0578','gm14'],'95':['jx4567','cdv'],'99':['08','t9']}
def main():
    out={};raw={}
    for k in (*NAMES,*GROUPS):
        s=np.load(ROOT/f'matrix_{k}.npz')['score'];raw[k]=s
        out[k]={name:{str(n):{'cohesion':v,'group':''.join(CH[i] for i in ids)} for n,(v,ids) in F.scan(w,SIZES).items()} for name,w in zip(O.CHANNELS,s)}
        print(k,'scanned',flush=True)
    caps={c:{str(n):max(out[k][c][str(n)]['cohesion'] for k in NAMES) for n in SIZES} for c in O.CHANNELS}
    results={}
    for k,groups in GROUPS.items():
        rows=[];s=raw[k]
        for g in groups:
            ids=[CH.index(c) for c in g];n=len(g);coh=[F.cohesion(w,ids) for w in s];control=[max(F.scan(w,(n,))[n][0] if n>2 else w.max() for w in [raw[k2][i] for k2 in NAMES]) for i in range(len(O.CHANNELS))]
            rows.append({'group':g,'cohesion':coh,'strongest_found_control_group':control,'channels_above_control_max':[c for c,a,b in zip(O.CHANNELS,coh,control) if a>b]})
        ex=[(c,int(n),r['cohesion']-caps[c][n],r['group']) for c in O.CHANNELS for n,r in out[k][c].items() if r['cohesion']>caps[c][n]+1e-9]
        results[k]={'known_groups':rows,'excess_cluster_constraints':len(ex),'largest_excess':sorted(ex,key=lambda x:-x[2])[:5]};print(k,results[k],flush=True)
    (ROOT/'family_validation.json').write_text(json.dumps({'sizes':SIZES,'channels':O.CHANNELS,'scans':out,'reference_caps':caps,'rejections':results,'note':'Heuristic maximum found; conventional maxima are diagnostics, not certified limits.'},indent=2))
if __name__=='__main__':main()
