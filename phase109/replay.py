"""Compare stored parameter checkpoints, native area, and forward coverage at identical parameters."""
import json
from pathlib import Path
import numpy as np
import torch as T
from preview import Program,ROOT,CH
from robust import Robust
from crisp import Crisp
T.set_num_threads(2)
result={}
for k,cls,n,temp in [('109001',Program,5,.19),('109002',Robust,5,.19),('109003',Crisp,6,.23)]:
    d=ROOT/'phase109'/k; m=cls(int(k),k=n); z=np.load(d/'parameters.npz')
    with T.no_grad():
        for name,p in m.named_parameters():p.copy_(T.from_numpy(z[name]))
        imgs=[]
        for phase in (0,1):
            m.phase=phase;imgs.append(m.raster(True,.4,temp)[0].numpy())
        a=np.mean(imgs,axis=0).sum((1,2));sh,program=m.native()
    native=np.array([x.area for x in sh]);saved=np.array([x['ink_area'] for x in json.loads((d/'geometry.json').read_text())]);err=a-native
    result[k]={'native_replay_max_error':float(abs(native-saved).max()),'forward_native_mean_absolute_area_error':float(abs(err).mean()),'forward_native_max_absolute_area_error':float(abs(err).max()),'max_error_glyph':CH[abs(err).argmax()],'native_min_area':float(native.min()),'forward_min_area':float(a.min()),'per_glyph':{c:{'native':float(n),'forward':float(f),'error':float(e)} for c,n,f,e in zip(CH,native,a,err)}}
(ROOT/'phase109'/'replay.json').write_text(json.dumps(result,indent=2));print({k:{a:b for a,b in v.items() if a!='per_glyph'} for k,v in result.items()})
