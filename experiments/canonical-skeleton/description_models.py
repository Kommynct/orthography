"""Identity-blind minimum-description geometric approximation of skeleton graphs.

A line uses fewer parameters than a curved primitive. Fit both under a
hard source-distance limit, then globally choose the cheapest decomposition
of each open skeleton chain. Keep graph junctions and closed counters.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from skimage.draw import line


@dataclass(frozen=True)
class Primitive:
    start: int
    end: int
    kind: str
    coordinates: np.ndarray
    cost: float
    max_error: float


def _linear_coordinates(points: np.ndarray, terminal_start: bool,
                        terminal_end: bool, terminal_move: float) -> tuple[np.ndarray, np.ndarray]:
    a, b = points[0].copy(), points[-1].copy()
    if len(points) >= 5 and (terminal_start or terminal_end):
        if terminal_start and terminal_end:
            origin=points.mean(axis=0)
            _,_,axes=np.linalg.svd(points-origin,full_matrices=False)
            direction=axes[0]
            projected=origin+((points-origin)@direction)[:,None]*direction
            if (np.linalg.norm(projected[0]-a)<=terminal_move and
                    np.linalg.norm(projected[-1]-b)<=terminal_move):
                a,b=projected[0],projected[-1]
        else:
            anchor=b if terminal_start else a
            _,_,axes=np.linalg.svd(points-anchor,full_matrices=False)
            direction=axes[0]
            if terminal_start:
                projected=anchor+np.dot(a-anchor,direction)*direction
                if np.linalg.norm(projected-a)<=terminal_move:
                    a=projected
            else:
                projected=anchor+np.dot(b-anchor,direction)*direction
                if np.linalg.norm(projected-b)<=terminal_move:
                    b=projected
    return a,b


def _curve_controls(points: np.ndarray, t: np.ndarray) -> np.ndarray:
    p0,p2=points[0],points[-1]
    weight=2*t*(1-t)
    reference=(1-t[:,None])**2*p0+t[:,None]**2*p2
    denom=float(weight@weight)
    control=((points-reference)*weight[:,None]).sum(axis=0)/max(denom,1e-10)
    return np.stack((p0,control,p2))


def _parameter(points: np.ndarray) -> np.ndarray:
    lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
    progress=np.concatenate(([0.],np.cumsum(lengths)))
    return progress/max(float(progress[-1]),1e-10)


def _evaluate(kind: str, coordinates: np.ndarray, t: np.ndarray) -> np.ndarray:
    if kind=="line":
        return (1-t[:,None])*coordinates[0]+t[:,None]*coordinates[1]
    if kind=="quadratic":
        return ((1-t[:,None])**2*coordinates[0]
                +2*t[:,None]*(1-t[:,None])*coordinates[1]
                +t[:,None]**2*coordinates[2])
    raise ValueError("unknown primitive")


def _smooth_joint_penalty(points: np.ndarray, index: int,
                          weight: float = 1.5, window: int = 4) -> float:
    """Charge for a new vertex unless the source itself has a sharp corner."""
    if index<=0 or index>=len(points)-1:
        return 0.0
    left=points[index]-points[max(0,index-window)]
    right=points[min(len(points)-1,index+window)]-points[index]
    norm=float(np.linalg.norm(left)*np.linalg.norm(right))
    if norm<1e-9:
        return 0.0
    angle=math.acos(float(np.clip(np.dot(left,right)/norm,-1.,1.)))
    return weight*max(0.,1.-angle/(math.pi/2))


def _terminal_axis_candidate(section: np.ndarray, at_start: bool,
                             terminal_run: float,
                             terminal_tolerance: float) -> tuple[np.ndarray, int] | None:
    """Describe a visible terminal ornament using the direction of its long core.

    Same construction for all identities; only degree-one endpoints qualify.
    Neither branch junctions nor broad interior curves can be discarded.
    """
    if terminal_run<=0 or terminal_tolerance<=0 or len(section)<9:
        return None
    points=section if at_start else section[::-1]
    distances=np.insert(np.cumsum(np.linalg.norm(
        np.diff(points,axis=0),axis=1)),0,0)
    span=min(terminal_run,.28*distances[-1])
    if span<3:
        return None
    trim=int(np.searchsorted(distances,span*.75,side="left"))
    if trim<2 or trim>=len(points)-6:
        return None
    inner=points[trim:]
    center=inner.mean(axis=0)
    _,_,axis=np.linalg.svd(inner-center,full_matrices=False)
    direction=axis[0]
    anchor=points[-1]
    original_tip=points[0]
    fitted_tip=anchor+np.dot(original_tip-anchor,direction)*direction
    if np.linalg.norm(fitted_tip-original_tip)>terminal_tolerance:
        return None
    if at_start:
        controls=np.stack((fitted_tip,anchor))
    else:
        controls=np.stack((anchor,fitted_tip))
    return controls,trim+1


def describe_chain(chain: list[tuple[int,int]], terminal_start: bool,
                   terminal_end: bool, max_deviation: float,
                   max_terminal_move: float, error_weight: float = 0.45,
                   curve_cost: float = 1.5,
                   terminal_run: float | None = None,
                   terminal_tolerance: float | None = None) -> list[Primitive]:
    """DP over every segment/primitive, complexity first, bounded fit error.

    The curve candidate has 1 additional fitted control point; a line is
    preferred whenever a small ornamental bend costs more than its fit loss.
    """
    if max_deviation<=0 or max_terminal_move<0 or curve_cost<=1:
        raise ValueError("invalid description length constraints")
    # Unspecified ornament settings inherit the generic permitted endpoint
    # mobility. Explicit zero still disables ornament removal.
    if terminal_run is None:
        terminal_run=4.0*max_terminal_move
    if terminal_tolerance is None:
        terminal_tolerance=max_terminal_move
    if terminal_run<0 or terminal_tolerance<0:
        raise ValueError("invalid terminal ornament limits")
    points=np.asarray(chain,dtype=np.float64)
    n=len(points)
    if n<2:
        return []
    # Candidate breakpoints are spaced by at most two raster pixels. Fit
    # errors are still computed against every ORIGINAL path pixel.
    knots=list(range(0,n,2))
    if knots[-1]!=n-1:
        knots.append(n-1)
    choices=[None]*len(knots)
    best=[math.inf]*len(knots)
    best[0]=0.
    for ei in range(1,len(knots)):
        end=knots[ei]
        for si in range(ei-1,-1,-1):
            start=knots[si]
            if not math.isfinite(best[si]):
                continue
            section=points[start:end+1]
            t=_parameter(section)
            free_start=start==0 and terminal_start
            free_end=end==n-1 and terminal_end
            a,b=_linear_coordinates(section,free_start,free_end,max_terminal_move)
            attempts=[("line",np.stack((a,b)),1.,0)]
            if end-start>=4:
                attempts.append(("quadratic",_curve_controls(section,t),curve_cost,0))
            if free_start:
                robust=_terminal_axis_candidate(section,True,terminal_run,terminal_tolerance)
                if robust is not None:
                    controls,count=robust
                    attempts.append(("line",controls,1.07,count))
            if free_end:
                robust=_terminal_axis_candidate(section,False,terminal_run,terminal_tolerance)
                if robust is not None:
                    controls,count=robust
                    attempts.append(("line",controls,1.07,-count))
            for kind,controls,base_cost,terminal_count in attempts:
                parameter=t
                if kind=="line" and terminal_count:
                    # A terminal ornament adds spurious arc length. Fit the
                    # long stem by perpendicular distance to its straight
                    # axis, not an arclength correspondence to the flourish.
                    direction=controls[1]-controls[0]
                    length_squared=float(direction@direction)
                    if length_squared<1e-10:
                        continue
                    parameter=np.clip(((section-controls[0])@direction)
                                      /length_squared,0.,1.)
                prediction=_evaluate(kind,controls,parameter)
                errors=np.linalg.norm(prediction-section,axis=1)
                peak=float(errors.max())
                limits=np.full(len(section),max_deviation)
                if terminal_count>0:
                    limits[:terminal_count]=max(max_deviation,terminal_tolerance)
                elif terminal_count<0:
                    limits[terminal_count:]=max(max_deviation,terminal_tolerance)
                if kind=="quadratic":
                    # Bézier handles may extend beyond the visible curve to
                    # represent a legitimate round bowl. Check dense evaluated
                    # geometry instead of unjustified control-point bounds.
                    dense=np.linspace(0.0,1.0,max(12,4*len(section)))
                    evaluated=_evaluate(kind,controls,dense)
                    reference=np.column_stack((
                        np.interp(dense,t,section[:,0]),
                        np.interp(dense,t,section[:,1])))
                    peak=max(peak,float(np.linalg.norm(evaluated-reference,axis=1).max()))
                if (np.any(errors>limits+1e-9)
                        or (terminal_count==0 and peak>max_deviation+1e-9)):
                    continue
                # A long quarter-arc can have only ~11% excess arclength.
                # Preserve broad curvature by its sagitta relative to chord,
                # ignoring only a bounded ornament near a TRUE endpoint.
                if kind=="line" and len(section)>=6:
                    core=(section[max(0,terminal_count-1):] if terminal_count>0
                          else section[:min(len(section),terminal_count+1)]
                          if terminal_count<0 else section)
                    if len(core)>=6:
                        chord_vector=core[-1]-core[0]
                        chord=float(np.linalg.norm(chord_vector))
                        length=float(np.linalg.norm(np.diff(core,axis=0),axis=1).sum())
                        if chord<1e-10:
                            continue
                        fractions=np.clip((core-core[0])@chord_vector
                                          /(chord*chord),0.0,1.0)
                        residual=core-core[0]-fractions[:,None]*chord_vector
                        sagitta=float(np.linalg.norm(residual,axis=1).max())
                        if (length>1.1*chord+max_deviation*.1
                                or sagitta>max(1.4,.09*chord)):
                            continue
                mean_square=float(np.mean((errors/limits)**2))
                cost=base_cost+error_weight*mean_square
                total=best[si]+cost+_smooth_joint_penalty(points,start)
                if total+1e-9<best[ei]:
                    best[ei]=total
                    choices[ei]=Primitive(start,end,kind,controls,cost,peak)
    if choices[-1] is None:
        raise ValueError("unable to describe connected skeleton chain")
    chosen=[]
    index=len(knots)-1
    knot_lookup={value:key for key,value in enumerate(knots)}
    while index>0:
        step=choices[index]
        chosen.append(step)
        index=knot_lookup[step.start]
    chosen.reverse()
    return chosen


def exact_pixels(kind: str, coordinates: np.ndarray, parameters: np.ndarray) -> np.ndarray:
    """Round the polynomial on the supplied binary64 inputs exactly, ties to even.

    This optional redraw path does not participate in fit selection. Every
    denominator of a finite binary float is a power of two, so their maximum
    is a common multiple. Keep integer numerators until the final rounding.
    """
    degree = {"line":1, "quadratic":2}.get(kind)
    p = np.asarray(coordinates,dtype=np.float64)
    t = np.asarray(parameters,dtype=np.float64)
    if (degree is None or p.shape!=(degree+1,2) or t.ndim!=1 or
            not np.isfinite(p).all() or not np.all((t>=0)&(t<=1))):
        raise ValueError("invalid primitive or redraw parameters")
    ratios = [float(v).as_integer_ratio() for v in p.ravel()]
    scale = max(d for _,d in ratios)
    coeff = [n*(scale//d) for n,d in ratios]
    result = np.empty((len(t),2),dtype=np.int64)
    for i,x in enumerate(t):
        u,d = float(x).as_integer_ratio()
        v = d-u
        denom = scale*d**degree
        for j in (0,1):
            if degree==1:
                numerator = v*coeff[j]+u*coeff[2+j]
            else:
                numerator = v*v*coeff[j]+2*u*v*coeff[2+j]+u*u*coeff[4+j]
            q,r = divmod(numerator,denom)
            result[i,j] = q+int(2*r>denom or (2*r==denom and q%2==1))
    return result


def rasterize(chain: list[tuple[int,int]], chosen: list[Primitive],
              shape: tuple[int,int], *, rounder=None) -> np.ndarray:
    result=np.zeros(shape,dtype=bool)
    for step in chosen:
        length=float(np.linalg.norm(np.diff(np.asarray(chain[step.start:step.end+1],
                                                  dtype=float),axis=0),axis=1).sum())
        count=max(2,int(math.ceil(length*2)))
        t=np.linspace(0.,1.,count)
        if rounder is None:
            sampled=_evaluate(step.kind,step.coordinates,t)
            rounded=np.rint(sampled).astype(int)
        else:
            rounded=rounder(step.kind,step.coordinates,t)
            if rounded.shape!=(count,2) or not np.issubdtype(rounded.dtype,np.integer):
                raise ValueError("invalid pixel indices")
        for (y0,x0),(y1,x1) in zip(rounded,rounded[1:]):
            rr,cc=line(int(y0),int(x0),int(y1),int(x1))
            if (rr.min()<0 or cc.min()<0 or rr.max()>=shape[0] or
                    cc.max()>=shape[1]):
                raise ValueError("geometric model escaped scoring canvas")
            result[rr,cc]=True
    return result


def summarize(chosen: list[Primitive]) -> dict:
    return {"primitives":len(chosen),
            "lines":sum(p.kind=="line" for p in chosen),
            "quadratics":sum(p.kind=="quadratic" for p in chosen),
            "description_cost":float(sum(p.cost for p in chosen)),
            "maximum_fit_error":max((p.max_error for p in chosen),default=0.)}
