import json,sys
from pathlib import Path
import numpy as np
import synth94 as Q

def main(out):
    p=json.loads((out/'programs.json').read_text());mapping={};report=[]
    for c,g in p['mapping'].items():
        z=Q.shape(g);top=[len(Q.parts(z)),sum(len(x.interiors) for x in Q.parts(z))];a=Q.raster(z,16);chosen=None
        for tol in (.055,.025,.01,0):
            q=Q.convert(z,tol)
            if not Q.S.O.valid(q) or not Q.check(q):continue
            b=Q.S.O.raster(q,a.shape[1],a.shape[0],ss=2);err=float(np.abs(a-b).mean());t=Q.S.fit.topology(b)
            if err<=.0045 and (t==top or tol==0):chosen=(q,tol,err,t);break
        if chosen is None:raise RuntimeError((c,top))
        q,tol,err,t=chosen;mapping[c]=[x.tolist() for x in q];report.append({'id':c,'segments':sum(map(len,q)),'fit_tolerance':tol,'mae':err,'topology_native_geometry':top,'topology_cubic':t,'topology_match':t==top})
    (out/'alphabet94.json').write_text(json.dumps({'layout':[Q.A,Q.P],'mapping':mapping}));(out/'alphabet92.json').write_text((out/'alphabet94.json').read_text());(out/'export.json').write_text(json.dumps(report,indent=2));Q.S.render69.render(out/'alphabet94.json')
if __name__=='__main__':main(Path(sys.argv[1]))
