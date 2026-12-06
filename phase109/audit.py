"""Independent exported-geometry audit using retained Phase85/89/108 observers."""
import argparse,json,sys,itertools,time,multiprocessing as mp
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for p in ['phase92','phase89','phase108','phase107','phase106','orthography_phase85','orthography_phase58']:
    sys.path.insert(0,str(ROOT/p))
from outline_controls import CH,filled
from coherent import describe,compare as coherent_compare
import context85 as C
import outline58 as O
from compare import shape_eval,curvecheck,optical
import torch as T
D=None
PAIRS=list(itertools.combinations(range(36),2));I,J=np.array(PAIRS).T

def worker(ij):
    i,j=ij;e=coherent_compare(D[i],D[j]);return i,j,e

def native_shapes(j):
    out=[]
    for ch in CH:
        contours=[]
        for r in j['mapping'][ch]:
            z=np.asarray(r)*np.array(j['layout']);a=z[:,0];b=np.roll(a,-1,axis=0);d=b-a
            assert np.max(abs(z[:,1]-(a+d/3)))<1e-8
            assert np.max(abs(z[:,2]-(a-np.roll(d,1,axis=0)/3)))<1e-8
            contours.append(a)
        out.append(filled(contours,evenodd=True))
    return out

def quick(d):
    T.set_num_threads(1);j=json.loads((d/'alphabet109.json').read_text());w,h=map(round,j['layout']);g=[[np.array(r) for r in j['mapping'][c]] for c in CH];a=np.stack([O.raster(q,w,h,ss=8) for q in g]);fine=np.stack([O.raster(q,w*5,h*5,ss=4) for q in g]);sh=native_shapes(j);C.exact_gate(a);rejected=0
    for i,k in PAIRS:
        q=a.copy();q[k]=q[i]
        try:C.exact_gate(q)
        except C.Collision:rejected+=1
    for i in range(36):
        q=a.copy();q[i]=0
        try:C.exact_gate(q)
        except C.Collision:rejected+=1
    assert rejected==666
    geom=json.loads((d/'geometry.json').read_text());counts=[];err=[]
    for s,row in zip(sh,geom):
        p=list(s.geoms) if s.geom_type=='MultiPolygon' else [s];counts.append([len(p),sum(len(x.interiors) for x in p)]);err.append(abs(s.area-row['ink_area']))
    raw={'scope':'independent historical optical and shape audit on exported geometry; aligned position, not demonstrated reading fluency','layout':[w,h],'exact_collision_regressions':rejected,'optical':optical(a),'shape':shape_eval(fine,w,h),'curves':{c:curvecheck(q) for c,q in zip(CH,g)},'native_export_topology_mismatches':sum(z!=[r['components'],r['holes']] for z,r in zip(counts,geom)),'native_export_max_area_error':max(err),'native_area_min':min(s.area for s in sh),'native_area_median':float(np.median([s.area for s in sh])),'native_components':sum(z[0] for z in counts),'native_holes':sum(z[1] for z in counts),'release_qualified':False}
    (d/'independent.json').write_text(json.dumps(raw,indent=2));print(d.name,'quick',raw['optical']['2.5']['min'],raw['shape']['dominant']['wrong'],raw['native_components'],raw['native_holes'],flush=True)

def structural(d,workers):
    global D
    j=json.loads((d/'alphabet109.json').read_text());sh=native_shapes(j);t=time.monotonic();ctx=mp.get_context('fork')
    with ctx.Pool(workers) as pool:D=pool.map(describe,sh)
    score=np.full((5,36,36),np.nan);trans=np.full((36,36,5),np.nan);witness={};done=0
    with ctx.Pool(workers) as pool:
        for i,k,e in pool.imap_unordered(worker,PAIRS,chunksize=4):
            vals=[e['dice'],e['near'],e['boundary_near'],e['component'][0],e['hole'][0]];score[:,i,k]=score[:,k,i]=[np.nan if x is None else x for x in vals];trans[i,k]=e['transform'];witness[CH[i]+CH[k]]=e;done+=1
            if done%100==0:print(d.name,'whole-pairs',done,flush=True)
    controls=np.concatenate([np.load(ROOT/'phase108'/('whole_'+f+'.npz'))['score'][:,I,J] for f in ['DejaVu_Sans_Mono','Liberation_Mono','Noto_Sans_Mono']],1);caps=np.nanquantile(controls,.9,axis=1);flags=(score[:,I,J]>=caps[:,None]).sum(1);p=score[1,I,J];order=np.argsort(-p);out={'scope':'Phase108 complete bidirectional alignment and native polygon evidence; reference percentiles not human calibration','pairs':len(PAIRS),'channels':['dice','near','boundary_near','component','hole'],'caps':caps.tolist(),'flag_counts':flags.tolist(),'worst':[(CH[I[k]]+CH[J[k]],float(p[k])) for k in order[:15]],'seconds':time.monotonic()-t};np.savez_compressed(d/'whole.npz',score=score,transforms=trans);(d/'whole_summary.json').write_text(json.dumps(out,indent=2));(d/'whole_witnesses.json').write_text(json.dumps(witness));print(d.name,'whole',out,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('path',type=Path);ap.add_argument('--whole',action='store_true');ap.add_argument('--workers',type=int,default=2);a=ap.parse_args();quick(a.path)
    if a.whole:structural(a.path,a.workers)
