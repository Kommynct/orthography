"""Joint finite-response proposal and exact-vector transaction; no perceptual objective here."""
import numpy as np
from scipy.ndimage import map_coordinates
import shapely as S
from shapely.geometry import Polygon, MultiPolygon
from signed_region import polygonal, rings_of


def finite_trial(base, value_gradient, seed, radius=.5, steps=8):
    """Temporary native-area tensor; optimize the whole set, not separate identities."""
    lo=np.maximum(0.,base-radius)
    hi=np.minimum(1.,base+radius)
    x=base.copy()
    value,grad=value_gradient(x)
    if not np.isfinite(value) or not np.isfinite(grad).all() or grad.shape!=base.shape:
        raise ValueError('invalid proposal oracle')
    if not np.any(grad):
        rng=np.random.default_rng(seed)
        contrast=rng.normal(size=base.shape)
        contrast-=contrast.mean(axis=0,keepdims=True)
        trial=np.clip(x+radius*contrast/max(1.,float(np.abs(contrast).max())),lo,hi)
        v,d=value_gradient(trial)
        if np.isfinite(v) and v<value:
            x,value,grad=trial,v,d
    for _ in range(steps):
        if grad.shape!=base.shape or not np.isfinite(grad).all():
            raise ValueError('invalid proposal gradient')
        scale=float(np.abs(grad).max())
        if scale==0:
            break
        for j in range(8):
            trial=np.clip(x-radius*grad/(scale*2**j),lo,hi)
            v,d=value_gradient(trial)
            if np.isfinite(v) and v<value:
                x,value,grad=trial,v,d
                break
        else:
            break
    return x-base


def merit(score, state):
    v=tuple(float(x) for x in score(state))
    if not v or not np.isfinite(v).all():
        raise ValueError('invalid exact-set merit')
    return v


def exchange(native, state, value_gradient, score, admissible, seed):
    """One simultaneous proposal transaction, then one continuous boundary transaction."""
    state=tuple(state)
    if len(state)<2 or any(not g.is_valid for g in state):
        raise ValueError('invalid joint state')
    base=np.stack([native.render(g) for g in state])
    delta=finite_trial(base,value_gradient,seed)
    peak=float(np.abs(delta).max())
    best, best_score=state,merit(score,state)
    if peak>0:
        for points,triangles in native.meshes:
            fields=[map_coordinates(d,[points[:,1]-.5,points[:,0]-.5],order=1,mode='nearest',prefilter=False) for d in delta]
            for fraction in (.50,.25,.10):
                q=tuple(polygonal(g.union(native.region(points,triangles,v,peak*fraction)).difference(native.region(points,triangles,-v,peak*fraction))) for g,v in zip(state,fields))
                if any(not g.is_valid for g in q) or not admissible(state,q):
                    continue
                v=merit(score,q)
                if len(v)!=len(best_score):
                    raise ValueError('merit dimensions changed')
                if v<best_score:
                    best,best_score=q,v
    # Compute derivatives at the accepted block, then move all contours together.
    current=np.stack([native.render(g) for g in best])
    _,weight=value_gradient(current)
    if weight.shape!=current.shape or not np.isfinite(weight).all():
        raise ValueError('invalid boundary gradient')
    all_rings=[rings_of(g) for g in best]
    grad=[[[native.gradient(r,w) for r in part] for part in rs] for rs,w in zip(all_rings,weight)]
    scale=max((float(np.linalg.norm(v,axis=1).max()) for rs in grad for part in rs for v in part),default=0.)
    if scale>0:
        for j in range(8):
            h=.5/(scale*2**j)
            block=[]
            for rings,gs in zip(all_rings,grad):
                parts=[Polygon(p[0]-h*d[0],[r-h*v for r,v in zip(p[1:],d[1:])]) for p,d in zip(rings,gs)]
                g=MultiPolygon(parts) if len(parts)>1 else parts[0] if parts else Polygon()
                if not g.is_valid:
                    break
                block.append(polygonal(g.intersection(native.domain)))
            if len(block)!=len(best):
                continue
            q=tuple(block)
            if not admissible(best,q):
                continue
            v=merit(score,q)
            if len(v)!=len(best_score):
                raise ValueError('merit dimensions changed')
            if v<best_score:
                best,best_score=q,v
                break
    return best,best_score
