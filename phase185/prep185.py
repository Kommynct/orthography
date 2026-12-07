from pathlib import Path
import numpy as np
import hashlib
root=Path(__file__).resolve().parent
p=root.parent/'phase181/geometry181.npz'
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='2565b15508410f047f9a080b81b8925e0b7e6d6f911c369315cd882428dfb3cc'
a=np.load(p);e=np.arange(97)*224/96;k=np.arange(224);w=np.maximum(0,np.minimum(e[1:,None],k+1)-np.maximum(e[:-1,None],k))/(224/96)
assert np.max(abs(w.sum(1)-1))<1e-14
for name in ('clean','blur'):
    b=a[name]/a[name].max();r=w@b@w.T;assert r.shape==(2,26,96,96) and np.min(r)>=0 and np.max(r)<=1+1e-14
    assert np.max(abs(r.mean((2,3))-b.mean((2,3))))<1e-14
    for i,f in enumerate(('latin','braille')):
        path=root/f'{name}_{f}.f64';r[i].astype('<f8').tofile(path);print(path.name,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
