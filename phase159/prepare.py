"""Prepare Phase159's private response and ordinal geometry packet.
Only the pinned Phase158 source is opened. No response packet is published.
"""
import argparse, hashlib, io, struct, warnings, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.io import loadmat
from scipy.io.matlab._mio5 import MatFile5Reader
from scipy.ndimage import binary_fill_holes, binary_closing
from scipy.stats import rankdata

SHA = 'd955964c36804e72836598d866eca29fdf5a57dfbefffd1b263357a4a49336e4'
PREFIX = 'Zenodo - Drawing Paper/'
EXP3 = PREFIX + 'Exp 3 - Perceptual category membership/'
COLS = ['Trial','Shape_name','Cat_real','Cat_judgement','Cat_real_nr','Cat_judgement_nr','correct']
EX = ['bite','indentation','jagged','parts_curved','parts_jagged_few','parts_jagged_many','protrusion','twirl']

# Pinned-schema decoder retained from Phase158 (no generic MCOS interpretation).
def workspace(z,name,n,header):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Duplicate variable name "None" in stream.*')
        d=loadmat(io.BytesIO(z.read(EXP3+name)),squeeze_me=True,struct_as_record=False)
    data=d['__function_workspace__'].tobytes();assert data[:8]==b'\x00\x01IM\x00\x00\x00\x00'
    r=MatFile5Reader(io.BytesIO(b'\0'*124+data[:4]+data[8:]),struct_as_record=False,squeeze_me=True)
    r.initialize_read();r.read_file_header();fw=r.read_var_array(r.read_var_header()[0],True).MCOS['arr'][0]
    assert len(fw)==4+7*n
    m=fw[0].tobytes();h=struct.unpack_from('<10I',m);assert h==header and h[7]==len(m)
    assert m[40:96].rstrip(b'\0').split(b'\0')==[b'data',b'ndims',b'nrows',b'rownames',b'nvars',b'varnames',b'props',b'table']
    obj=np.frombuffer(m[h[4]:h[5]],'<u4').reshape(-1,6)
    assert np.array_equal(obj,np.array([[0]*6]+[[1,0,0,0,i,i] for i in range(1,n+1)]))
    a=np.frombuffer(m[h[5]:h[6]],'<u4');assert np.array_equal(a,np.array([0,0]+[x for i in range(n) for x in [7]+[v for j in range(7) for v in (j+1,1,7*i+j)]]))
    tables=[]
    for i in range(n):
        row=fw[2+7*i:9+7*i];assert row[1]==2 and row[2]==320 and np.size(row[3])==0
        assert len(row[0])==len(row[5])==row[4] and all(len(c)==320 for c in row[0])
        tables.append((list(row[5]),row[0]))
    return d,tables

def geometry(z):
    d,t=workspace(z,'idxs_used.mat',2,(3,8,96,128,128,200,384,408,0,0))
    assert t[0][0]==['idxs_all','names_all'] and t[1][0]==['idxs_all_s','names_all_s']
    idx,names=t[0][1];idx=idx.astype(int)
    assert set(map(tuple,idx))==set(map(tuple,d['idxs_all'])) and len(set(names))==len(set(map(tuple,idx)))==320
    assert all(np.bincount(idx[:,0],minlength=9)[1:]==40) and np.all((idx[:,1]>=1)&(idx[:,1]<=205))
    assert {str(n):tuple(v) for v,n in zip(*t[0][1])}=={str(n):tuple(v) for v,n in zip(*t[1][1])}
    cats=[next(n.split('_',2)[2] for v,n in zip(idx,names) if v[0]==c) for c in range(1,9)]
    assert cats==['bite','indent','jagged','p_curve','pjag_f','pjag_m','protr','twirl'] and all(n.split('_',2)[2]==cats[c-1] for (c,k),n in zip(idx,names))
    return idx,names,cats

