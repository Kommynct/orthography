"""Exact-cost-pruned experimental copy of the pinned chain DP.

Original candidate order and accepted primitive equations are preserved.
Nonnegative error costs give a lower bound for impossible improvements.
This backend is not the independent reference.
"""
from __future__ import annotations
import math
import numpy as np
from description_models import (Primitive,describe_chain as original,_linear_coordinates,
    _curve_controls,_parameter,_evaluate,_smooth_joint_penalty,_terminal_axis_candidate)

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
    if not math.isfinite(error_weight) or error_weight<0:
        return original(chain,terminal_start,terminal_end,max_deviation,max_terminal_move,
                        error_weight,curve_cost,terminal_run,terminal_tolerance)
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
    penalties=[_smooth_joint_penalty(points,k) for k in knots]
    for ei in range(1,len(knots)):
        end=knots[ei]
        for si in range(ei-1,-1,-1):
            start=knots[si]
            if not math.isfinite(best[si]):
                continue
            penalty=penalties[si]
            if best[si]+1.+penalty+1e-9>=best[ei]:
                continue
            section=points[start:end+1]
            t=_parameter(section)
            free_start=start==0 and terminal_start
            free_end=end==n-1 and terminal_end
            def attempts():
                a,b=_linear_coordinates(section,free_start,free_end,max_terminal_move)
                yield "line",np.stack((a,b)),1.,0
                if end-start>=4 and best[si]+curve_cost+penalty+1e-9<best[ei]:
                    yield "quadratic",_curve_controls(section,t),curve_cost,0
                if free_start and best[si]+1.07+penalty+1e-9<best[ei]:
                    robust=_terminal_axis_candidate(section,True,terminal_run,terminal_tolerance)
                    if robust is not None:
                        controls,count=robust
                        yield "line",controls,1.07,count
                if free_end and best[si]+1.07+penalty+1e-9<best[ei]:
                    robust=_terminal_axis_candidate(section,False,terminal_run,terminal_tolerance)
                    if robust is not None:
                        controls,count=robust
                        yield "line",controls,1.07,-count
            for kind,controls,base_cost,terminal_count in attempts():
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
                if np.any(errors>limits+1e-9) or (terminal_count==0 and peak>max_deviation+1e-9):
                    continue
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
                if terminal_count==0 and peak>max_deviation+1e-9:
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
                total=best[si]+cost+penalty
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

