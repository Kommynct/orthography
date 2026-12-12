"""Original 3D transformation reference-set prescore; no response arrays opened."""
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist
from skimage.feature import hog, local_binary_pattern
from materials_schema import FUMPERED_SIZE,FUMPERED_SHA,members,path_id
from orthography_materials_audit import retrieve
from geometry_observer import optical_distances
from structural_correspondence import describe, correspondence

ROOT=Path(__file__).parent
SOURCE=ROOT/"results/fumpered-mapping/fumpered-mapping-20261212-01/source.json"
SOURCE_BLOB="a0bc7582b9d12d78b51c4b9c584f243362eca8c5"
URL="https://zenodo.org/records/2540802/files/GettingFumpered_zenodo.zip?download=1"
REF=[f"match-{i}.tif" for i in range(1,9)]
TEST=[f"test-{i}-{j}.tif" for i in range(1,8) for j in range(1,9)]

def load_manifest():
    b=SOURCE.read_bytes()
    if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=SOURCE_BLOB:
        raise ValueError("mapping blob")
    j=json.loads(b)
    if j["behavioral_arrays_opened"] or j["protected_outcomes_read"]:
        raise ValueError("source status")
    a={v["name"]:v for v in j["image_members"] if v["format"]=="TIFF"}
    if set(a)!=set(REF+TEST):raise ValueError("image mapping")
    return a

def raster(b):
    with Image.open(io.BytesIO(b)) as im:
        w,h=im.size
        v=np.asarray(im.convert("L"),dtype=float)/255
    if max(w,h)>640 or min(w,h)<10:raise ValueError("image dimensions")
    corners=v[[0,0,-1,-1],[0,-1,0,-1]]
    bg=float(np.median(corners))
    if bg>.15 or np.max(abs(corners-bg))>.05:raise ValueError("unexpected background")
    v=np.clip(v-bg,0,1)
    fg=(v>2/255).astype(float)
    edge=bool(fg[[0,-1],:].any() or fg[:,[0,-1]].any())
    size=(round(w/5),round(h/5))
    def pad(x):
        x=np.clip(np.asarray(Image.fromarray(x.astype(np.float32)).resize(size,Image.Resampling.LANCZOS),dtype=float),0,1)
        y0=(144-size[1])//2;x0=(144-size[0])//2
        a=np.zeros((144,144))
        a[y0:y0+size[1],x0:x0+size[0]]=x
        return a
    return pad(v),pad(fg),{"original_size":[w,h],"background":bg,"edge_contact":edge,"scaled_size":list(size)}

def hist_sqrt(h):
    h=np.asarray(h,dtype=float).ravel()
    if not np.isfinite(h).all() or np.min(h)<0 or h.sum()<=0:raise ValueError("empty histogram")
    return np.sqrt(h/h.sum())

def texture(ink,mask):
    hists=[];registered=[]
    for cell in (8,16):
        h=hog(ink,orientations=9,pixels_per_cell=(cell,cell),cells_per_block=(2,2),block_norm="L2-Hys",feature_vector=False)
        hists.append(hist_sqrt(h.sum(axis=(0,1,2,3))))
        registered.append(hist_sqrt(h))
    patterns=[]
    a=np.rint(255*ink).astype(np.uint8)
    support=mask>=.5
    if not support.any():raise ValueError("empty foreground")
    for r in (1,2,4):
        l=local_binary_pattern(a,8,r,method="default")[support].astype(int)
        patterns.append(hist_sqrt(np.bincount(l,minlength=256)))
    return np.concatenate(hists),np.concatenate(registered),np.concatenate(patterns)

def norm(d):
    d=np.asarray(d,dtype=np.float64)
    med=np.median(d)
    if d.shape!=(56,8) or not np.isfinite(d).all() or np.min(d)<0 or med<=1e-12:
        raise ValueError("distance shape or normalization")
    return d/med

def matrix_hash(d):
    return hashlib.sha256(np.asarray(d,dtype="<f8",order="C").tobytes()).hexdigest()

def prescore(path):
    manifest=load_manifest()
    names=REF+TEST
    im={};metadata={}
    with zipfile.ZipFile(path) as z:
        for m,q in members(z):
            if q.suffix.lower()!=".tif":continue
            expected=manifest[q.name]
            if path_id(m.filename)!=expected["path_id"] or q.name in im:raise ValueError("asset identity")
            raw=z.read(m)
            if hashlib.sha256(raw).hexdigest()!=expected["sha256"]:raise ValueError("asset hash")
            ink,mask,meta=raster(raw)
            im[q.name]=(ink,mask)
            metadata[q.name]=meta
    if set(im)!=set(names):raise ValueError("coverage")
    masks={k:im[k][1] for k in names}
    luma={k:im[k][0] for k in names}
    matrices={}
    for label,images in (("mask",masks),("luma",luma)):
        d=optical_distances(images,labels=names)
        matrices["optical_"+label]=norm(d[8:,:8])
        r=np.stack([images[k].ravel() for k in names])
        matrices["pixel_"+label]=norm(cdist(r[8:],r[:8]))
    c=[describe(masks[k]) for k in names]
    d=np.empty((3,56,8))
    for i,a in enumerate(c[8:]):
        for j,b in enumerate(c[:8]):
            s,m=correspondence(a,b,True)
            l,_=correspondence(a,b,False)
            d[:,i,j]=s,l,m
    for name,a in zip(("contour_spatial","contour_local","contour_amount"),d):
        matrices[name]=norm(a)
    t=[texture(*im[k]) for k in names]
    for i,name in enumerate(("hog_pooled","hog_registered","lbp")):
        x=np.stack([f[i] for f in t])
        matrices[name]=norm(cdist(x[8:],x[:8],"sqeuclidean"))
    matrices["texture_equal"]=norm((matrices["hog_pooled"]+matrices["lbp"])/2)
    return {"status":"FROZEN_IMAGE_ONLY","source_mapping_blob":SOURCE_BLOB,"archive_sha256":FUMPERED_SHA,
            "reference_labels":REF,"target_labels":TEST,"asset_metadata":metadata,
            "matrices":{k:{"sha256":matrix_hash(v),"values":v.tolist()} for k,v in matrices.items()},
            "behavioral_arrays_opened":0,"protected_outcomes_read":False,"independent_qualified":False}

def main(dest):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.zip"
        retrieve(URL,p,FUMPERED_SIZE,"sha256",FUMPERED_SHA)
        out=prescore(p)
    Path(dest).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
