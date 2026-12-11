"""Experimental structural correspondence and local repulsion guidance.

All geometry is identity-blind. Scores are engineering proxies, not validated
estimates of human confusion or evidence of orthography superiority.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment

import skeleton_geometry


def _fit_canvas(mask: np.ndarray, scale: float) -> np.ndarray:
    if scale == 1:
        return np.asarray(mask, dtype=bool)
    h, w = mask.shape
    scaled = ndi.zoom(mask.astype(np.float32), scale, order=1) > .45
    output = np.zeros((h, w), dtype=bool)
    hh, ww = min(h, scaled.shape[0]), min(w, scaled.shape[1])
    ys = max(0, (scaled.shape[0]-hh)//2)
    xs = max(0, (scaled.shape[1]-ww)//2)
    yo = (h-hh)//2
    xo = (w-ww)//2
    output[yo:yo+hh, xo:xo+ww] = scaled[ys:ys+hh, xs:xs+ww]
    return output


def _shift(mask: np.ndarray, dy: int, dx: int) -> np.ndarray:
    h, w = mask.shape
    out = np.zeros_like(mask)
    y0, y1 = max(0, -dy), h-max(0, dy)
    x0, x1 = max(0, -dx), w-max(0, dx)
    if y1 > y0 and x1 > x0:
        out[y0+dy:y1+dy, x0+dx:x1+dx] = mask[y0:y1, x0:x1]
    return out


def _unit(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=np.float64)
    return values / max(1.e-12, float(np.linalg.norm(values)))


def align(reference: np.ndarray, other: np.ndarray, cfg: dict) -> tuple[np.ndarray, dict]:
    """Find best D4/scale/translation correspondence in reference coordinates.

    Alignment is symmetric only in the underlying shape-comparison contract;
    here its orientation is intentionally anchored to the glyph being edited.
    """
    reference = np.asarray(reference, dtype=bool)
    other = np.asarray(other, dtype=bool)
    if reference.shape != other.shape or not reference.any() or not other.any():
        raise ValueError("nonempty matching skeleton arrays required")
    sigma = float(cfg.get("skeleton_softness", 1.4))
    radius = int(cfg.get("skeleton_translation_tolerance_px", 1))
    if radius < 0 or radius > 4:
        raise ValueError("invalid alignment translation radius")
    ref = _unit(ndi.gaussian_filter(reference.astype(float), sigma).ravel())
    best = (-math.inf, None, None)
    scales = tuple(cfg.get("scale_factors", [1]))
    for flip in ((False, True) if cfg.get("reflect_invariant", False) else (False,)):
        base = np.fliplr(other) if flip else other
        for rot in (range(4) if cfg.get("rotate_invariant", False) else (0,)):
            rotated = np.rot90(base, rot)
            for scale in scales:
                candidate = _fit_canvas(rotated, float(scale))
                if not candidate.any():
                    continue
                blurred_base = ndi.gaussian_filter(candidate.astype(float), sigma)
                for dy in range(-radius, radius+1):
                    for dx in range(-radius, radius+1):
                        blurred = _shift(blurred_base, dy, dx)
                        score = float(ref @ _unit(blurred.ravel()))
                        if score > best[0]+1.e-10:
                            best = (score, _shift(candidate, dy, dx), {
                                "reflection": flip, "rotation_quarters": rot,
                                "scale": float(scale), "translation_yx": [dy, dx]})
    if best[1] is None:
        raise ValueError("alignment found no candidate")
    return best[1], {**best[2], "aligned_similarity": round(best[0], 6)}


def landmarks(mask: np.ndarray) -> dict:
    mask = np.asarray(mask, dtype=bool)
    if not mask.any():
        raise ValueError("empty skeleton")
    points = {tuple(map(int, p)) for p in np.argwhere(mask)}
    degrees = {point: len(skeleton_geometry._neighbors(point, points))
               for point in points}
    endpoints = np.asarray([p for p in sorted(points) if degrees[p] == 1],
                           dtype=np.float64).reshape(-1, 2)
    junctions = np.zeros_like(mask, dtype=bool)
    for point, degree in degrees.items():
        if degree >= 3:
            junctions[point] = True
    labels, count = ndi.label(junctions, np.ones((3,3), dtype=np.uint8))
    centers = []
    for index in range(1, count+1):
        centers.append(np.mean(np.argwhere(labels == index), axis=0))
    chains, _ = skeleton_geometry._chains(mask)
    return {"endpoints": endpoints,
            "junctions": np.asarray(centers, dtype=float).reshape(-1,2),
            "components_and_counters": skeleton_geometry.topology(mask),
            "branch_lengths": sorted(
                [float(np.linalg.norm(np.diff(np.asarray(path, dtype=float),
                                             axis=0), axis=1).sum())
                 for path in chains], reverse=True),
            "total_length": int(mask.sum())}


def _match_points(one: np.ndarray, two: np.ndarray, diagonal: float) -> dict:
    """Optional bipartite landmark correspondence, including unmatched nodes."""
    n, m = len(one), len(two)
    if not n and not m:
        return {"matched": 0, "unmatched": 0, "mean_normalized_distance": 0.}
    if not n or not m:
        return {"matched": 0, "unmatched": n+m, "mean_normalized_distance": None}
    distance = np.linalg.norm(one[:,None,:]-two[None,:,:], axis=2)/diagonal
    row, col = linear_sum_assignment(distance)
    return {"matched": int(len(row)), "unmatched": int(n+m-2*len(row)),
            "mean_normalized_distance": float(distance[row, col].mean())}


def compare_skeletons(a: np.ndarray, b: np.ndarray, cfg: dict) -> dict:
    """Correspondence, stable unmatched structure and local perceptual margins."""
    aligned, transform = align(a, b, cfg)
    a = np.asarray(a, dtype=bool)
    ds_to_b = ndi.distance_transform_edt(~aligned)
    ds_to_a = ndi.distance_transform_edt(~a)
    distances = np.concatenate((ds_to_b[a], ds_to_a[aligned]))
    # Counts and distances are reported rather than assumed to predict readers.
    short = float(cfg.get("distinguishing_distance_px", 2.0))
    missing = np.concatenate((ds_to_b[a] > short, ds_to_a[aligned] > short))
    structural_a, structural_b = landmarks(a), landmarks(aligned)
    diagonal = float(np.linalg.norm(a.shape))
    return {
        "alignment": transform,
        "mean_symmetric_distance_px": round(float(distances.mean()), 4),
        "p95_symmetric_distance_px": round(float(np.percentile(distances, 95)), 4),
        "distinguishing_fraction": round(float(missing.mean()), 5),
        "shared_fraction": round(float(1.0-(distances > 1.0).mean()), 5),
        "endpoints": _match_points(structural_a["endpoints"],
                                   structural_b["endpoints"], diagonal),
        "junctions": _match_points(structural_a["junctions"],
                                   structural_b["junctions"], diagonal),
        "topology_a": list(structural_a["components_and_counters"]),
        "topology_b": list(structural_b["components_and_counters"]),
        "branch_lengths_a": [round(x,2) for x in structural_a["branch_lengths"][:8]],
        "branch_lengths_b": [round(x,2) for x in structural_b["branch_lengths"][:8]],
    }


def inventory_pairs(signatures: dict, pair_scores: dict[str, float],
                    cfg: dict, count: int = 16) -> dict:
    """Pairwise evidence at all native-equivalent sizes; no ranked-pair overrides."""
    ordered = sorted(pair_scores, key=lambda p: (-pair_scores[p], p))
    sizes = cfg["skeleton_observer_sizes_px"]
    rows = []
    for pair in ordered[:count]:
        observed = [compare_skeletons(a, b, cfg)
                    for a, b in zip(signatures[pair[0]]["masks"],
                                    signatures[pair[1]]["masks"])]
        details = [{"native_size_px": size, **record}
                   for size, record in zip(sizes, observed)]
        fractions = [row["distinguishing_fraction"] for row in details]
        rows.append({"pair": pair, "composite_similarity": round(pair_scores[pair], 6),
                     "scales": details,
                     "weakest_scale_px": int(sizes[int(np.argmin(fractions))]),
                     "minimum_distinguishing_fraction": round(min(fractions), 5),
                     "cross_scale_range": round(max(fractions)-min(fractions), 5)})
    return {"method": "diagnostic skeleton correspondence and feature survival",
            "human_validated": False, "pairs": rows}


def repulsion_guidance(model: np.ndarray | list[np.ndarray],
                       opponent: np.ndarray | list[np.ndarray],
                       source_raster: np.ndarray, cfg: dict) -> dict:
    """Prefer reliable distinguishing features over displacing common geometry.

    Compare every available viewing scale. Extend existing distinguishing
    structure when possible; otherwise examine the ambiguous common core.
    Direction pairs are symmetric, and full-inventory screening chooses whether
    any admissible displacement actually improves separation.
    """
    models = model if isinstance(model,list) else [model]
    opponents = opponent if isinstance(opponent,list) else [opponent]
    if len(models)!=len(opponents) or not models:
        raise ValueError("viewing scales must correspond")
    center_index=len(models)//2
    middle=np.asarray(models[center_index],dtype=bool)
    aligned_views=[]
    specifications=[]
    for a,b in zip(models,opponents):
        aligned,spec=align(a,b,cfg)
        aligned_views.append(aligned)
        specifications.append(spec)
    ys,xs=np.nonzero(middle)
    if len(xs)<3:
        raise ValueError("insufficient skeleton for directed proposal")
    center=np.array([ys.mean(),xs.mean()])
    yy,xx=np.indices(middle.shape)
    radial=np.hypot(yy-center[0],xx-center[1])
    unique=np.minimum.reduce([ndi.distance_transform_edt(~v)
                               for v in aligned_views])
    unique*=middle
    robust_unique=unique*(1+radial/(radial.max()+1.e-10))
    if float(unique[middle].max())>cfg.get("distinguishing_distance_px",2.0):
        cy,cx=np.unravel_index(int(np.argmax(robust_unique)),middle.shape)
        selection="surviving-distinctive-feature"
    else:
        common=(ndi.gaussian_filter(middle.astype(float),1.25) *
                ndi.gaussian_filter(aligned_views[center_index].astype(float),1.25) *
                (1+radial/(radial.max()+1.e-10)))
        cy,cx=np.unravel_index(int(np.argmax(common)),middle.shape)
        selection="ambiguous-common-core"
    focus=np.array([float(cy),float(cx)])
    neighborhood=np.column_stack((ys,xs)).astype(float)
    nearby=neighborhood[np.linalg.norm(neighborhood-focus,axis=1)<=6]
    if len(nearby)>=3:
        _,_,axes=np.linalg.svd(nearby-nearby.mean(axis=0),full_matrices=False)
        tangent=_unit(axes[0])
    else:
        tangent=_unit(focus-center)
    if not np.any(tangent):
        tangent=np.array([1.,0.])
    normal=np.array([-tangent[1],tangent[0]])
    radial_direction=_unit(focus-center)
    if not np.any(radial_direction):
        radial_direction=np.array([1.,0.])
    if selection=="surviving-distinctive-feature":
        directions=(tangent,-tangent,normal,-normal)
    else:
        directions=(normal,-normal,radial_direction,-radial_direction)
    # Invert the same center_shape bbox/rescale rule used for the scored masks.
    # The high-resolution optical field must be used, not a nearest-neighbor
    # enlargement of thresholded target-size pixels.
    px = cfg["skeleton_observer_sizes_px"][len(cfg["skeleton_observer_sizes_px"])//2]
    blur = cfg["simplification_blurs"][len(cfg["simplification_blurs"])//2]
    filtered = ndi.gaussian_filter(source_raster,
                                  cfg["analysis_px"]*blur/px)
    foreground = np.argwhere(filtered > .18)
    low = foreground.min(axis=0)
    high = foreground.max(axis=0)+1
    shape = high-low
    scale = min((cfg["canonical_canvas"]-16)/float(shape[0]),
                (cfg["canonical_canvas"]-16)/float(shape[1]))
    normshape = np.maximum(1, np.rint(shape[::-1]*scale).astype(int))
    oy, ox = ((cfg["canonical_canvas"]-int(normshape[1]))//2,
              (cfg["canonical_canvas"]-int(normshape[0]))//2)
    native_y = float(low[0]+(cy-oy+.5)/scale)
    native_x = float(low[1]+(cx-ox+.5)/scale)
    h, w = source_raster.shape
    position = [400*native_x/w, 680-740*native_y/h]
    svg_directions = []
    for direction in directions:
        converted = _unit(np.array([direction[1]*400/w, -direction[0]*740/h]))
        svg_directions.append([float(converted[0]), float(converted[1])])
    return {"point_svg": position, "directions_svg": svg_directions,
            "alignment": specifications[center_index], "selection": selection,
            "scales":len(models), "point_normalized_yx": [cy, cx]}
