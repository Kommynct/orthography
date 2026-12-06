from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase91'))
import sys,json,itertools
from pathlib import Path
import numpy as np
from synth import *
sys.path[:0]=[str(ROOT/'phase89'),str(ROOT/'phase90')]
import context85 as C,physical85 as P85,edits85 as E
from compare import shape_eval,curvecheck,optical
from independent90 import stroke,pair_stress
from check import gate

def main(d,full):
    j=json.loads((d/'alphabet92.json').read_text());A,p=j['layout'];g=[[np.asarray(c) for c in j['mapping'][k]] for k in CH];w,h=round(A),round(p);raw=np.stack([O.raster(q,w,h,ss=8) for q in g]);C.exact_gate(raw);res={'layout':[A,p],'collision':gate(raw),'curve':{c:curvecheck(q) for c,q in zip(CH,g)},'contexts':{},'banks':{}}
    for fac,phase in [(1,(0,0)),(1,(.4,.4)),(2,(0,0))]:
        a=np.stack([O.raster(q,w*fac,h*fac,phase=phase,ss=4) for q in g]);C.exact_gate(a)
        for s in (1.2,2.5):
            op=C.Optics(a,s*fac);m=op.stress();v=m[:36,:36][~np.eye(36,dtype=bool)];res['contexts'][str((fac,phase,s))]={'min':float(v.min()),'q10':float(np.quantile(v,.1)),'parity':op.parity(),'matrix':[[None if i==j else float(m[i,j]) for j in range(37)] for i in range(37)]}
    for name,a,fine,lay in [(d.name,raw,np.stack([O.raster(q,w*5,h*5,ss=4) for q in g]),[A,p])]+[(n,P85.control(n,29),P85.control(n,145),[P85.control(n,145).shape[-1]/5,29]) for n in P85.NAMES]:
        st,pts=stroke(fine,lay);r={'shape':shape_eval(fine,*lay),'optical':optical(a),'stroke':st,'skeleton':pair_stress(pts),'ink_area_quantiles':np.quantile(a.sum((1,2)),[0,.1,.5,.9,1]).tolist()};res['banks'][name]=r;print(name,'optical',r['optical']['2.5']['min'],'dominant',r['shape']['dominant']['wrong'],'components',st['components_total'],'holes',st['holes_total'],'width cv',st['width_cv_max'],'skeleton',r['skeleton']['deformation']['min'],'area',r['ink_area_quantiles'],flush=True)
    (d/'audit.json').write_text(json.dumps(res,indent=2))
    if full:
        data={k:C.encode_corpus(k) for k in ('word','number_strict','mixed')};edges={k:E.edit_edges(k) for k in data};res['corpus']={}
        for s in (1.2,2.5):
            op=C.Optics(raw,s);res['corpus'][str(s)]={k:{'substitutions':C.corpus(op,v),'edits':E.eval_edges(op,edges[k])[0]} for k,v in data.items()};(d/'audit.json').write_text(json.dumps(res,indent=2));print('full corpus',s,flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),'--full' in sys.argv)
