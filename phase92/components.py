"""Independent component salience audit on delivered cubic geometry."""
import sys,json
from pathlib import Path
import numpy as np
from scipy.ndimage import label,gaussian_filter,shift
from regress import load,CH,S

def main(path):
    a=load(path);out={};base=S.feat(np.stack([S.normalized(x) for x in a]));
    for c,x in zip(CH,a):
        labs,n=label(x>.4);items=[]
        for k in range(1,n+1):
            mask=labs==k;y,z=np.where(mask);comp=x*mask;area=float(comp.sum()/4);others=x*(~mask);remaining=float(others.sum()/4)
            rec={'area':area,'bbox':[int(z.min()),int(y.min()),int(z.max()),int(y.max())],'peak_blur_1.2':float(gaussian_filter(comp,2.4).max()),'peak_blur_2.5':float(gaussian_filter(comp,5).max())}
            if n>1 and remaining>1:
                f=S.feat(S.normalized(others)[None])[0];sim=base@f;i=CH.index(c);r=int(np.argmax(np.where(np.arange(36)==i,-np.inf,sim)));rec['full_loss_rival']=CH[r];rec['full_loss_margin']=float(sim[i]-sim[r]);rec['remaining_area']=remaining
                # Component displaced by a small amount without deleting it.
                margins=[]
                for off in [(0,1.5),(0,-1.5),(1.5,0),(-1.5,0)]:
                    v=np.maximum(others,shift(comp,off,order=1));f=S.feat(S.normalized(v)[None])[0];sim=base@f;margins.append(float(sim[i]-np.max(np.delete(sim,i))))
                rec['component_jitter_min_margin']=min(margins)
            items.append(rec)
        out[c]=items
    p={'components':out,'multi_component_count':sum(len(v)>1 for v in out.values()),'total_components':sum(map(len,out.values())),'note':'Blur peaks and normalized recognition margins are uncalibrated; full component loss is not a categorical rejection.'};(path.parent/'components.json').write_text(json.dumps(p,indent=2));print(p['multi_component_count'],p['total_components'])
if __name__=='__main__':main(Path(sys.argv[1]))
