"""Fresh original KerNet2 predictions of human similarity; no fitting or weights retained."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import Request,urlopen

import numpy as np
from scipy.io import loadmat
from scipy.spatial.distance import pdist,squareform
from scipy.stats import spearmanr
import shapely as S
from shapely import affinity as A
import torch
from kernet2_fresh import fetch,MODEL_PREFIX,DATA_PREFIX,MODEL,WHEEL_HASH,model_weights,resample_closed,preprocess,torch_forward,POINTS,sha

ROOT=Path(__file__).resolve().parents[1]
RATINGS={
 'Figure 5 and 11A/rating_expt/results/ShapeSimRatings.mat':'e5316ba6924cf5b0a50c03a749e7b0037504894160c826745add360dc6ec475f',
 'Figure 5 and 11A/rating_expt/stim/Fig5B_shapeStim4RatingExpt.mat':'4f41bc7faa428dd5ef41d1a8581b664ec4ff223acbcb96049faf64f80f90d075',
}
RAW={
 'tm':'26e4b0e5199d1c94cb2e848cc07485a212b22ea9',
 'td':'4ae72c37b364b07f4a1e8a247feb6244e99e3fe5',
}
SOURCE='https://raw.githubusercontent.com/uwdata/perceptual-kernels/master/'


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def verified_url(path,expected):
    with urlopen(Request(SOURCE+path,headers={'User-Agent':'orthography-research/1.0'}),timeout=10) as r:
        raw=r.read(1024**2+1)
    if len(raw)>1024**2 or blob(raw)!=expected:
        raise ValueError('upstream source changed: '+path)
    return raw


def corr(a,b):
    return {'pearson':float(np.corrcoef(a,b)[0,1]),'spearman':float(spearmanr(a,b).statistic)}


def predict(x,weights):
    return np.concatenate([torch_forward(x[i:i+32],weights) for i in range(0,len(x),32)])


def figure5(weights):
    raw=fetch('shapecomp-data-v2',DATA_PREFIX,RATINGS)
    mats=[loadmat(io.BytesIO(raw[k]),squeeze_me=True,struct_as_record=False) for k in RATINGS]
    y=mats[0]['sim_ratings'];pairs=mats[1]['rate_stim']
    if y.shape!=(250,14) or pairs.shape!=(250,):
        raise ValueError('unexpected human rating fixture')
    contours=[getattr(p,k) for p in pairs for k in ('shape1','shape2')]
    if any(c.shape!=(384,2) for c in contours):raise ValueError('unexpected stimulus')
    invalid=[];x=np.stack([preprocess(c,invalid,i) for i,c in enumerate(contours)])
    z=predict(x,weights).reshape(250,2,22)
    d=np.linalg.norm(z[:,0]-z[:,1],axis=1)
    ref=np.array([p.dist for p in pairs])
    mean=y.mean(1)
    return {'pairs':250,'observers':14,'invalid_contours':invalid,'fresh_vs_human':corr(d,mean),'stored_vs_human':corr(ref,mean),'fresh_vs_stored':corr(d,ref),'fresh_vs_each_observer':[corr(d,y[:,i]) for i in range(14)],'fresh_pair_distances':d.tolist(),'stored_pair_distances':ref.tolist(),'human_mean':mean.tolist(),'fresh_outputs':z.tolist(),'input_sha256':sha(x.tobytes())}


def shape10():
    # Analytic reconstruction of source path specifications, not browser raster.
    r0=1/np.sqrt(np.pi);r1=1/np.sqrt(2);r6=.8*np.sqrt(4/(3*np.sqrt(3)))
    x=r0/np.sqrt(2);xs=r0*np.cos(np.pi/6);ys=r0*np.sin(np.pi/6)
    def regular(n,r,rot):
        th=np.arange(n)*2*np.pi/n
        a=np.column_stack((np.cos(th),np.sin(th)))*r
        if n==3:a[:,0]-=.25*r
        p=S.Polygon(a)
        return A.rotate(p,rot,origin=(0,0)).boundary
    def line(a,b):return S.LineString([a,b])
    paths=[S.Point(0,0).buffer(r0,quad_segs=64).boundary,regular(4,r1,45),
           S.union_all([line((r0,0),(-r0,0)),line((0,r0),(0,-r0))]),
           S.union_all([line((x,x),(-x,-x)),line((-x,x),(x,-x))]),
           S.union_all([line((0,r0),(0,-r0)),line((xs,ys),(-xs,-ys)),line((-xs,ys),(xs,-ys))]),
           regular(4,r1,0),*(regular(3,r6,rot) for rot in (-90,90,180,0))]
    return [A.scale(p.buffer(4.5/(2*36),quad_segs=64,cap_style='round',join_style='round'),xfact=1,yfact=-1,origin=(0,0)) for p in paths]


def pairwise_human(d,evidence):
    ii,jj=np.triu_indices(10,1)
    rows={}
    for task in ('l5','l9','sa','tm','td'):
        h=np.zeros((10,10))
        for p in evidence['pairs']:h[p['i'],p['j']]=h[p['j'],p['i']]=p[task]
        a,b=h.copy(),d.copy();np.fill_diagonal(a,np.inf);np.fill_diagonal(b,np.inf)
        ix=np.arange(10);p=b.argmin(1);best=a.min(1)
        ranks=1+(a<a[ix,p,None]).sum(1)
        rows[task]={**corr(d[ii,jj],h[ii,jj]),'exact_nearest_fraction':float(np.mean(a[ix,p]==best)),'nearest_reference_rank':ranks.tolist(),'model_nearest':p.tolist(),'human_nearest':a.argmin(1).tolist()}
    return rows


def raw_scores(d,raw,task):
    rows=np.loadtxt(io.BytesIO(raw),delimiter=',',dtype=int)
    if rows.shape!=(20,414):raise ValueError('unexpected raw triplet shape')
    acc=[];qa=[]
    for row in rows:
        if np.any(row[:24]<0) or np.any(row[:24]>=4):raise ValueError('training ids')
        t=row[24:].reshape(-1,3)-4
        if np.any(t<0) or np.any(t>=10):raise ValueError('test ids')
        normal=[];debug=[];sets=set()
        for i,j,k in t:
            a,b,c=d[i,j],d[i,k],d[j,k]
            if task=='tm':v=1. if a<b else .5 if a==b else 0.
            else:
                v=1/sum(x==min(a,b,c) for x in (a,b,c)) if a==min(a,b,c) else 0.
            if len({i,j,k})==3:
                normal.append(v);sets.add(tuple(sorted((i,j,k))))
            else:debug.append(v)
        if len(normal)!=120 or len(sets)!=120 or len(debug)!=10:raise ValueError('triplet partition')
        acc.append(float(np.mean(normal)));qa.append(float(np.mean(debug)))
    return {'mean':float(np.mean(acc)),'per_subject':acc,'qa_per_subject':qa}


def demiralp(weights):
    verified_url('shared/stim.js','722a5acd8e61315b57f2e54d54d1eb65d40b38a3')
    raw={k:verified_url(f'data/raw/shape-{k}.txt',v) for k,v in RAW.items()}
    evidence_path=ROOT/'phase111/human-shape-evidence-v1.json'
    data=evidence_path.read_bytes()
    if blob(data)!='75659da4d267ef4f12147ed4f481a3a92bdedacb':raise ValueError('human evidence changed')
    evidence=json.loads(data)
    shapes=shape10()
    original=[];direct=[]
    for g in shapes:
        if g.geom_type!='Polygon' or not g.is_valid:raise ValueError('unexpected analytic stimulus topology')
        p=resample_closed(np.asarray(g.exterior.coords)[:-1],384)
        original.append(preprocess(p))
        center=p.mean(0);p0=p-center;m1=p0.min();s1=(p0-m1).max()
        p2=resample_closed(resample_closed((p0-m1)/s1,1000),384);m2=p2.min();s2=p2.max()-m2
        q=A.translate(g,-center[0]-m1,-center[1]-m1)
        q=A.scale(q,1/s1,1/s1,origin=(0,0));q=A.translate(q,-m2,-m2);q=A.scale(q,1/s2,1/s2,origin=(0,0))
        direct.append(S.covers(q,POINTS).reshape(40,40)[::-1].astype(np.float32))
    results={}
    for name,images in [('original_outer_only',original),('direct_raw_out_of_domain',direct)]:
        z=predict(np.stack(images),weights);d=squareform(pdist(z))
        results[name]={'outputs':z.tolist(),'distance_matrix':d.tolist(),'human_kernels':pairwise_human(d,evidence),'triplet':{k:raw_scores(d,v,k) for k,v in raw.items()},'input_sha256':sha(np.stack(images).tobytes())}
    return {'source_stim_blob':'722a5acd8e61315b57f2e54d54d1eb65d40b38a3','human_evidence_blob':blob(data),'raw_blobs':RAW,'labels':evidence['labels'],'model_variants':results}


def main():
    torch.set_num_threads(1)
    with tempfile.TemporaryDirectory(prefix='shapecomp-reader-') as temp:
        p=Path(temp);req=p/'reader.lock';req.write_text('h5py==3.15.1 --hash=sha256:'+WHEEL_HASH+'\n')
        if sys.version_info[:2]!=(3,13):raise SystemExit('requires reviewed CPython 3.13 wheel')
        subprocess.run([sys.executable,'-m','pip','install','--no-deps','--only-binary=:all:','--require-hashes','--disable-pip-version-check','--target',str(p/'deps'),'-r',str(req)],check=True,timeout=90)
        sys.path.insert(0,str(p/'deps'));import h5py
        keys={k:v for k,v in MODEL.items() if k.startswith('net/keras/')}
        original=fetch('shapecomp-2021',MODEL_PREFIX,keys)
        weights,layout=model_weights(original['net/keras/im2sc22d.h5'],json.loads(original['net/keras/im2sc22d.json']),h5py)
        out=Path('.ci-output');out.mkdir(exist_ok=True)
        result={'protocol':'phase112-kernet2-human-v1','weight_hashes':keys,'layout':layout,'figure5':figure5(weights)}
        (out/'kernet2-human.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        result['demiralp']=demiralp(weights)
        (out/'kernet2-human.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print('Figure5 human',result['figure5']['fresh_vs_human'],flush=True)
        for name,variant in result['demiralp']['model_variants'].items():
            print(name,variant['human_kernels']['l9'],{k:v['mean'] for k,v in variant['triplet'].items()},flush=True)

if __name__=='__main__':main()
