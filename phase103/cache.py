"""Exact shared skeletal-path cache, scoped to single-process native evaluations."""
import sys,time,json
from pathlib import Path
from functools import lru_cache
from contextlib import contextmanager
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase102'))
from native_solver import Native,T
import latent

@contextmanager
def shared_paths():
    original=latent.path_features
    @lru_cache(maxsize=256)
    def stored(shape,data):
        p,w=original(np.frombuffer(data,dtype=np.bool_).reshape(shape).copy());p.flags.writeable=False;w.flags.writeable=False
        return p,w
    def cached(mask):
        m=np.asarray(mask,dtype=np.bool_,order='C');return stored(m.shape,m.tobytes())
    latent.path_features=cached
    try:yield stored
    finally:latent.path_features=original;stored.cache_clear()

def test():
    T.set_num_threads(1);n=Native(102);x=n.pack();rng=np.random.default_rng(103)
    direction=rng.choice([-1.,1.],size=x.shape);direction[n.offset[-2]:]=0;direction/=np.linalg.norm(direction)
    points=[x,x+.65*direction,x-.65*direction,x.copy()]
    t=time.perf_counter();plain=[n.eval(p) for p in points];base=time.perf_counter()-t
    t=time.perf_counter()
    with shared_paths() as c:
        fast=[n.eval(p) for p in points];info=c.cache_info()._asdict()
    dur=time.perf_counter()-t
    assert all(a is not None and b is not None and a==b for a,b in zip(plain,fast));out={'evaluations':len(points),'exact_residuals_per_evaluation':len(plain[0][0])*2,'max_residual_error':0.,'baseline_seconds':base,'cached_seconds':dur,'speedup':base/dur,'cache':info};print(json.dumps(out,indent=2));(Path(__file__).parent/'cache_validation.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':test()
