"""Topology-checked centerline simplification at a viewing-scale tolerance.

Medial-axis thinning is not simplification. Remove subpixel *bending*
along degree-two chains, retaining junctions, terminals and closed cycles.
"""
from __future__ import annotations

import math
import numpy as np
from scipy import ndimage as ndi
from skimage.draw import line
from skimage.morphology import skeletonize


def topology(mask: np.ndarray) -> tuple[int, int]:
    solid = np.asarray(mask, dtype=bool)
    structure = np.ones((3, 3), dtype=np.uint8)
    components = ndi.label(solid, structure=structure)[1]
    counters = ndi.label(ndi.binary_fill_holes(solid) & ~solid,
                         structure=structure)[1]
    return components, counters


def _neighbors(p: tuple[int, int], pixels: set[tuple[int, int]]) -> list[tuple[int, int]]:
    y, x = p
    adjacent = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == dy == 0:
                continue
            q = (y+dy, x+dx)
            if q not in pixels:
                continue
            # Diagonal shortcut across an orthogonal step is not a separate branch.
            if dy and dx and ((y+dy, x) in pixels or (y, x+dx) in pixels):
                continue
            adjacent.append(q)
    return sorted(adjacent)


def _chains(mask: np.ndarray) -> tuple[list[list[tuple[int, int]]], set[tuple[int, int]]]:
    points = {tuple(int(v) for v in p) for p in np.argwhere(mask)}
    links = {p: _neighbors(p, points) for p in points}
    nodes = {p for p in points if len(links[p]) != 2}
    visited = set()
    chains = []

    def mark(a, b):
        visited.add((a,b) if a < b else (b,a))

    def is_visited(a, b):
        return ((a,b) if a < b else (b,a)) in visited

    for start in sorted(nodes):
        for neighbor in links[start]:
            if is_visited(start, neighbor):
                continue
            chain = [start, neighbor]
            mark(start, neighbor)
            last, current = start, neighbor
            while current not in nodes:
                choices = [p for p in links[current] if p != last
                           and not is_visited(current,p)]
                if not choices:
                    break
                nxt = choices[0]
                mark(current,nxt)
                chain.append(nxt)
                last,current=current,nxt
            chains.append(chain)

    # Closed cycles have no degree != 2 nodes.
    for start in sorted(points):
        for neighbor in links[start]:
            if is_visited(start, neighbor):
                continue
            chain = [start,neighbor]
            mark(start,neighbor)
            last,current=start,neighbor
            for _ in range(len(points)+1):
                choices = [p for p in links[current] if p != last
                           and not is_visited(current,p)]
                if not choices:
                    break
                nxt=choices[0]
                mark(current,nxt)
                chain.append(nxt)
                last,current=current,nxt
                if current==start:
                    break
            chains.append(chain)
    return chains, points


def _rdp_indices(points: np.ndarray, tolerance: float) -> list[int]:
    keep = {0, len(points)-1}
    pending = [(0, len(points)-1)]
    while pending:
        first,last = pending.pop()
        if last <= first+1:
            continue
        a,b=points[first],points[last]
        vector=b-a
        v2=float(vector@vector)
        others=points[first+1:last]
        if v2<1e-12:
            dist=np.linalg.norm(others-a,axis=1)
        else:
            t=np.clip((others-a)@vector/v2,0,1)
            dist=np.linalg.norm(others-a-t[:,None]*vector,axis=1)
        far=int(np.argmax(dist))+first+1
        if float(dist.max())>tolerance:
            keep.add(far)
            pending.extend(((first,far),(far,last)))
    return sorted(keep)


