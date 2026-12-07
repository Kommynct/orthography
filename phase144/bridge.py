"""Call existing Phase135 signed proposals / Phase118 shared-knot curves.
No production acceptance. All return diagnostic records; caller keeps geometry
unchanged. Existing independent guards are not replaced by shadow scores.
"""
import numpy as np
if __package__:
    from .set_risk import shadow
else:
    from set_risk import shadow


def signed(engine,gs,active,observers,count=4):
    # Existing Direct.patches proposes current-state coherent signed geometry.
    # Evaluate every complete-set alternative, not independent glyph scores.
    out=[]
    for i,j in active:
        for q in engine.patches(gs[i],count,gs[j] if j is not None else None):
            v=list(gs);v[i]=q
            out.append({'changed':[i],'shadow':shadow(gs,v,observers)})
    return out


def curve(gs,i,parameterization,delta,curve_regions,observers,tol=.00125):
    """Use existing shared-knot Parameterization.curves and adaptive region.
    Screen independent tessellations before the whole-set observer runs.
    """
    p=parameterization;delta=np.asarray(delta,float)
    if delta.shape!=p.x.shape or not np.isfinite(delta).all():raise ValueError('invalid free-curve step')
    out={}
    for t in (tol,tol/4):
        a=curve_regions.region(p.curves(p.x),t);b=curve_regions.region(p.curves(p.x+delta),t)
        if a.is_empty or b.is_empty or not a.is_valid or not b.is_valid or curve_regions.topology(a)!=curve_regions.topology(b):raise ValueError('infeasible topology')
        if any(not z.canvas.domain.covers(g) for z in observers for g in (a,b)):raise ValueError('extent')
        base=list(gs);base[i]=a;proposal=list(gs);proposal[i]=b
        out[str(t)]=shadow(base,proposal,observers)
    return out
