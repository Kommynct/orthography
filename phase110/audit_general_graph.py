"""All-pair native graph registration on exact historical and conventional banks."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1
from itertools import combinations
from pathlib import Path
import argparse,json,multiprocessing as mp,time
import numpy as np
from general_graph import descriptor,compare
from test_specificity import CH,NAMES,load_font,parts,filled
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'.ci-output/phase110'
HIST={'109001':'7740627d108962fe5eaefd5ddb6b7735fda98659','109002':'3766e86b3fd4f5a395dcf45b53f0a8348b4f9ad7','109003':'571959f4d7b9e96ef04a51813f9f9c671bcf7ca8'}


def bank(name):
    if name in NAMES:return load_font(name)
    path=ROOT/'phase109'/name/'alphabet109.json';raw=path.read_bytes();assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==HIST[name];j=json.loads(raw);out=[]
    for ch in CH:
        rings=[]
        for r in j['mapping'][ch]:
            z=np.asarray(r)*j['layout'];a=z[:,0];d=np.roll(a,-1,axis=0)-a;assert np.max(abs(z[:,1]-(a+d/3)))<1e-8 and np.max(abs(z[:,2]-(a-np.roll(d,1,axis=0)/3)))<1e-8;rings.append(a)
        out.append(filled(rings,evenodd=True))
    return out,{'blob':HIST[name],'layout':j['layout']}


D=None


def task(ij):
    i,j=ij;return i,j,compare(D[i],D[j])


def audit(name,kind):
    global D
    t=time.monotonic();shape,meta=bank(name);core=[parts(p)[0] for p in shape];shares=[q.area/p.area for p,q in zip(shape,core)];chosen=shape if kind=='full' else core;D=[descriptor(p) for p in chosen];out=[];missing=[(CH[i],d.get('reason'),d.get('path_missing')) for i,d in enumerate(D) if d['status']!='ok' or not len(d['sample'])];print(name,kind,'descriptors',len(D),'missing',missing,'seconds',round(time.monotonic()-t,2),flush=True)
    with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('fork')) as p:
        for i,j,z in p.map(task,combinations(range(len(D)),2),chunksize=6):
            out.append({'pair':CH[i]+CH[j],'mass_shares':[shares[i],shares[j]],'result':z})
            if len(out)%100==0:print(name,kind,len(out),round(time.monotonic()-t,1),flush=True)
    o={'name':name,'kind':kind,'source':meta,'missing':missing,'seconds':time.monotonic()-t,'pairs':out,'scope':'graph registration witnesses; no global absence or perceptual claims'};path=DEST/f'general_{name.replace(" ","_")}_{kind}.json';path.write_text(json.dumps(o,separators=(',',':'),allow_nan=False)+'\n')
    z=sorted([r for r in out if r['result']['status']=='witness'],key=lambda r:r['result']['proposal_rms']);print(name,kind,'seconds',o['seconds'],'worst',[(r['pair'],round(r['result']['proposal_rms'],5),[round(x[1][0],3) for x in r['result']['support']],r['result']['topology']) for r in z[:15]],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('name');a.add_argument('kind',choices=['full','core']);x=a.parse_args();audit(x.name,x.kind)
