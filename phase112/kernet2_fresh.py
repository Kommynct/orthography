"""Fresh original KerNet2 inference; transient verified weights, no model training."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
import scipy
from scipy.io import loadmat
from scipy.spatial.distance import pdist, squareform
from scipy.stats import spearmanr
import shapely as S
import torch
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase111'))
from observer_acquisition import RemoteZip, SOURCES

MODEL_PREFIX='shapeComp_31_05_2021/'
DATA_PREFIX='shapecomp datashare/'
MODEL={
 'net/keras/im2sc22d.json':'c8909d23c15f580243cbbbeb5f579a90184162a6fac70127ba63fc2a017f6c88',
 'net/keras/im2sc22d.h5':'035f655b5c9af13b32f889f21c86b27aa6f671fa6238c4d3a9319b85a355a843',
 'ShapeComp_src/getShapeComp22netimagekeras.m':'cfc9251d24658589a40a0f8c3f409d0f13745937ba434fc3c6996fdb148c17a1',
 'ShapeComp_src/image2shape.m':'d293af5c73d4572c09339bdf18b0801907f68a05b14af1df2525bed5adc525a1',
}
PREPROCESS={
 'misc/geom2d/geom2d/centroid.m':(2112,'7282ab03'),
 'misc/geom2d/polygons2d/resamplePolygon.m':(1093,'d514f097'),
 'misc/geom2d/polygons2d/resamplePolyline.m':(1777,'1dd6ff6c'),
}
REFERENCE='Figure 8/data/Figure8NetComparison.mat'
REFERENCE_SHA='7ab665f6108104cf5e2c3b9660dedd3db378a49d72fae49b5f8dd951998ca57e'
WHEEL_HASH='121b2b7a4c1915d63737483b7bff14ef253020f617c2fb2811f67a4bed9ac5e8'
GRID=np.linspace(0,1,40)
GX,GY=np.meshgrid(GRID,GRID)
POINTS=S.points(GX.ravel(),GY.ravel())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fetch(key,prefix,wanted,crc={}):
    out={}
    remote=RemoteZip(SOURCES[key])
    with zipfile.ZipFile(remote) as z:
        for name,digest in wanted.items():
            member=z.getinfo(prefix+name)
            if member.file_size>8*1024**2:
                raise ValueError('oversized member')
            if name in crc and (member.file_size,f'{member.CRC:08x}')!=crc[name]:
                raise ValueError('member metadata mismatch: '+name)
            raw=z.read(member)
            if digest is not None and sha(raw)!=digest:
                raise ValueError('source digest mismatch: '+name)
            out[name]=raw
    return out


def resample_closed(p,n):
    p=np.concatenate((p,p[:1]),axis=0)
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if not np.isfinite(s).all() or s[-1]<=0:
        raise ValueError('degenerate contour')
    pos=np.linspace(0,s[-1],n+1)[:-1]
    i=np.searchsorted(s,pos,side='right')-1
    j=np.searchsorted(s,pos,side='left')
    # Match resamplePolyline's last <= / first >= and exact-vertex convention.
    den=s[j]-s[i]
    t=np.divide(pos-s[i],den,out=np.zeros_like(pos),where=den>s[-1]*1e-12)
    return p[i]*(1-t[:,None])+p[j]*t[:,None]


def normalize(p):
    p=p-p.min()
    if p.max()<=0:
        raise ValueError('degenerate shape')
    return p/p.max()


def winding_contains(p,x,y):
    # Nonzero winding and inclusive boundary. This reproduces the documented
    # MATLAB inpolygon pentagram result; even-odd does not.
    a=p;b=np.roll(p,-1,axis=0)
    delta=b-a;u=x[None,:]-a[:,0,None];v=y[None,:]-a[:,1,None]
    cross=delta[:,0,None]*v-delta[:,1,None]*u
    nz=np.any(delta!=0,axis=1)
    on=(np.abs(cross)<=1e-12)&nz[:,None]&(u*(x[None,:]-b[:,0,None])+v*(y[None,:]-b[:,1,None])<=1e-12)
    up=(a[:,1,None]<=y)&(b[:,1,None]>y)&(cross>0)
    down=(a[:,1,None]>y)&(b[:,1,None]<=y)&(cross<0)
    return ((up.sum(0)-down.sum(0))!=0)|on.any(0)


def winding_oracle():
    p=np.array([[.5,1],[.2,.1],[1,.7],[0,.7],[.8,.1],[.5,1.]])
    x=np.array([.1,.5,.9,.2,.4,.5,.5,.9,.6,.8,.7,.2])
    y=np.array([.4,.6,.9,.7,.3,.8,.2,.4,.4,.6,.2,.6])
    inside=winding_contains(p,x,y)
    if inside.sum()!=8:
        raise ValueError('documented MATLAB pentagram count mismatch')
    return inside.tolist()


def preprocess(p,invalid=None,index=None):
    p=np.asarray(p,dtype=np.float64)
    p=resample_closed(normalize(p-p.mean(axis=0)),1000)
    p=normalize(resample_closed(p,384))
    poly=S.Polygon(p)
    if not poly.is_valid:
        if invalid is not None:invalid.append(index)
        mask=winding_contains(p,GX.ravel(),GY.ravel())
    else:
        mask=S.covers(poly,POINTS)
    return mask.reshape(40,40)[::-1].astype(np.float32)


def model_weights(raw,architecture,h5py):
    names=['Conv2D','MaxPooling2D','Conv2D','MaxPooling2D','Conv2D','MaxPooling2D','Flatten','Dense','Dropout','Dense']
    layers=architecture['config']
    if architecture['class_name']!='Sequential' or architecture['keras_version']!='2.1.2' or architecture['backend']!='tensorflow' or [x['class_name'] for x in layers]!=names:
        raise ValueError('unexpected model architecture')
    shape=[(3,3,1,16),(3,3,16,32),(3,3,32,64),(1600,128),(128,22)]
    weight=[]
    metadata=[]
    with h5py.File(io.BytesIO(raw),'r') as f:
        root=f['model_weights'] if 'model_weights' in f else f
        for layer,expected in zip((x for x in layers if x['class_name'] in ('Conv2D','Dense')),shape):
            c=layer['config'];group=root[c['name']]
            if layer['class_name']=='Conv2D' and (c['strides']!=[1,1] or c['padding']!='same' or c['data_format']!='channels_last' or c['activation']!='relu' or c['dilation_rate']!=[1,1]):
                raise ValueError('unexpected convolution config')
            tensors={}
            for item in group.attrs['weight_names']:
                name=item.decode() if isinstance(item,bytes) else str(item)
                obj=group[name]
                if not isinstance(obj,h5py.Dataset):
                    raise ValueError('unexpected H5 object')
                base=name.rsplit('/',1)[-1].split(':')[0]
                tensors[base]=np.asarray(obj,dtype=np.float32)
            k,b=tensors['kernel'],tensors['bias']
            if k.shape!=expected or b.shape!=(expected[-1],) or not np.isfinite(k).all() or not np.isfinite(b).all():
                raise ValueError('weight shape/nonfinite mismatch')
            weight.append((k,b))
            metadata.append({'name':c['name'],'kernel_shape':list(k.shape),'bias_shape':list(b.shape)})
    for layer in (x for x in layers if x['class_name']=='MaxPooling2D'):
        c=layer['config']
        if c['pool_size']!=[2,2] or c['strides']!=[2,2] or c['padding']!='valid' or c['data_format']!='channels_last':
            raise ValueError('unexpected pooling config')
    if layers[7]['config']['activation']!='relu' or layers[9]['config']['activation']!='linear':
        raise ValueError('unexpected dense activation')
    return weight,metadata


def torch_forward(x,weights):
    x=torch.from_numpy(np.ascontiguousarray(x[:,None]))
    with torch.inference_mode():
        for k,b in weights[:3]:
            x=F.max_pool2d(F.relu(F.conv2d(x,torch.from_numpy(k.transpose(3,2,0,1).copy()),torch.from_numpy(b),padding=1)),2)
        x=x.permute(0,2,3,1).contiguous().view(len(x),-1)
        k,b=weights[3]
        x=F.relu(x@torch.from_numpy(k)+torch.from_numpy(b))
        k,b=weights[4]
        return (x@torch.from_numpy(k)+torch.from_numpy(b)).numpy()


def numpy_forward(x,weights):
    x=x[...,None]
    for k,b in weights[:3]:
        padded=np.pad(x,((0,0),(1,1),(1,1),(0,0)))
        y=np.broadcast_to(b,(*x.shape[:3],len(b))).copy()
        for i in range(3):
            for j in range(3):
                y+=padded[:,i:i+x.shape[1],j:j+x.shape[2]]@k[i,j]
        y=np.maximum(y,0)
        x=y.reshape(len(y),y.shape[1]//2,2,y.shape[2]//2,2,y.shape[3]).max(axis=(2,4))
    k,b=weights[3]
    x=np.maximum(x.reshape(len(x),-1)@k+b,0)
    k,b=weights[4]
    return x@k+b


def compare(a,b):
    d,e=pdist(a),pdist(b)
    p,q=squareform(d),squareform(e)
    np.fill_diagonal(p,np.inf);np.fill_diagonal(q,np.inf)
    return {'component_mae':float(np.abs(a-b).mean()),'component_max':float(np.abs(a-b).max()),'rmse':float(np.sqrt(np.square(a-b).mean())),'distance_pearson':float(np.corrcoef(d,e)[0,1]),'distance_spearman':float(spearmanr(d,e).statistic),'same_nearest_fraction':float(np.mean(p.argmin(1)==q.argmin(1)))}


def run(h5py):
    original=fetch('shapecomp-2021',MODEL_PREFIX,{**MODEL,**dict.fromkeys(PREPROCESS)},PREPROCESS)
    ref=fetch('shapecomp-data-v2',DATA_PREFIX,{REFERENCE:REFERENCE_SHA})[REFERENCE]
    metadata={n:{'sha256':sha(v),'size':len(v)} for n,v in original.items()}
    # Preserve source hashes and algorithm statements only, not model weights.
    source={n:original[n].decode('utf-8',errors='replace') for n in PREPROCESS}
    source_statements={n:[l.strip() for l in s.splitlines() if l.strip() and not l.lstrip().startswith('%')] for n,s in source.items()}
    weights,layout=model_weights(original['net/keras/im2sc22d.h5'],json.loads(original['net/keras/im2sc22d.json']),h5py)
    data=loadmat(io.BytesIO(ref),squeeze_me=True,struct_as_record=False)
    contours=[s.c for s in data['shapes']]
    if len(contours)!=1000 or any(c.shape!=(384,2) for c in contours) or data['kernet2'].shape!=(1000,22):
        raise ValueError('unexpected reference arrays')
    invalid=[]
    winding_check=winding_oracle()
    x=np.stack([preprocess(c,invalid,i) for i,c in enumerate(contours)])
    result=np.concatenate([torch_forward(x[i:i+32],weights) for i in range(0,len(x),32)])
    independent=numpy_forward(x[:8],weights)
    # Simple structural counterexample: exact equal outer boundary, different interior.
    outer=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    base=preprocess(outer)
    hole=S.Polygon(outer,[[(.25,.25),(.25,.75),(.75,.75),(.75,.25)]])
    rawhole=S.covers(hole,POINTS).reshape(40,40)[::-1].astype(np.float32)
    topo=torch_forward(np.stack([base,base,rawhole]),weights)
    diag=torch_forward(np.stack([x[0],x[0,::-1],x[0,:,::-1],1-x[0],np.rot90(x[0])]),weights)
    return {'protocol':'phase112-kernet2-fresh-v2','winding_pentagram':winding_check,'self_intersecting_contours':invalid,'inputs':metadata,'reference_sha256':sha(ref),'source_statements':source_statements,'layout':layout,'versions':{'numpy':np.__version__,'scipy':scipy.__version__,'torch':torch.__version__,'h5py':h5py.__version__,'shapely':S.__version__},'fresh_vs_stored':compare(result,data['kernet2']),'fresh_vs_full_shapecomp_distance_pearson':float(np.corrcoef(pdist(result),pdist(data['SC']))[0,1]),'independent_numpy_torch_max_abs':float(np.max(np.abs(independent-result[:8]))),'topology':{'outer_only_solid_hole_distance':float(np.linalg.norm(topo[0]-topo[1])),'raw_raster_solid_hole_distance_out_of_domain':float(np.linalg.norm(topo[0]-topo[2])),'raw_hole_area_difference':int(np.abs(rawhole-base).sum())},'transform_probe_distances':np.linalg.norm(diag-diag[0],axis=1).tolist(),'fresh_outputs':result.tolist(),'input_sha256':sha(x.tobytes())}


if __name__=='__main__':
    torch.set_num_threads(1)
    # Do not modify the runtime lock. Install a single verified reader in transient scope.
    with tempfile.TemporaryDirectory(prefix='shapecomp-reader-') as temp:
        p=Path(temp);req=p/'reader.lock'
        req.write_text('h5py==3.15.1 --hash=sha256:'+WHEEL_HASH+'\n')
        if sys.version_info[:2]!=(3,13):
            raise SystemExit('requires reviewed CPython 3.13 wheel')
        subprocess.run([sys.executable,'-m','pip','install','--no-deps','--only-binary=:all:','--require-hashes','--disable-pip-version-check','--target',str(p/'deps'),'-r',str(req)],check=True,timeout=90)
        sys.path.insert(0,str(p/'deps'))
        import h5py
        out=Path('.ci-output');out.mkdir(exist_ok=True)
        data=run(h5py)
        (out/'kernet2-fresh.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
        print(json.dumps({k:data[k] for k in ('fresh_vs_stored','independent_numpy_torch_max_abs','topology')},indent=2),flush=True)
