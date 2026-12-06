"""Atomic typed JSON/NPZ checkpoint; no pickle or executable object loading."""
from hashlib import sha256
from importlib import metadata
from pathlib import Path
import json,os,sys
import numpy as np
import torch as T


def fingerprint():
    root=Path(__file__).resolve().parents[1];names=('phase110/contour_solver.py','phase110/checkpoint_io.py','phase110/optical_exchange.py','phase110/native_conditions.py','phase110/sequence_oracle.py','phase110/structural_admission.py','phase110/thin_feature.py','phase110/support_certificate.py','phase110/support_batch.py','phase110/route.py','phase110/route_accel.py','phase110/position_transport.py','phase110/identity_margin.py','phase110/general_graph.py','phase110/interior_topology.py','phase110/native_invariant.py','phase110/persistence.py','phase110/native_backbone.py','phase110/registration.py','phase110/path_registration.py','phase100/context.py','phase106/polygon_coverage.py','phase107/outline_controls.py')
    return {'python':sys.version,'packages':{n:metadata.version(n) for n in ('numpy','torch','scipy','shapely','fonttools')},'source':{n:sha256((root/n).read_bytes()).hexdigest() for n in names}}


def encode(x,arrays):
    if isinstance(x,(T.Tensor,np.ndarray)):
        k=f'a{len(arrays)}';arrays[k]=x.detach().cpu().numpy().copy() if isinstance(x,T.Tensor) else x.copy();return {'array':k,'tensor':isinstance(x,T.Tensor)}
    if isinstance(x,np.generic):return encode(x.item(),arrays)
    if x is None or isinstance(x,(str,int,float,bool)):return x
    if isinstance(x,dict):return {'dict':[[encode(k,arrays),encode(v,arrays)] for k,v in x.items()]}
    if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[encode(v,arrays) for v in x]}
    raise TypeError(type(x).__name__)


def decode(x,arrays):
    if not isinstance(x,dict):return x
    if set(x)=={'array','tensor'}:
        a=arrays.pop(x['array']);return T.from_numpy(a) if x['tensor'] else a
    if set(x)=={'dict'}:return {decode(k,arrays):decode(v,arrays) for k,v in x['dict']}
    if set(x)=={'tuple'}:return tuple(decode(v,arrays) for v in x['tuple'])
    if set(x)=={'list'}:return [decode(v,arrays) for v in x['list']]
    raise ValueError('invalid checkpoint tag')


def array_manifest(a):
    return {k:{'sha256':sha256(v.tobytes()).hexdigest(),'shape':list(v.shape),'dtype':str(v.dtype)} for k,v in a.items()}


def save(path,solver):
    path=Path(path);tmp=path.with_suffix('.tmp');a={};state=encode(solver.checkpoint(),a);manifest={'format':1,'fingerprint':fingerprint(),'state':state,'arrays':array_manifest(a)};a['manifest']=np.array(json.dumps(manifest,allow_nan=False,separators=(',',':')))
    with tmp.open('wb') as f:np.savez_compressed(f,**a);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)


def load(path,cls):
    with np.load(path,allow_pickle=False) as z:
        m=json.loads(str(z['manifest']));a={k:z[k].copy() for k in z.files if k!='manifest'}
    if m['format']!=1 or m['fingerprint']!=fingerprint():raise ValueError('checkpoint fingerprint mismatch')
    if m['arrays']!=array_manifest(a):raise ValueError('checkpoint array mismatch')
    for k,v in a.items():
        if v.dtype.kind not in 'biuf' or (v.dtype.kind=='f' and not np.isfinite(v).all()):raise ValueError('invalid checkpoint array')
    x=decode(m['state'],a)
    if a:raise ValueError('unused checkpoint arrays')
    s=cls.restore(x)
    if s.checked_at is not None and not 0<=s.checked_at<=s.step_id:raise ValueError('invalid checked step')
    if s.checked_at==s.step_id:
        calls=s.oracle.calls;fresh=s.oracle.evaluate(s.model.native());s.oracle.calls=calls
        if fresh['residuals']!=s.current['residuals'] or fresh['feasible']!=s.current['feasible'] or fresh['cuts']!=s.current['cuts'] or fresh['optical_cuts']!=s.current['optical_cuts']:raise ValueError('native checkpoint replay mismatch')
    return s