def _prune_subvisual_terminal_branches(mask: np.ndarray, limit: float) -> np.ndarray:
    """Remove only short endpoint-to-junction twigs, not cycles or isolated marks."""
    current=np.asarray(mask,dtype=bool).copy()
    if limit<=0:
        return current
    original_topology=topology(current)
    for _ in range(4):
        chains,points=_chains(current)
        degree={p:len(_neighbors(p,points)) for p in points}
        remove=set()
        for chain in chains:
            if chain[0]==chain[-1]:
                continue
            a,b=chain[0],chain[-1]
            tip=None
            if degree[a]==1 and degree[b]>=3:
                tip=chain[:-1]
            elif degree[b]==1 and degree[a]>=3:
                tip=chain[1:]
            if tip is None:
                continue
            distance=sum(float(np.linalg.norm(np.subtract(p,q)))
                         for p,q in zip(chain,chain[1:]))
            if distance<=limit:
                remove.update(tip)
        if not remove:
            break
        proposed=current.copy()
        for y,x in remove:
            proposed[y,x]=False
        if topology(proposed)!=original_topology:
            break
        current=proposed
    return current


def _straighten_terminal_wiggle(samples: np.ndarray, chain: list[tuple[int, int]],
                                 degree: dict[tuple[int, int], int],
                                 maximum_deviation: float, maximum_run: float) -> np.ndarray:
    """Approximate a small terminal flourish by its principal direction.

    Apply only to open terminal runs, not junctions or broad curved interiors.
    Bound all displacement in actual viewer-pixel units (converted by caller).
    """
    result=samples.copy()
    source=np.asarray(chain,dtype=np.float64)
    segment_lengths=np.linalg.norm(np.diff(source,axis=0),axis=1)
    total=float(segment_lengths.sum())
    if total<4 or maximum_deviation<=0 or maximum_run<=0:
        return result
    span=min(maximum_run,total*.32)
    if span<4:
        return result
    for reverse in (False,True):
        terminal=chain[-1] if reverse else chain[0]
        if degree.get(terminal,0)!=1:
            continue
        order=np.arange(len(chain)-1,-1,-1) if reverse else np.arange(len(chain))
        sequence=source[order]
        distances=np.insert(np.cumsum(np.linalg.norm(np.diff(sequence,axis=0),axis=1)),0,0)
        stop=int(np.searchsorted(distances,span,side="right"))
        if stop<5:
            continue
        region=order[:stop]
        points=result[region]
        center=points.mean(axis=0)
        _,_,vt=np.linalg.svd(points-center,full_matrices=False)
        direction=vt[0]
        projected=center+((points-center)@direction)[:,None]*direction
        displacement=np.linalg.norm(projected-points,axis=1)
        if float(displacement.max())>maximum_deviation:
            continue
        # Do not move the interior attachment, which is also part of a long arc.
        # Retain subpixel-straight boundary by blending the final two samples.
        projected[-1]=points[-1]
        projected[-2]=.5*(projected[-2]+points[-2])
        result[region]=projected
    return result