def responses(z,names,cats,idx):
    d,t=workspace(z,'cat_membership_dat.mat',15,(3,8,96,128,128,512,1840,1968,0,0));refs=d['cat_membership_dat'];assert len(refs)==15
    order=[]
    for x in refs:
        a=x[0];assert a['s1']==b'MCOS' and a['s2']==b'table';v=a['arr'];assert len(v)==6 and list(v[:4])==[3707764736,2,1,1] and v[-1]==1;order.append(int(v[4]))
    assert sorted(order)==list(range(1,16))
    ix={str(n)+'.jpg':i for i,n in enumerate(names)};y=np.full((320,15),-1,int);code={}
    for k,i in enumerate(order):
        cols,data=t[i-1];assert cols==COLS;trial,ns,real,choice,rn,cn,correct=data
        assert np.array_equal(trial,np.arange(1,321)) and len(set(ns))==320 and set(ns)==set(ix)
        for n,r,c,r0,c0,ok in zip(ns,real,choice,rn,cn,correct):
            q=ix[n];assert r==cats[idx[q,0]-1] and c in cats and float(r0).is_integer() and float(c0).is_integer() and bool(ok)==(r==c)
            for a,b in [(r,int(r0)),(c,int(c0))]:
                if a in code:assert code[a]==b
                else:code[a]=b
            y[q,k]=cats.index(c)
    assert sorted(code.values())==list(range(8)) and np.all(y>=0)
    return y

def render(b,fill):
    im=np.asarray(Image.open(io.BytesIO(b)).convert('L'));m=im<128;y,x=np.nonzero(m);m=m[y.min():y.max()+1,x.min():x.max()+1]
    if fill:
        m=np.pad(m,8);f=binary_fill_holes(m)
        if f.sum()<3*m.sum():
            for k in (1,2,3):
                f=binary_fill_holes(binary_closing(m,iterations=k))
                if f.sum()>=3*m.sum():break
        if f.sum()<3*m.sum():return None
        y,x=np.nonzero(f);m=f[y.min():y.max()+1,x.min():x.max()+1]
    h,w=m.shape;hh,ww=[max(1,round(v*80/max(h,w))) for v in (h,w)]
    f=np.asarray(Image.fromarray(np.uint8(m)*255).resize((ww,hh),Image.Resampling.BOX),dtype=np.int32)
    out=np.zeros((96,96),dtype=np.int32);y=(96-hh)//2;x=(96-ww)//2;out[y:y+hh,x:x+ww]=f[::-1];return out

def main(source,output):
    with source.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    with zipfile.ZipFile(source) as z:
        idx,names,cats=geometry(z)
        y=responses(z,names,cats,idx)
        paths={Path(n).stem:n for n in z.namelist() if '/images_and_pts_variations/' in n and n.endswith('.jpg')};assert set(names)<=set(paths)
        valid=np.ones(320,bool);all_ranks=[]
        for fill in (False,True):
            ex=np.stack([render(z.read(PREFIX+'Exp 1 - Draw new Variations/images_exemplars/'+n+'.bmp'),fill) for n in EX]);r=[]
            for i,n in enumerate(names):
                im=render(z.read(paths[n]),fill)
                if im is None:valid[i]=False;r.append(np.zeros(8,np.uint8));continue
                ds=np.sum((ex-im)**2,axis=(1,2),dtype=np.int64)
                r.append(np.uint8(2*(rankdata(ds,method='average')-1)))
            all_ranks.append(np.stack(r))
    assert valid.sum()==319 and (y[valid]!=idx[valid,0,None]-1).sum()==689
    # byte layout: uint8 targets, variant indices, valid flags, row-major responses,
    # then doubled zero-based ranks for line and fill. Variant indices <=205.
    # Transfer packet private; no participant responses committed to Git.
    a=np.concatenate([idx[:,0]-1,idx[:,1],valid.astype(int),y.ravel(),all_ranks[0].ravel(),all_ranks[1].ravel()]).astype(np.uint8).tobytes()
    output.write_bytes(a)
    print('packet bytes',len(a),'sha256',hashlib.sha256(a).hexdigest(),'invalid',np.where(~valid)[0].tolist())
    print('response counts',np.bincount(y[valid].ravel(),minlength=8).tolist())
    print('line/fill doubled ranks',[(int(a.min()),int(a.max())) for a in all_ranks])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.source,a.output)
