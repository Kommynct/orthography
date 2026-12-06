"""Export authoritative planar program geometry, avoiding raster contour fitting."""
import json,sys,shutil
from pathlib import Path
import numpy as np
from shapely.geometry import LinearRing,Polygon
import joint_motif as M
import joint_regions as R
from joint import S,A,P,CH

def check(g):
    rings=[]
    for c in g:
        t=np.linspace(0,1,33)[:-1];u=1-t;pts=np.concatenate([u[:,None]**3*q[0]+3*u[:,None]**2*t[:,None]*q[1]+3*u[:,None]*t[:,None]**2*q[2]+t[:,None]**3*q[3] for q in (S.O.edge(c,k) for k in range(len(c)))]);r=LinearRing(pts);rings.append(r)
        if not r.is_simple or not Polygon(r).is_valid or Polygon(r).area==0:return False
    return not any(rings[i].intersects(rings[j]) for i in range(len(rings)) for j in range(i))

def convert(z,tol):
    out=[]
    for p in R.parts(z):
        for ring in [p.exterior,*p.interiors]:
            q=np.asarray(ring.coords);q=q[np.r_[True,np.linalg.norm(np.diff(q,axis=0),axis=1)>1e-8]]
            if tol==0:
                out.append(S.O.lines(q[:-1]/[A,P]));continue
            k=int(np.argmax(np.linalg.norm(q-q[0],axis=1)));seg=np.array(S.fit.fit_open(q[:k+1],tol)+S.fit.fit_open(q[k:],tol))/[A,P];out.append(np.stack([seg[:,0],seg[:,1],np.roll(seg[:,2],1,axis=0)],axis=1))
    return out

def main(src,dst):
    dst.mkdir(exist_ok=True);p=json.loads((src/'programs.json').read_text());mapping={};report=[]
    for c,g in p['mapping'].items():
        z=R.shape(g);parts=R.parts(z);geo=[len(parts),sum(len(q.interiors) for q in parts)];a=R.raster(g,A,16);chosen=None
        for tol in (.06,.035,.018,.008,0):
            q=convert(z,tol)
            if not S.O.valid(q) or not check(q):continue
            b=S.O.raster(q,a.shape[1],a.shape[0],ss=2);err=float(np.abs(a-b).mean());top=S.fit.topology(b)
            if err<=.0045 and top==geo:
                chosen=(q,tol,err,top);break
            if tol==0 and err<=.0045:chosen=(q,tol,err,top)
        if chosen is None:raise RuntimeError(c)
        q,tol,err,top=chosen;mapping[c]=[v.tolist() for v in q];report.append({'id':c,'segments':sum(map(len,q)),'fit_tolerance_cell_units':tol,'mae':err,'topology_native_geometry':geo,'topology_native':S.fit.topology(a),'topology_cubic':top})
        print(c,tol,geo,top,err,flush=True)
    (dst/'alphabet92.json').write_text(json.dumps({'layout':[A,P],'mapping':mapping},separators=(',',':')));(dst/'export.json').write_text(json.dumps(report,indent=2));shutil.copyfile(src/'programs.json',dst/'programs.json');p['meta']['export']='Direct planar geometry, adaptive cubic fit; programs unchanged.';S.render69.render(dst/'alphabet92.json')
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