def simplify(skeleton: np.ndarray, tolerance: float,
             spur_tolerance: float = 0.0, terminal_deviation: float = 0.0,
             terminal_run: float = 0.0) -> np.ndarray:
    """Straighten small centerline wiggles; never collapse component/counter topology."""
    if tolerance <= 0:
        return np.asarray(skeleton,dtype=bool).copy()
    original=np.asarray(skeleton,dtype=bool)
    source=_prune_subvisual_terminal_branches(original,spur_tolerance)
    chains,points=_chains(source)
    degree={p:len(_neighbors(p,points)) for p in points}
    output=np.zeros_like(source)
    for chain in chains:
        if chain[0]==chain[-1] or len(chain)<4:
            samples=np.asarray(chain,dtype=np.float64)
        else:
            curve=np.asarray(chain,dtype=np.float64)
            direction=curve[-1]-curve[0]
            chord=float(np.linalg.norm(direction))
            steps=np.diff(curve,axis=0)
            length=float(np.linalg.norm(steps,axis=1).sum())
            if chord>1e-8:
                projections=np.clip(((curve-curve[0])@direction)/(chord*chord),0,1)
                deviation=float(np.linalg.norm(curve-curve[0]
                            -projections[:,None]*direction,axis=1).max())
            else:
                deviation=math.inf
            if deviation<=tolerance and length<=1.1*chord+tolerance:
                # Only an already near-straight stroke may become a straight line.
                samples=curve[[0,-1]]
            else:
                # Smooth high-frequency kinks while retaining broad continuous arcs.
                samples=ndi.gaussian_filter1d(curve,sigma=max(.5,tolerance),
                                             axis=0,mode="nearest")
                for index in (0,-1):
                    if degree[chain[index]]==1:
                        # A terminal is not an immutable ornament. Permit only a
                        # sub-visibility move toward the local coherent tangent.
                        shift=samples[index]-curve[index]
                        distance=float(np.linalg.norm(shift))
                        if distance>tolerance:
                            samples[index]=curve[index]+shift*tolerance/distance
                    else:
                        samples[index]=curve[index]
        if chain[0]!=chain[-1] and len(chain)>=6 and len(samples)==len(chain):
            samples=_straighten_terminal_wiggle(samples,chain,degree,
                                                 terminal_deviation,terminal_run)
        sampled=np.rint(samples).astype(int)
        for (y0,x0),(y1,x1) in zip(sampled,sampled[1:]):
            rr,cc=line(y0,x0,y1,x1)
            output[rr,cc]=True
    # Isolated pixels and exact shared junctions are retained.
    covered={point for chain in chains for point in chain}
    for y,x in points-covered:
        output[y,x]=True
    if not output.any() or topology(original)!=topology(output):
        return original.copy()
    return output


def _junction_direction_error(chain: list[tuple[int,int]],
                              step, terminal_start: bool,
                              terminal_end: bool) -> float:
    """Maximum rotation of a branch's outgoing tangent at a real junction."""
    controls=step.coordinates
    errors=[]
    if step.start==0 and not terminal_start:
        reference=np.subtract(chain[min(6,len(chain)-1)],chain[0])
        proposed=controls[1]-controls[0]
        errors.append((reference,proposed))
    if step.end==len(chain)-1 and not terminal_end:
        reference=np.subtract(chain[max(0,len(chain)-7)],chain[-1])
        proposed=controls[-2]-controls[-1]
        errors.append((reference,proposed))
    worst=0.0
    for reference,proposed in errors:
        denominator=float(np.linalg.norm(reference)*np.linalg.norm(proposed))
        if denominator<1e-10:
            return math.pi
        cos=float(np.clip(np.dot(reference,proposed)/denominator,-1.,1.))
        worst=max(worst,math.acos(cos))
    return worst


