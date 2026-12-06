"""Directional partial native ink loss under linear rendering.

Exact identity-render water filling; general convex projected optimization with
Frank-Wolfe dual lower bound and feasible upper bound. Arbitrary attenuation is
an adversarial relaxation, not a calibrated model of visual masking.
"""
import numpy as np
from scipy.ndimage import gaussian_filter


def cap_simplex(v,cap,budget):
    """Euclidean projection using piecewise-linear box-simplex breakpoints."""
    if budget<=0:return np.zeros_like(v)
    mask=cap>0;x=v[mask];c=cap[mask];z=np.clip(x,0,c);f0=float(z.sum());out=np.zeros_like(v)
    if f0<=budget:out[mask]=z;return out
    enter=x-c;starts=enter>0;ends=x>0
    pos=np.r_[0.,enter[starts],x[ends]];changes=np.r_[-np.sum((x>0)&(x<=c)), -np.ones(starts.sum()),np.ones(ends.sum())]
    order=np.argsort(pos,kind='stable');pos=pos[order];slope=np.cumsum(changes[order]);values=np.r_[f0,f0+np.cumsum(slope[:-1]*np.diff(pos))]
    crossing=np.flatnonzero((values[1:]<=budget)&(slope[:-1]<0))
    if not len(crossing):raise ValueError('projection breakpoint failure')
    k=int(crossing[0]);lam=pos[k]+(values[k]-budget)/(-slope[k]);z=np.clip(x-lam,0,c)
    if z.sum()>budget:z*=budget/z.sum()  # numerical feasibility only
    out[mask]=z;return out


def waterfill(excess,budget):
    """Remove highest excess first to minimize remaining squared difference."""
    x=np.maximum(excess,0.);budget=min(float(budget),float(x.sum()))
    if budget<=0:return np.zeros_like(x)
    if budget>=x.sum():return x.copy()
    v=np.sort(x.ravel())[::-1];s=np.cumsum(v);k=np.arange(1,len(v)+1)
    levels=(s-budget)/k;valid=np.flatnonzero(levels>=np.r_[v[1:],0.])
    level=max(0.,float(levels[valid[0]]));return np.maximum(x-level,0.)


def exact_identity(a,b,ba,bb):
    d=a-b;u=waterfill(d,ba);v=waterfill(-d,bb);r=d-u+v
    return {'lower':float(r.ravel()@r.ravel()),'upper':float(r.ravel()@r.ravel()),'removed_a':float(u.sum()),'removed_b':float(v.sum()),'iterations':0,'gap':0.},u,v


def linear_min(g,cap,budget):
    """Exact bounded fractional knapsack for the dual linear subproblem."""
    ix=np.flatnonzero((g.ravel()<0)&(cap.ravel()>0));order=ix[np.argsort(g.ravel()[ix],kind='stable')]
    c=cap.ravel()[order];z=np.zeros(g.size);z[order]=np.clip(budget-(np.cumsum(c)-c),0,c)
    return z.reshape(g.shape)


def solve(a,b,ba,bb,forward,adjoint,lipschitz=2.,max_iter=250,abs_gap=1e-8,rel_gap=1e-5):
    a,b=np.asarray(a,float),np.asarray(b,float)
    if a.shape!=b.shape or np.any(a<0) or np.any(b<0) or not np.isfinite(a).all() or not np.isfinite(b).all() or not np.isfinite([ba,bb,lipschitz]).all() or min(ba,bb)<0 or lipschitz<=0:raise ValueError('invalid attenuation problem')
    ba=min(float(ba),float(a.sum()));bb=min(float(bb),float(b.sum()));d=a-b
    _,x,y=exact_identity(a,b,ba,bb);zx,zy=x.copy(),y.copy();t=1.;best=None;lower=0.
    for iteration in range(max_iter+1):
        residual=forward(d-x+y);f=.5*float(np.vdot(residual,residual));g=adjoint(residual)
        if best is None or f<best[0]:best=(f,x.copy(),y.copy())
        sa=linear_min(-g,a,ba);sb=linear_min(g,b,bb)
        # Convex first-order inequality supplies a globally valid lower bound.
        dual=f+float(np.vdot(-g,sa-x)+np.vdot(g,sb-y));lower=max(lower,dual,0.)
        if best[0]-lower<=abs_gap+rel_gap*best[0] or iteration==max_iter:break
        gz=adjoint(forward(d-zx+zy));nx=cap_simplex(zx+gz/lipschitz,a,ba);ny=cap_simplex(zy-gz/lipschitz,b,bb)
        nt=(1+np.sqrt(1+4*t*t))/2
        zx=nx+(t-1)/nt*(nx-x);zy=ny+(t-1)/nt*(ny-y);x,y=nx,ny;t=nt
    f,x,y=best
    if x.sum()>ba+1e-8 or y.sum()>bb+1e-8 or np.any(x<0) or np.any(y<0) or np.any(x>a+1e-10) or np.any(y>b+1e-10):raise ValueError('infeasible attenuation witness')
    if lower>f+1e-8*max(1.,f):raise ValueError('dual above feasible upper')
    lower=min(lower,f)
    return {'lower':2*lower,'upper':2*f,'removed_a':float(x.sum()),'removed_b':float(y.sum()),'iterations':iteration,'gap':2*(f-lower)},x,y


def gaussian(a,b,ba,bb,sigma,**kw):
    if sigma==0:return exact_identity(a,b,ba,bb)
    def blur(x):return gaussian_filter(x,sigma,mode='constant',cval=0.)
    # Symmetric normalized convolution with zero extension has L2 operator norm <=1.
    return solve(a,b,ba,bb,blur,blur,lipschitz=2.,**kw)


def native_l1(a_area,b_area,intersection,ba,bb):
    if min(a_area,b_area,intersection,ba,bb)<0 or intersection>min(a_area,b_area)+1e-10:raise ValueError('invalid area')
    return max(0.,a_area-intersection-ba)+max(0.,b_area-intersection-bb)


def displacement_norm_bound(perimeter,shift,scale):
    """Coverage L2 change bound from BV translation and pixel integration."""
    if min(perimeter,shift,scale)<0:raise ValueError('invalid displacement')
    return scale*np.sqrt(perimeter*shift)


def continuous_minimum(sample_results,covering_radius,perimeter_a,perimeter_b,scale):
    """Bounds on minimum squared residual over a covered shift domain.

    For fixed removal budgets, clip a feasible removal to changed coverage;
    visible-ink difference is nonexpansive. Apply L2 triangle inequality.
    covering_radius is the maximum displacement of each glyph from a sampled
    pair; pass perimeter=0 for an unshifted hypothesis.
    """
    if not sample_results:raise ValueError('empty position grid')
    delta=displacement_norm_bound(perimeter_a,covering_radius,scale)+displacement_norm_bound(perimeter_b,covering_radius,scale)
    lo=min(np.sqrt(max(0.,q['lower'])) for q in sample_results);hi=min(q['upper'] for q in sample_results)
    return {'lower':float(max(0.,lo-delta)**2),'upper':float(hi),'norm_uncertainty':float(delta)}