def minimum_description_skeleton(skeleton: np.ndarray, max_deviation: float,
                                 terminal_move: float, spur_tolerance: float = 0.0,
                                 curve_cost: float = 1.5,
                                 error_weight: float = 0.45,
                                 terminal_span: float = 0.0,
                                 terminal_tolerance: float = 0.0,
                                 model_trace: dict | None = None) -> np.ndarray:
    """Minimize lines/curves for every path, not special cases for glyph identities.

    Distance is measured against the original centerline. Preserve junction
    attachments and closed cycles. A failed topology/shape gate rejects the
    approximation rather than relaxing its thresholds.
    """
    import description_models

    original=np.asarray(skeleton,dtype=bool)
    if not original.any():
        return original.copy()
    source=_prune_subvisual_terminal_branches(original,spur_tolerance)
    chains,points=_chains(source)
    degree={p:len(_neighbors(p,points)) for p in points}
    output=np.zeros_like(source)
    if model_trace is not None:
        model_trace["chains"]=[]
    for chain in chains:
        if chain[0]==chain[-1] or len(chain)<5:
            for y,x in chain:
                output[y,x]=True
            continue
        end0=degree[chain[0]]==1
        end1=degree[chain[-1]]==1
        chain_trace={"start":chain[0],"end":chain[-1],
                     "length":len(chain),"terminal":[end0,end1],"steps":[]}
        if model_trace is not None:
            model_trace["chains"].append(chain_trace)
        fitted=description_models.describe_chain(
            chain,end0,end1,max_deviation,terminal_move,
            error_weight=error_weight,curve_cost=curve_cost,
            terminal_run=terminal_span,terminal_tolerance=terminal_tolerance)
        # Validate each primitive independently. A bad bowl fit cannot erase a
        # good stem fit on the same long, unbranched skeleton chain.
        all_points=np.asarray(chain,dtype=float)
        path_length=np.insert(np.cumsum(np.linalg.norm(
            np.diff(all_points,axis=0),axis=1)),0,0)
        local_terminal_span=min(terminal_span,.28*path_length[-1])
        # Raster centerlines can shift by one cell relative to fitted curves.
        # Retain an observer-scale fit bound, with quantization allowance.
        strict=max(1.4,.85*max_deviation+.75)
        for segment in fitted:
            piece=description_models.rasterize(chain,[segment],source.shape)
            section=chain[segment.start:segment.end+1]
            mask=np.zeros_like(source)
            for y,x in section:
                mask[y,x]=True
            source_distance=ndi.distance_transform_edt(~piece)
            output_distance=ndi.distance_transform_edt(~mask)
            accepted=True
            rejection=None
            for index,(y,x) in enumerate(section):
                full=index+segment.start
                is_terminal=((end0 and path_length[full]<=local_terminal_span)
                             or (end1 and path_length[-1]-path_length[full]<=local_terminal_span))
                limit=max(max_deviation,terminal_tolerance)+.75 if is_terminal else strict
                if source_distance[y,x]>limit:
                    accepted=False
                    rejection=f"source-to-model {source_distance[y,x]:.3f}>{limit:.3f} at {index}"
                    break
            if accepted:
                ys,xs=np.nonzero(piece)
                for y,x in zip(ys,xs):
                    near_terminal=((end0 and np.hypot(y-all_points[0,0],
                                                        x-all_points[0,1])<=local_terminal_span)
                                   or (end1 and np.hypot(y-all_points[-1,0],
                                                         x-all_points[-1,1])<=local_terminal_span))
                    bound=max(max_deviation,terminal_tolerance)+.75 if near_terminal else strict
                    if output_distance[y,x]>bound:
                        accepted=False
                        rejection=f"model-to-source {output_distance[y,x]:.3f}>{bound:.3f} at {(int(y),int(x))}"
                        break
            # Neighboring chains may belong to a single coherent curved
            # contour. Preserve their local tangent directions at junctions;
            # otherwise independent straightening turns a smooth cup into Y.
            if accepted and (not end0 or not end1):
                angle=_junction_direction_error(chain,segment,end0,end1)
                tolerance=math.radians(32 if segment.kind=="line" else 52)
                if angle>tolerance:
                    accepted=False
                    rejection=(f"junction tangent rotated {math.degrees(angle):.1f}"
                               f">{math.degrees(tolerance):.1f} degrees")
            if model_trace is not None:
                chain_trace["steps"].append({"kind":segment.kind,
                    "start":segment.start,"end":segment.end,
                    "cost":round(float(segment.cost),4),
                    "fit_error":round(float(segment.max_error),3),
                    "accepted":accepted,"rejection":rejection,
                    "source_ink":len(section),"model_ink":int(piece.sum())})
            if accepted:
                output |= piece
            else:
                output |= mask
    covered={p for chain in chains for p in chain}
    for y,x in points-covered:
        output[y,x]=True
    if not output.any() or topology(output)!=topology(original):
        if model_trace is not None:
            model_trace["fallback"]="topology"
        return original.copy()
    # A model may preserve topology while erasing an entire long stem.
    # Permit only short TRUE-terminal moves, not loss of core geometry.
    protected=source.copy()
    global_terminal_span=max(3.0,terminal_span,terminal_move*2)
    for chain in chains:
        path_steps=np.asarray(chain,dtype=float)
        max_core_exemption=min(global_terminal_span,
                                .28*float(np.linalg.norm(np.diff(path_steps,axis=0),axis=1).sum()))
        for forward in (True,False):
            ordered=chain if forward else chain[::-1]
            if degree[ordered[0]]!=1 or len(ordered)<2:
                continue
            walked=0.0
            for i,point in enumerate(ordered):
                if i:
                    walked+=float(np.linalg.norm(np.subtract(point,ordered[i-1])))
                if walked>max_core_exemption:
                    break
                protected[point]=False
    forward_distance=ndi.distance_transform_edt(~output)
    backward_distance=ndi.distance_transform_edt(~source)
    strict_limit=max(1.4,0.85*max_deviation+.75)
    output_protected=output.copy()
    yy,xx=np.ogrid[:output.shape[0],:output.shape[1]]
    for chain in chains:
        path_steps=np.asarray(chain,dtype=float)
        length=float(np.linalg.norm(np.diff(path_steps,axis=0),axis=1).sum())
        radius=min(global_terminal_span,.28*length)
        for endpoint in (chain[0],chain[-1]):
            if degree[endpoint]!=1:
                continue
            y,x=endpoint
            output_protected &= (yy-y)**2+(xx-x)**2>radius**2
    distances={"source_core_to_model":
                    float(forward_distance[protected].max()) if protected.any() else 0.,
               "source_to_model":float(forward_distance[source].max()),
               "model_core_to_source":
                    float(backward_distance[output_protected].max()) if output_protected.any() else 0.,
               "model_to_source":float(backward_distance[output].max())}
    if model_trace is not None:
        model_trace["fidelity"]=distances
    if (max(distances["source_core_to_model"],distances["model_core_to_source"])>strict_limit
            or max(distances["source_to_model"],distances["model_to_source"])
               >max(max_deviation,terminal_tolerance)+0.75):
        if model_trace is not None:
            model_trace["fallback"]="fidelity"
        return original.copy()
    if model_trace is not None:
        model_trace["fallback"]=None
    return output


def equivariant_thinning(solid: np.ndarray, tolerance: float,
                         spur_tolerance: float = 0.0,
                         terminal_deviation: float = 0.0,
                         terminal_run: float = 0.0,
                         model_max_deviation: float | None = None,
                         model_terminal_move: float = 0.0,
                         model_curve_cost: float = 1.5,
                         model_error_weight: float = 0.45,
                         model_terminal_tolerance: float = 0.0,
                         model_trace: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Thin in canonical D4 orientation, avoiding orientation-specific thinning bias."""
    source=np.asarray(solid,dtype=bool)
    if source.shape[0]!=source.shape[1]:
        raise ValueError("canonical binary image must be square")
    best_key=None
    chosen=None
    for mirrored in (False,True):
        base=np.fliplr(source) if mirrored else source
        for quarter_turns in range(4):
            view=np.rot90(base,quarter_turns)
            key=np.packbits(view.reshape(-1)).tobytes()
            if best_key is None or key<best_key:
                best_key,chosen=key,(view.copy(),mirrored,quarter_turns)
    canonical,mirrored,quarter_turns=chosen
    raw=skeletonize(canonical)
    if model_max_deviation is None:
        simplified=simplify(raw,tolerance,spur_tolerance,
                            terminal_deviation,terminal_run)
    else:
        simplified=minimum_description_skeleton(
            raw,model_max_deviation,model_terminal_move,spur_tolerance,
            curve_cost=model_curve_cost,error_weight=model_error_weight,
            terminal_span=terminal_run,
            terminal_tolerance=model_terminal_tolerance,
            model_trace=model_trace)

    def undo(mask):
        aligned=np.rot90(mask,-quarter_turns)
        return (np.fliplr(aligned) if mirrored else aligned).copy()

    return undo(raw),undo(simplified)
