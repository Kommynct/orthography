"""Isolated, local-only geometry screening. Provisional diagnostic, not human validation."""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import io
import itertools
import json
import math
import random
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import cairosvg
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
import vector_proposals
import perceptual_analysis

HERE = Path(__file__).resolve().parent
NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{NS}}}{name}"
CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"
FILL = "#111111"


class InvalidGeometry(ValueError):
    pass


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_svg(path: Path) -> ET.ElementTree:
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    root = ET.fromstring(raw)
    return ET.ElementTree(root)


def groups(tree: ET.ElementTree) -> dict[str, ET.Element]:
    out = {}
    for g in tree.getroot().findall(f".//{Q('defs')}/{Q('g')}"):
        c = g.get("data-label")
        if c is not None:
            if c in out:
                raise InvalidGeometry(f"duplicate label {c}")
            out[c] = g
    if "".join(out) != CHARS:
        raise InvalidGeometry("expected exactly 36 ordered a-z/0-9 identities")
    return out


def verify_identity(tree: ET.ElementTree, reference: ET.ElementTree) -> None:
    orig = groups(reference)
    latest = groups(tree)
    for c in CHARS:
        for attr in ("id", "data-label", "data-storage-key", "data-equal-advance"):
            if latest[c].get(attr) != orig[c].get(attr):
                raise InvalidGeometry(f"identity or advance changed for {c}")
    original_case = [ET.tostring(g) for g in reference.getroot().findall(f".//{Q('defs')}/{Q('g')}") if g.get("data-upper-label")]
    candidate_case = [ET.tostring(g) for g in tree.getroot().findall(f".//{Q('defs')}/{Q('g')}") if g.get("data-upper-label")]
    if len(original_case) != 26 or candidate_case != original_case:
        raise InvalidGeometry("capitalization definitions changed")


def render(g: ET.Element, body_px: int = 120, phase: float = 0.0, padding: int = 0) -> np.ndarray:
    """Rasterize a glyph alone; glyph coordinates remain in its source 400x740 cell."""
    w = max(1, round(body_px * 400 / 600))
    h = max(1, round(body_px * 740 / 600))
    viewbox = "0 0 400 740"
    if padding:
        dx, dy = padding*400/w, padding*740/h
        viewbox = f"{-dx} {-dy} {400+2*dx} {740+2*dy}"
    root = ET.Element(Q("svg"), {"viewBox": viewbox,
                                "width": str(w+2*padding), "height": str(h+2*padding)})
    layer = ET.SubElement(root, Q("g"), {"transform": f"translate({phase*400/w:.5f} {680+phase*740/h:.5f}) scale(1 -1)"})
    for child in g:
        layer.append(copy.deepcopy(child))
    png = cairosvg.svg2png(bytestring=ET.tostring(root), output_width=w+2*padding, output_height=h+2*padding)
    alpha = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"), dtype=np.uint8)[:, :, 3]
    if alpha.max() < 32:
        raise InvalidGeometry(f"empty raster: {g.get('data-label')}")
    return alpha.astype(np.float32) / 255.0


def validate_ink_bounds(candidate: ET.Element, source: ET.Element, cfg: dict) -> None:
    """Do not gain score by adding ink that the scoring cell clips."""
    sizes = dict.fromkeys([cfg["analysis_px"], *cfg["native_sizes"]])
    for px in sizes:
        pad = math.ceil(px*(cfg["perturbation"]+max(cfg["fit_tolerances"])
                            +cfg["max_stroke"])/600)+4
        for phase in cfg["native_phases"]:
            footprints = []
            for glyph in (source, candidate):
                raster = render(glyph, px, phase, padding=pad)
                rows, cols = np.nonzero(raster)
                extent = (max(0, pad-int(rows.min())),
                          max(0, int(rows.max())-(raster.shape[0]-pad-1)),
                          max(0, pad-int(cols.min())),
                          max(0, int(cols.max())-(raster.shape[1]-pad-1)))
                edges = (raster[:pad], raster[-pad:],
                         raster[pad:-pad, :pad], raster[pad:-pad, -pad:])
                ink = tuple(float(edge.sum(dtype=np.float64)) for edge in edges)
                footprints.append((extent, ink))
            before, after = footprints
            if (any(a > b for a, b in zip(after[0], before[0]))
                    or any(a > b+1/255 for a, b in zip(after[1], before[1]))):
                raise InvalidGeometry(f"added clipped ink at {px}px phase {phase:g}")


def _glyph_topology(mask: np.ndarray) -> tuple[int, int]:
    solid = mask > 0.5
    connectivity = np.ones((3, 3), dtype=np.uint8)
    _, components = ndi.label(solid, structure=connectivity)
    holes = ndi.binary_fill_holes(solid) & ~solid
    _, counters = ndi.label(holes, structure=connectivity)
    return components, counters


def validate_contour_shape(candidate: ET.Element, source: ET.Element, cfg: dict) -> dict:
    """Conservative hard gate; never use transform-invariant likeness as source fidelity."""
    import vector_proposals
    old_parts, new_parts = list(source), list(candidate)
    if len(old_parts) != len(new_parts):
        raise InvalidGeometry("source contour primitives changed")
    for before, after in zip(old_parts, new_parts):
        if before.tag != after.tag:
            raise InvalidGeometry("source contour primitive type changed")
        original_attrs = {k: v for k, v in before.attrib.items() if k != "d"}
        candidate_attrs = {k: v for k, v in after.attrib.items() if k != "d"}
        if original_attrs != candidate_attrs:
            raise InvalidGeometry("source fill, stroke, or contour attributes changed")
        if before.tag == Q("path"):
            a = vector_proposals.parse_path(before.get("d", ""))
            b = vector_proposals.parse_path(after.get("d", ""))
            for command in ("M", "Z"):
                if sum(op == command for op, _ in a) != sum(op == command for op, _ in b):
                    raise InvalidGeometry("source contour subpaths changed")
        elif ET.tostring(before) != ET.tostring(after):
            raise InvalidGeometry("nonpath contour primitive changed")
    overlaps = []
    for px in (max(40, cfg["analysis_px"] // 2), cfg["analysis_px"]):
        old_mask = render(source, px)
        new_mask = render(candidate, px)
        before = old_mask > 0.5
        after = new_mask > 0.5
        if _glyph_topology(old_mask) != _glyph_topology(new_mask):
            raise InvalidGeometry(f"components or counters changed at {px}px")
        union = np.count_nonzero(before | after)
        overlap = np.count_nonzero(before & after) / max(1, union)
        overlaps.append(float(overlap))
        if overlap < cfg["min_direct_overlap"]:
            raise InvalidGeometry(f"direct unaligned contour overlap {overlap:.3f} below floor at {px}px")
    worst_native_change = 0.0
    for px in cfg["native_sizes"]:
        for phase in cfg["native_phases"]:
            before = render(source, px, phase)
            after = render(candidate, px, phase)
            change = float(np.abs(before - after).sum(dtype=np.float64)
                           / max(1e-8, before.sum(dtype=np.float64)))
            worst_native_change = max(worst_native_change, change)
            if change > cfg["max_native_pixel_change"]:
                raise InvalidGeometry(f"native source ink change {change:.3f} above ceiling at {px}px phase {phase:g}")
    return {"min_direct_overlap": min(overlaps), "max_native_pixel_change": worst_native_change}


def center_shape(mask: np.ndarray, canvas: int, occupied: int) -> np.ndarray:
    foreground = np.argwhere(mask > 0.18)
    if len(foreground) < 2:
        raise InvalidGeometry("vanishing after simplification")
    low = foreground.min(axis=0)
    high = foreground.max(axis=0) + 1
    clip = mask[low[0]:high[0], low[1]:high[1]]
    h, w = clip.shape
    scale = min(occupied / h, occupied / w)
    new_size = (max(1, round(w * scale)), max(1, round(h * scale)))
    im = Image.fromarray(np.clip(clip * 255, 0, 255).astype(np.uint8))
    im = im.resize(new_size, Image.Resampling.BILINEAR)
    out = np.zeros((canvas, canvas), dtype=np.float32)
    ny, nx = new_size[1], new_size[0]
    oy, ox = (canvas - ny) // 2, (canvas - nx) // 2
    out[oy:oy + ny, ox:ox + nx] = np.asarray(im, dtype=np.float32) / 255.0
    return out


def variants(array: np.ndarray, reflect: bool, rotate: bool, scales: tuple[float, ...]):
    for flip in ((False, True) if reflect else (False,)):
        v = np.fliplr(array) if flip else array
        for rot in ((0, 1, 2, 3) if rotate else (0,)):
            vr = np.rot90(v, rot)
            for sx in scales:
                for sy in scales:
                    if sx == sy == 1:
                        yield vr
                        continue
                    z = ndi.zoom(vr, (sy, sx), order=1)
                    r = np.zeros_like(array)
                    h, w = z.shape
                    h = min(h, r.shape[0]); w = min(w, r.shape[1])
                    dy = max(0, (z.shape[0] - h) // 2)
                    dx = max(0, (z.shape[1] - w) // 2)
                    r[(r.shape[0]-h)//2:(r.shape[0]+h)//2,
                      (r.shape[1]-w)//2:(r.shape[1]+w)//2] = z[dy:dy+h, dx:dx+w]
                    yield r


def legacy_canonical_skeleton_masks(mask: np.ndarray, cfg: dict) -> list[np.ndarray]:
    """Preserved 2026-12-10 high-resolution thinning, comparison only."""
    canvas=cfg["canonical_canvas"]
    result=[]
    for blur in (0.0,1.2,3.5):
        base=ndi.gaussian_filter(mask,blur) if blur else mask
        binary=center_shape((base>cfg["threshold"]).astype(np.float32),
                            canvas,canvas-16)>0.5
        result.append(skeletonize(binary))
    return result


def observer_skeleton_stages(mask: np.ndarray, cfg: dict,
                             model_traces: list[dict] | None = None) -> list[tuple[np.ndarray, np.ndarray]]:
    """Native-size visibility, then medial axis, then topology-preserving straightening."""
    import skeleton_geometry

    sizes=cfg["skeleton_observer_sizes_px"]
    blurs=cfg["simplification_blurs"]
    if len(sizes)!=len(blurs) or not sizes or any(px<=0 for px in sizes):
        raise ValueError("observer sizes and optical blur scales must correspond")
    canvas=cfg["canonical_canvas"]
    result=[]
    for observer_px,blur in zip(sizes,blurs):
        # Filter the source geometry at the optical scale corresponding to the
        # viewing size. Do not quantize to a tiny raster and upscale pixel steps.
        sigma=cfg["analysis_px"]*blur/observer_px
        visible=ndi.gaussian_filter(mask,sigma)
        solid=visible>cfg["threshold"]
        foreground=np.argwhere(solid)
        if len(foreground)<2:
            raise InvalidGeometry(f"feature vanished at {observer_px}px reading scale")
        span=float(np.max(np.ptp(foreground,axis=0)+1))*observer_px/cfg["analysis_px"]
        magnification=(canvas-16)/max(1.0,span)
        # Normalize the optically filtered grayscale mask BEFORE hard thresholding.
        # Early binarization converts subpixel boundary ripples into permanent steps.
        occupied=center_shape(visible.astype(np.float32),canvas,canvas-16)>cfg["threshold"]
        tolerance=cfg["skeleton_path_tolerance_native_px"]*magnification
        spur=cfg["skeleton_spur_tolerance_native_px"]*magnification
        terminal_dev=cfg["skeleton_terminal_deviation_native_px"]*magnification
        terminal_run=cfg["skeleton_terminal_run_native_px"]*magnification
        model_error=cfg["description_max_error_native_px"]*magnification
        model_terminal_move=cfg["description_terminal_move_native_px"]*magnification
        terminal_error=cfg["description_terminal_ornament_error_native_px"]*magnification
        trace={} if model_traces is not None else None
        skeleton,straight=skeleton_geometry.equivariant_thinning(
            occupied,tolerance,spur,terminal_dev,terminal_run,
            model_max_deviation=model_error,
            model_terminal_move=model_terminal_move,
            model_curve_cost=cfg["description_curve_cost"],
            model_error_weight=cfg["description_error_weight"],
            model_terminal_tolerance=terminal_error,
            model_trace=trace)
        if model_traces is not None:
            model_traces.append(trace)
        if not skeleton.any():
            raise InvalidGeometry("empty observer-scale skeleton")
        result.append((skeleton,straight))
    return result


def canonical_skeleton_masks(mask: np.ndarray, cfg: dict) -> list[np.ndarray]:
    """Only the optically filtered AND geometrically simplified skeletons."""
    return [simplified for _,simplified in observer_skeleton_stages(mask,cfg)]



def _translated_references(reference: np.ndarray, radius: int) -> np.ndarray:
    """Allow subpixel-at-native misalignment without relabeling geometric identities."""
    h,w=reference.shape
    vectors=[]
    for dy in range(-radius,radius+1):
        for dx in range(-radius,radius+1):
            shifted=np.zeros_like(reference)
            y0,y1=max(0,-dy),h-max(0,dy)
            x0,x1=max(0,-dx),w-max(0,dx)
            shifted[max(0,dy):h-max(0,-dy), max(0,dx):w-max(0,-dx)] = reference[y0:y1,x0:x1]
            norm=max(1e-10,float(np.linalg.norm(shifted)))
            vectors.append((shifted/norm).ravel())
    return np.stack(vectors,axis=1).astype(np.float32)


def _shape_descriptor_arrays(skeleton: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    arr=skeleton.astype(np.float32)
    filtered=ndi.gaussian_filter(arr,cfg["skeleton_softness"])
    original=filtered.ravel()
    original/=max(1e-10,np.linalg.norm(original))
    shifted=_translated_references(filtered,cfg["skeleton_translation_tolerance_px"])
    transformed=[]
    for v in variants(arr,cfg["reflect_invariant"],cfg["rotate_invariant"],
                      tuple(cfg["scale_factors"])):
        value=ndi.gaussian_filter(v,cfg["skeleton_softness"]).ravel()
        value/=max(1e-10,np.linalg.norm(value))
        transformed.append(value)
    return original,shifted,np.stack(transformed).astype(np.float32)


def describe(mask: np.ndarray, cfg: dict) -> dict:
    originals=[]
    translations=[]
    families=[]
    raw_translations=[]
    raw_families=[]
    pixel_counts=[]
    masks=[]
    raw_masks=[]
    for raw,minimum in observer_skeleton_stages(mask,cfg):
        original,shifted,transforms=_shape_descriptor_arrays(minimum,cfg)
        _,raw_shifted,raw_transforms=_shape_descriptor_arrays(raw,cfg)
        originals.append(original)
        translations.append(shifted)
        families.append(transforms)
        raw_translations.append(raw_shifted)
        raw_families.append(raw_transforms)
        pixel_counts.append(int(minimum.sum()))
        masks.append(minimum)
        raw_masks.append(raw)
    return {"original":originals,"shifted":translations,
            "variants":families,"pixels":pixel_counts,
            "raw_shifted":raw_translations,"raw_variants":raw_families,
            "masks":masks,"raw_masks":raw_masks}


def similarity(a: dict, b: dict, cfg: dict) -> float:
    """Compare modeled geometry; also guard against manufactured distinctness.

    If two raw centerlines are nearly identical, two different simplifications
    may not manufacture a lower similarity score by modeling artifacts.
    """
    value=0.0
    for ash,av,bsh,bv,ar,avraw,br,bvraw in zip(
            a["shifted"],a["variants"],b["shifted"],b["variants"],
            a["raw_shifted"],a["raw_variants"],b["raw_shifted"],b["raw_variants"]):
        value=max(value,float(np.max(bv@ash)),float(np.max(av@bsh)),
                  float(np.max(bvraw@ar)),float(np.max(avraw@br)))
    return min(1.0,value)


def signatures(tree: ET.ElementTree, cfg: dict) -> dict:
    return {c: describe(render(g, cfg["analysis_px"]), cfg) for c, g in groups(tree).items()}


def pair_scores(sig: dict, cfg: dict) -> dict[str, float]:
    return {a+b: similarity(sig[a], sig[b], cfg) for a, b in itertools.combinations(CHARS, 2)}


def native_descriptor(g: ET.Element, cfg: dict) -> list[np.ndarray]:
    """Native target-pixel rasters; no normalized shape alignment or font oracle."""
    desc=[]
    for px in cfg["native_sizes"]:
        for phase in cfg["native_phases"]:
            im=ndi.gaussian_filter(render(g, px, phase), cfg["native_blur"])
            v=im.ravel()
            v=v/max(1e-10,np.linalg.norm(v))
            desc.append(v)
    return desc


def native_similarity(a: list[np.ndarray], b: list[np.ndarray]) -> float:
    return float(max(np.vdot(x,y) for x,y in zip(a,b)))


def native_signatures(tree: ET.ElementTree, cfg: dict) -> dict:
    return {c:native_descriptor(g,cfg) for c,g in groups(tree).items()}


def composite_pairs(structural: dict, native: dict, cfg: dict) -> dict:
    ratio=cfg["collision_threshold"]/cfg["native_collision_threshold"]
    return {pair:max(structural[pair], native[pair]*ratio) for pair in structural}

def risk_ranking(pairs: dict[str, float], cfg: dict) -> list[dict]:
    """Inventory-relative proxy screening; not human probabilities."""
    ranked = sorted(pairs.items(), key=lambda item: (-item[1], item[0]))
    tail = max(1, math.ceil(len(ranked) * cfg.get("risk_tail_fraction", 0.10)))
    floor = cfg.get("risk_similarity_floor", 0.70)
    return [{"pair": pair, "similarity": score, "rank": i + 1,
             "grade": "fail" if i < tail and score >= floor else "screen"}
            for i, (pair, score) in enumerate(ranked)]


def risk_pairs(pairs: dict[str, float], cfg: dict) -> set[str]:
    return {row["pair"] for row in risk_ranking(pairs, cfg)
            if row["grade"] == "fail"}


def global_metrics(pairs: dict[str, float], cfg: dict) -> dict:
    limit = cfg["collision_threshold"]
    ranked = sorted(pairs.items(), key=lambda x: x[1], reverse=True)
    return {"worst": [ranked[0][0], round(ranked[0][1], 6)],
            "collision_count": sum(s >= limit for s in pairs.values()),
            "collision_excess": round(sum(max(0, s-limit)**2 for s in pairs.values()), 7),
            "risk_energy": round(sum(max(0, s-cfg.get("risk_similarity_floor",.70))**2
                                     for s in pairs.values()), 7),
            "top": [[a, round(v, 6)] for a, v in ranked[:30]],
            "threshold": limit,
            "risk_count": len(risk_pairs(pairs, cfg)),
            "risk_top": risk_ranking(pairs, cfg)[:60],
            "risk_policy": {"tail_fraction": cfg.get("risk_tail_fraction", 0.10),
                            "similarity_floor": cfg.get("risk_similarity_floor", 0.70),
                            "human_validated": False}}


def assess_transaction(before: dict, after: dict, cfg: dict) -> dict:
    if before.keys() != after.keys():
        raise ValueError("transaction changed pair inventory")
    limit = cfg["collision_threshold"]
    new = sorted(p for p in before if before[p] < limit <= after[p])
    worsened = sorted(p for p in before if before[p] >= limit and after[p] > before[p])
    reduction = (math.fsum(max(0.0, v-limit)**2 for v in before.values())
                 - math.fsum(max(0.0, v-limit)**2 for v in after.values()))
    worst_delta = max(after.values()) - max(before.values())
    risk_floor = cfg.get("risk_similarity_floor", .70)
    risk_reduction = (math.fsum(max(0, v-risk_floor)**2 for v in before.values())
                      - math.fsum(max(0, v-risk_floor)**2 for v in after.values()))
    reasons = []
    if reduction <= cfg["min_improvement"]:
        reasons.append("insufficient global collision-excess improvement")
    if worst_delta > cfg["max_worst_regression"]:
        reasons.append("worst-pair regression exceeds configured limit")
    if risk_reduction < -1e-10:
        reasons.append("global high-risk energy increased")
    if new:
        reasons.append("new collisions: " + ",".join(new))
    if worsened:
        reasons.append("existing collisions worsened: " + ",".join(worsened))
    return {"accepted": not reasons, "reasons": reasons,
            "new_collisions": new, "worsened_collisions": worsened,
            "collision_excess_reduction": reduction, "risk_energy_reduction": risk_reduction,
            "worst_delta": worst_delta}


def graph_paths(mask: np.ndarray, prune: int) -> tuple[list[list[tuple[int,int]]], np.ndarray]:
    solid = mask > 0.45
    skeleton = skeletonize(solid)
    if not skeleton.any():
        raise InvalidGeometry("skeletonization lost all ink")
    # Eliminate only terminal spurs, not cycles and internal branches.
    def neighbors(p, sk):
        y,x = p
        return [(j,i) for j in range(max(0,y-1),min(sk.shape[0],y+2))
                      for i in range(max(0,x-1),min(sk.shape[1],x+2))
                      if (j,i)!=p and sk[j,i]]
    for _ in range(prune):
        dead = []
        for iy,ix in np.argwhere(skeleton):
            if len(neighbors((int(iy),int(ix)), skeleton))==1:
                dead.append((int(iy),int(ix)))
        if not dead:
            break
        for p in dead: skeleton[p] = False
    coords=[tuple(int(v) for v in p) for p in np.argwhere(skeleton)]
    active=set(coords)
    if not active:
        raise InvalidGeometry("spur removal destroyed skeleton")
    def adj(p):
        y,x=p
        return sorted((j,i) for j in range(y-1,y+2) for i in range(x-1,x+2)
                      if (j,i)!=p and (j,i) in active)
    degree={p:len(adj(p)) for p in active}
    nodes={p for p in active if degree[p]!=2}
    if not nodes: nodes.add(min(active))
    visited=set()
    result=[]
    def edge(a,b): return tuple(sorted((a,b)))
    for start in sorted(nodes):
        for nxt in adj(start):
            if edge(start,nxt) in visited: continue
            path=[start,nxt]; visited.add(edge(start,nxt)); prev,cur=start,nxt
            for _ in range(len(active)+1):
                if cur in nodes and cur!=start: break
                choices=[p for p in adj(cur) if p!=prev and edge(cur,p) not in visited]
                if not choices: break
                new=choices[0]
                visited.add(edge(cur,new)); path.append(new)
                prev,cur=cur,new
                if cur==start: break
            if len(path)>2:
                result.append(path)
    # Extract cycles not reached from junctions.
    for start in sorted(active):
        for nxt in adj(start):
            if edge(start,nxt) in visited: continue
            path=[start,nxt]; visited.add(edge(start,nxt));prev,cur=start,nxt
            for _ in range(len(active)+1):
                choices=[p for p in adj(cur) if p!=prev and edge(cur,p) not in visited]
                if not choices: break
                new=choices[0]; visited.add(edge(cur,new));path.append(new);prev,cur=cur,new
                if cur==start: break
            if len(path)>2: result.append(path)
    if not result: raise InvalidGeometry("no centerline segments extracted")
    return result, ndi.distance_transform_edt(solid)


def point_segment_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    v = b - a
    length2 = float(v @ v)
    if length2 < 1e-18:
        return np.linalg.norm(p-a, axis=1)
    t = np.clip(((p-a) @ v)/length2, 0, 1)
    return np.linalg.norm(p-(a+t[:, None]*v), axis=1)


def rdp(points: np.ndarray, tol: float) -> np.ndarray:
    if len(points) <= 2: return points
    distances = point_segment_distance(points[1:-1],points[0],points[-1])
    idx = int(np.argmax(distances))+1
    if distances[idx-1] <= tol: return points[[0,-1]]
    return np.vstack((rdp(points[:idx+1],tol)[:-1],rdp(points[idx:],tol)))


def controls(points: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    d = np.linalg.norm(np.diff(points,axis=0),axis=1)
    t=np.insert(np.cumsum(d),0,0)
    if t[-1] <= 1e-6: raise InvalidGeometry("degenerate centerline")
    t/=t[-1]
    a=3*(1-t)**2*t
    b=3*(1-t)*t**2
    rhs=points - ((1-t)**3)[:,None]*points[0] - (t**3)[:,None]*points[-1]
    m=np.stack((a,b),axis=1)
    ctrl=np.linalg.lstsq(m,rhs,rcond=None)[0]
    fit=((1-t)**3)[:,None]*points[0]+a[:,None]*ctrl[0]+b[:,None]*ctrl[1]+(t**3)[:,None]*points[-1]
    return ctrl[0], ctrl[1], float(np.max(np.linalg.norm(fit-points,axis=1)))


def svg_commands(points: np.ndarray, tol: float, depth: int=0) -> tuple[str,int]:
    if len(points)<2: raise InvalidGeometry("zero length segment")
    if np.max(point_segment_distance(points, points[0], points[-1])) <= tol:
        x,y=points[-1]; return f"L{x:.2f} {y:.2f}",1
    if depth < 12 and len(points)>3:
        a,b,err=controls(points)
        # Sampled-point error alone misses cubic excursions between sparse knots.
        low, high = points.min(axis=0)-tol, points.max(axis=0)+tol
        hull = np.stack((a, b))
        if err <= tol and np.all(hull >= low) and np.all(hull <= high):
            x,y=a; u,v=b; px,py=points[-1]
            return f"C{x:.2f} {y:.2f} {u:.2f} {v:.2f} {px:.2f} {py:.2f}",1
        cut=max(2,min(len(points)-2,len(points)//2))
        s,n=svg_commands(points[:cut+1],tol,depth+1)
        q,m=svg_commands(points[cut:],tol,depth+1)
        return s+' '+q,n+m
    commands=[]
    for x,y in points[1:]: commands.append(f"L{x:.2f} {y:.2f}")
    return ' '.join(commands),len(commands)


def synthesize(original: np.ndarray, rng: random.Random, cfg: dict, attempt: int) -> tuple[list[str], float, int]:
    paths,edt=graph_paths(original,cfg["max_spur_prune"] if attempt%5==4 else 0)
    height,width=original.shape
    sampled=[np.asarray([(x*400/width,680-y*740/height) for y,x in p],dtype=float) for p in paths]
    # Free graph-edge deformation; no glyph templates, fixed motifs, or Latin seeds.
    strength=cfg["perturbation"]*(attempt%5)/4
    if strength:
        for i,p in enumerate(sampled):
            if len(p)<3: continue
            delta=np.asarray([(rng.uniform(-strength,strength), rng.uniform(-strength,strength)) for _ in range(4)])
            t=np.linspace(0,1,len(p))
            tt=np.linspace(0,1,4)
            p[:,0]+=np.interp(t,tt,delta[:,0])
            p[:,1]+=np.interp(t,tt,delta[:,1])
    tol=cfg["fit_tolerances"][attempt%len(cfg["fit_tolerances"])]
    out=[]; segments=0
    distances=[]
    for path,p in zip(paths,sampled):
        if len(p)<2: continue
        # A redundant short spur is allowed to disappear, but only when later screen passes.
        if attempt%7==6 and np.linalg.norm(p[-1]-p[0]) < tol*4: continue
        x,y=p[0]
        tail,n=svg_commands(p,tol)
        segments+=n
        out.append(f"M{x:.2f} {y:.2f} {tail}")
        distances.extend(float(edt[iy,ix]) for iy,ix in path)
    if not out: raise InvalidGeometry("all segments vanished")
    diameter=2*np.median(distances)*(400/width)
    width_units=max(cfg["min_stroke"],min(cfg["max_stroke"],diameter))
    return out,float(width_units),segments


def replace_glyph(tree: ET.ElementTree, c: str, commands: list[str], width: float) -> ET.ElementTree:
    t=copy.deepcopy(tree)
    g=groups(t)[c]
    for child in list(g): g.remove(child)
    for d in commands:
        ET.SubElement(g,Q('path'),{"d":d,"fill":"none","stroke":FILL,
                                   "stroke-width":f"{width:.2f}","stroke-linecap":"round",
                                   "stroke-linejoin":"round", "data-auto-skeleton":"1"})
    return t


def estimate_complexity(g: ET.Element) -> int:
    return sum(sum(1 for c in child.get('d','') if c in 'MLQCZ') for child in g)


def audit(tree: ET.ElementTree, cfg: dict) -> dict:
    sig=signatures(tree,cfg)
    structure=pair_scores(sig,cfg)
    native=native_signatures(tree,cfg)
    native_pairs={a+b:native_similarity(native[a],native[b]) for a,b in itertools.combinations(CHARS,2)}
    composite=composite_pairs(structure,native_pairs,cfg)
    return {'composite':global_metrics(composite,cfg),
            'structural':global_metrics(structure,cfg),
            'native':global_metrics(native_pairs,{'collision_threshold':cfg['native_collision_threshold']})}



def priority_pairs(pairs: dict[str, float], cfg: dict, target: str | None = None) -> list[str]:
    """Rank measured weak separations, without per-identity priority overrides."""
    if target is not None and (target not in CHARS or target in cfg["locked_glyphs"]):
        raise InvalidGeometry(f"unknown or locked target {target}")
    eligible = lambda pair: any(c not in cfg["locked_glyphs"] and
                                (target is None or c == target) for c in pair)
    ranked = [row["pair"] for row in risk_ranking(pairs, cfg)
              if row["grade"] == "fail" and eligible(row["pair"])]
    if target is not None and not ranked:
        ranked = [pair for pair in sorted(pairs, key=lambda p: (-pairs[p], p))
                  if target in pair and eligible(pair)]
    return ranked


def plan_pair_trials(pairs: dict[str, float], cfg: dict, count: int,
                     target: str | None = None, offset: int = 0) -> list[dict]:
    priorities = priority_pairs(pairs, cfg, target)
    if not priorities:
        return []
    # Give top two distinct problems a fair share of the bounded budget.
    focus = priorities[:2]
    steps = []
    for i in range(count):
        absolute = offset + i
        pair = focus[absolute % len(focus)]
        local_attempt = absolute // len(focus)
        available = [c for c in pair if c not in cfg["locked_glyphs"] and
                     (target is None or c == target)]
        label = available[local_attempt % len(available)]
        steps.append({"pair": pair, "label": label, "operator_index": local_attempt})
    return steps


def assess_focused_transaction(before: dict[str, float], after: dict[str, float],
                               cfg: dict, focus_pair: str) -> dict:
    """Improve automatic risk ranking without worsening competing high-risk pairs."""
    result = assess_transaction(before, after, cfg)
    if focus_pair not in before:
        raise ValueError("focus pair missing from full inventory")
    improvement = before[focus_pair] - after[focus_pair]
    before_risks = risk_pairs(before, cfg)
    result["focus_pair"] = focus_pair
    result["focus_improvement"] = improvement
    result["focus_reviewed"] = False
    result["focus_auto_risk"] = focus_pair in before_risks
    if improvement < cfg["min_focus_improvement"]:
        result["reasons"].append("selected pair not sufficiently improved")
    if result["focus_auto_risk"] and improvement >= cfg["min_focus_improvement"] and (
            result["collision_excess_reduction"] >= 0):
        result["reasons"] = [reason for reason in result["reasons"]
                             if reason != "insufficient global collision-excess improvement"]
    if result["collision_excess_reduction"] < 0:
        result["reasons"].append("global collision excess increased")
    risk_regressions = sorted(p for p in before_risks if after[p] > before[p] + 1e-10)
    if risk_regressions:
        result["reasons"].append("automatic risk worsened: " + ",".join(risk_regressions))
    result["review_regressions"] = []
    result["risk_regressions"] = risk_regressions
    result["new_risks"] = []
    result["accepted"] = not result["reasons"]
    return result


def candidate_rank(attempt: dict) -> tuple:
    """First reduce measured collisions, then improve reviewed unflagged risks."""
    assessment = attempt["assessment"]
    return (-attempt["new_collision_count"],
            assessment["collision_excess_reduction"],
            assessment.get("risk_energy_reduction", 0.0),
            assessment["focus_improvement"],
            -attempt["contour_preservation"]["max_native_pixel_change"],
            -attempt["trial"])


def bounded_guided_contour(source: ET.Element, baseline: ET.Element,
                           guidance: dict, cfg: dict,
                           operator_index: int) -> tuple[ET.Element, dict, float, int]:
    """Backtrack an informed edit until all original geometry gates pass."""
    failures=[]
    for fraction in (1.0, .5, .25, .125, .0625):
        candidate=copy.deepcopy(source)
        try:
            moved=vector_proposals.guided_deform(
                candidate,guidance,cfg,operator_index,step_fraction=fraction)
            preservation=validate_contour_shape(candidate,source,cfg)
            validate_ink_bounds(candidate,source,cfg)
            validate_contour_shape(candidate,baseline,cfg)
            return candidate,preservation,fraction,moved
        except (InvalidGeometry,ValueError,FloatingPointError) as exc:
            failures.append(f"{fraction:g}:{str(exc)}")
    raise InvalidGeometry("no source-safe directed step: "+"; ".join(failures))


def screen_candidate_transaction(before: dict, after: dict,
                                 before_structural: dict, after_structural: dict,
                                 before_native: dict, after_native: dict,
                                 cfg: dict, focus_pair: str) -> tuple[dict, dict, dict]:
    """One all-inventory acceptance gate for single and coupled proposals."""
    assessment=assess_focused_transaction(before,after,cfg,focus_pair)
    channel_regressions={}
    for channel,old_scores,new_scores,limit in (
            ("structural",before_structural,after_structural,cfg["collision_threshold"]),
            ("native",before_native,after_native,cfg["native_collision_threshold"])):
        bad=sorted(p for p in old_scores if new_scores[p]>=limit
                   and new_scores[p]>old_scores[p]+1e-10)
        if bad:
            channel_regressions[channel]=bad
            assessment["reasons"].append(channel+" collision regressions: "+",".join(bad))
    assessment["accepted"]=not assessment["reasons"]
    return global_metrics(after,cfg),assessment,channel_regressions


def select_blocking_collision(label: str, focus_pair: str,
                              before: dict[str,float], after: dict[str,float],
                              before_structural: dict | None,
                              after_structural: dict | None,
                              before_native: dict | None,
                              after_native: dict | None,
                              cfg: dict) -> str | None:
    """Repair the most consequential ACCEPTANCE violation, not the biggest delta.

    Absolute collision regressions take precedence over lower-scoring increases.
    Do not waste a coupled trial when a blocking pair contains a locked rival.
    """
    if before.keys()!=after.keys():
        raise ValueError("pair inventory changed during repair selection")
    locked=set(cfg["locked_glyphs"])
    limit=cfg["collision_threshold"]
    native_limit=cfg["native_collision_threshold"]
    risk=risk_pairs(before,cfg)
    blockers=[]
    for pair in before:
        if pair==focus_pair or label not in pair:
            continue
        delta=after[pair]-before[pair]
        excess=[]
        if delta>1e-10 and after[pair]>=limit:
            excess.append((after[pair]-limit)/(1-limit))
        if (before_structural is not None and after_structural is not None
                and after_structural[pair]>=limit
                and after_structural[pair]>before_structural[pair]+1e-10):
            excess.append((after_structural[pair]-limit)/(1-limit))
        if (before_native is not None and after_native is not None
                and after_native[pair]>=native_limit
                and after_native[pair]>before_native[pair]+1e-10):
            excess.append((after_native[pair]-native_limit)/(1-native_limit))
        flagged=pair in risk and delta>1e-10
        if not excess and not flagged:
            continue
        other=pair[0] if pair[1]==label else pair[1]
        # Normalize excess by remaining headroom; do not favor one channel's
        # numeric scale or a low-severity pair with a larger raw delta.
        priority=(int(bool(excess)),max(excess,default=0.),
                  int(flagged),after[pair],delta)
        blockers.append((priority,pair,other))
    if not blockers:
        return None
    blockers.sort(key=lambda x:x[0],reverse=True)
    # No candidate may be accepted while a hard locked collision worsens.
    if any(other in locked and priority[0] for priority,_,other in blockers):
        return None
    for _,pair,other in blockers:
        if other not in locked:
            return pair
    return None


def compensate_collision(tree: ET.ElementTree, trial: ET.ElementTree,
                         label: str, focus_pair: str, operator_index: int,
                         new_sig: dict, new_native: list,
                         old_sig: dict, old_native: dict,
                         before: dict, after: dict,
                         before_structural: dict, after_structural: dict,
                         before_native: dict, after_native: dict,
                         baseline_groups: dict, cfg: dict) -> tuple | None:
    """Counter-move the actual full-inventory rejection source atomically."""
    blocking=select_blocking_collision(
        label,focus_pair,before,after,before_structural,after_structural,
        before_native,after_native,cfg)
    if blocking is None:
        return None
    other=blocking[0] if blocking[1]==label else blocking[1]
    old=groups(tree)[other]
    guide=perceptual_analysis.repulsion_guidance(
        old_sig[other]["masks"],new_sig["masks"],
        render(old,cfg["analysis_px"]),cfg)
    proposed,preservation,fraction,segments=bounded_guided_contour(
        old,baseline_groups[other],guide,cfg,(operator_index+2)%4)
    revised=copy.deepcopy(trial)
    groups(revised)[other][:]=[copy.deepcopy(child) for child in proposed]
    sig2=describe(render(groups(revised)[other],cfg["analysis_px"]),cfg)
    native2=native_descriptor(groups(revised)[other],cfg)
    fidelity=similarity(sig2,old_sig[other],cfg)
    ink_ratio=float(render(groups(revised)[other],14).sum())/max(
        float(render(old,14).sum()),1e-8)
    if fidelity<cfg["min_source_fidelity"]:
        raise InvalidGeometry(f"coupled source fidelity {fidelity:.3f} below floor")
    if not cfg["min_ink_ratio"]<=ink_ratio<=cfg["max_ink_ratio"]:
        raise InvalidGeometry(f"coupled ink ratio {ink_ratio:.3f} outside range")
    next_structural=after_structural.copy()
    next_native=after_native.copy()
    for rival in CHARS:
        if rival==other:
            continue
        key="".join(sorted((other,rival),key=CHARS.index))
        partner_sig=new_sig if rival==label else old_sig[rival]
        partner_native=new_native if rival==label else old_native[rival]
        next_structural[key]=similarity(sig2,partner_sig,cfg)
        next_native[key]=native_similarity(native2,partner_native)
    next_pairs=composite_pairs(next_structural,next_native,cfg)
    metrics,assessment,channels=screen_candidate_transaction(
        before,next_pairs,before_structural,next_structural,
        before_native,next_native,cfg,focus_pair)
    return (revised,{label:new_sig,other:sig2},
            {label:new_native,other:native2},
            next_structural,next_native,next_pairs,
            metrics,assessment,channels,other,blocking,
            preservation,fraction,segments,guide["selection"],
            fidelity,ink_ratio)


def run(tree: ET.ElementTree, cfg: dict, target: str|None, seed: int,
        max_evals: int, max_changes: int, out: Path) -> dict:
    reference=load_svg(HERE/'baseline'/'T021_G6_approved_123.svg.gz')
    verify_identity(tree,reference)
    baseline_groups=groups(reference)
    for c, input_glyph in groups(tree).items():
        baseline_glyph=baseline_groups[c]
        if c in cfg["locked_glyphs"] and ET.tostring(input_glyph)!=ET.tostring(baseline_glyph):
            raise InvalidGeometry(f"locked baseline glyph {c} modified")
        if ET.tostring(input_glyph)!=ET.tostring(baseline_glyph):
            validate_contour_shape(input_glyph,baseline_glyph,cfg)
    rng=random.Random(seed)
    sig=signatures(tree,cfg)
    native=native_signatures(tree,cfg)
    structural=pair_scores(sig,cfg)
    native_pairs={a+b:native_similarity(native[a],native[b])
                  for a,b in itertools.combinations(CHARS,2)}
    pairs=composite_pairs(structural,native_pairs,cfg)
    original_pairs=pairs.copy()
    original=global_metrics(pairs,cfg)
    attempts=[]; completed=[]
    # No accepted edit until its peers in the bounded batch were compared.
    cursor=0
    changed_count=0
    while cursor<max_evals and changed_count<max_changes:
        remaining=max_evals-cursor
        remaining_rounds=max_changes-changed_count
        batch_size=max(1,math.ceil(remaining/remaining_rounds))
        trial_plan=plan_pair_trials(pairs,cfg,batch_size,target,offset=cursor)
        if not trial_plan:
            attempts.append({"trial":cursor,"outcome":"blocked",
                             "reason":"no eligible reviewed or collision pairs"})
            break
        eligible=[]
        for plan in trial_plan:
            if cursor>=max_evals:
                break
            # Every scored primary or coupled candidate consumes one evaluation.
            i=cursor
            cursor+=1
            pair,label,op_index=plan["pair"],plan["label"],plan["operator_index"]
            old=groups(tree)[label]
            try:
                trial=copy.deepcopy(tree)
                changed=groups(trial)[label]
                if cfg.get("guided_repulsion", False):
                    rival = pair[0] if pair[1] == label else pair[1]
                    source_raster = render(old, cfg["analysis_px"])
                    guidance = perceptual_analysis.repulsion_guidance(
                        sig[label]["masks"], sig[rival]["masks"],
                        source_raster, cfg)
                    proposed, preservation, step_fraction, segments = (
                        bounded_guided_contour(old, baseline_groups[label],
                                               guidance, cfg, op_index))
                    changed[:] = [copy.deepcopy(child) for child in proposed]
                    proposal_kind = "feature-survival-directed-deformation"
                else:
                    segments = vector_proposals.propose(changed, rng, cfg, op_index)
                    preservation = validate_contour_shape(changed, old, cfg)
                    validate_ink_bounds(changed, old, cfg)
                    validate_contour_shape(changed, baseline_groups[label], cfg)
                    step_fraction = 1.0
                    proposal_kind = "legacy-contour-perturbation"
                new_sig=describe(render(changed,cfg["analysis_px"]),cfg)
                new_native=native_descriptor(changed,cfg)
                fidelity=similarity(new_sig,sig[label],cfg)
                ink_ratio=float(render(changed,14).sum())/max(float(render(old,14).sum()),1e-8)
                if fidelity<cfg["min_source_fidelity"]:
                    raise InvalidGeometry(f"source fidelity {fidelity:.3f} below provisional floor")
                if not cfg["min_ink_ratio"]<=ink_ratio<=cfg["max_ink_ratio"]:
                    raise InvalidGeometry(f"ink ratio {ink_ratio:.3f} outside provisional range")
                next_structural=structural.copy()
                next_native=native_pairs.copy()
                for rival in CHARS:
                    if rival==label:
                        continue
                    key="".join(sorted((label,rival),key=CHARS.index))
                    next_structural[key]=similarity(new_sig,sig[rival],cfg)
                    next_native[key]=native_similarity(new_native,native[rival])
                next_pairs=composite_pairs(next_structural,next_native,cfg)
                next_metrics,assessment,channel_regressions=screen_candidate_transaction(
                    pairs,next_pairs,structural,next_structural,
                    native_pairs,next_native,cfg,pair)
                changes=[{"pair":p,"before":pairs[p],"after":next_pairs[p],
                          "structural_before":structural[p],"structural_after":next_structural[p],
                          "native_before":native_pairs[p],"native_after":next_native[p]}
                         for p in pairs if structural[p]!=next_structural[p]
                                      or native_pairs[p]!=next_native[p]]
                record={"trial":i,"label":label,"focus_pair":pair,"operator_index":op_index,
                        "outcome":"eligible" if assessment["accepted"] else "rejected",
                        "reason":"passed all source and collision checks" if assessment["accepted"]
                                 else "; ".join(assessment["reasons"]),
                        "new_worst":next_metrics["worst"],
                        "new_collision_count":next_metrics["collision_count"],
                        "new_collision_excess":next_metrics["collision_excess"],
                        "segments":segments,"proposal_kind":proposal_kind,
                        "guidance_selection":(guidance["selection"] if cfg.get("guided_repulsion", False) else None),
                        "step_fraction":step_fraction,
                        "source_fidelity":fidelity,"ink_ratio":ink_ratio,
                        "contour_preservation":preservation,"assessment":assessment,
                        "channel_regressions":channel_regressions,"pair_changes":changes}
                attempts.append(record)
                if assessment["accepted"]:
                    eligible.append((record,trial,{label:new_sig},{label:new_native},
                                     next_structural,next_native,next_pairs))
                elif (cfg.get("coupled_collision_repairs",False) and
                      max_changes-changed_count>=2 and target is None and
                      cursor<max_evals and cfg.get("guided_repulsion",False)):
                    # This compensation consumes an independent bounded evaluation.
                    joint_trial=cursor
                    cursor+=1
                    try:
                        coupled=compensate_collision(
                            tree,trial,label,pair,op_index,new_sig,new_native,sig,native,
                            pairs,next_pairs,structural,next_structural,native_pairs,
                            next_native,baseline_groups,cfg)
                        if coupled is not None:
                            (joint_tree,joint_sig,joint_native,joint_structure,
                             joint_native_scores,joint_pairs,joint_metrics,joint_assessment,
                             joint_channels,other,blocking,second_preservation,
                             second_fraction,second_segments,second_selection,
                             second_fidelity,second_ink_ratio)=coupled
                            joint_record={
                                **record,"trial":joint_trial,"variant":"coupled","labels":[label,other],
                                "blocking_pair":blocking,
                                "proposal_kind":"coupled-feature-survival-repair",
                                "second_step_fraction":second_fraction,
                                "second_segments":second_segments,
                                "second_guidance_selection":second_selection,
                                "new_worst":joint_metrics["worst"],
                                "new_collision_count":joint_metrics["collision_count"],
                                "new_collision_excess":joint_metrics["collision_excess"],
                                "source_fidelity":min(fidelity,second_fidelity),
                                "ink_ratio":max(ink_ratio,second_ink_ratio),
                                "contour_preservation":{
                                    "min_direct_overlap":min(
                                        preservation["min_direct_overlap"],
                                        second_preservation["min_direct_overlap"]),
                                    "max_native_pixel_change":max(
                                        preservation["max_native_pixel_change"],
                                        second_preservation["max_native_pixel_change"])},
                                "assessment":joint_assessment,
                                "channel_regressions":joint_channels,
                                "outcome":"eligible" if joint_assessment["accepted"] else "rejected",
                                "reason":("coupled transaction passed global gates"
                                          if joint_assessment["accepted"]
                                          else "; ".join(joint_assessment["reasons"])),
                                "pair_changes":[{"pair":p,"before":pairs[p],
                                                 "after":joint_pairs[p]}
                                                for p in pairs if joint_pairs[p]!=pairs[p]]}
                            attempts.append(joint_record)
                            if joint_assessment["accepted"]:
                                eligible.append((joint_record,joint_tree,joint_sig,
                                                 joint_native,joint_structure,
                                                 joint_native_scores,joint_pairs))
                    except (InvalidGeometry,ValueError,FloatingPointError) as exc:
                        attempts.append({"trial":joint_trial,"variant":"coupled","label":label,
                                         "focus_pair":pair,"outcome":"invalid",
                                         "reason":str(exc)})

            except (InvalidGeometry,ValueError,FloatingPointError) as exc:
                attempts.append({"trial":i,"label":label,"focus_pair":pair,
                                 "operator_index":op_index,"outcome":"invalid","reason":str(exc)})
        if not eligible:
            continue
        winner=max(eligible,key=lambda item:candidate_rank(item[0]))
        record,tree,changed_signatures,changed_natives,structural,native_pairs,pairs=winner
        label=record["label"]
        sig.update(changed_signatures)
        native.update(changed_natives)
        changed_count+=len(changed_signatures)
        record["outcome"]="improved"
        record["reason"]="best full-batch focused reduction without gate regressions"
        for other,*_ in eligible:
            if other is not record:
                other["outcome"]="eligible_not_selected"
                other["reason"]="valid but smaller selected-pair improvement than batch winner"
        completed.append({"trial":record["trial"],"label":label,
                          "labels":sorted(changed_signatures,key=CHARS.index),
                          "focus_pair":record["focus_pair"],
                          "focus_reduction":record["assessment"]["focus_improvement"],
                          "review_only":record["assessment"]["focus_reviewed"]
                                        and original["collision_excess"]==global_metrics(pairs,cfg)["collision_excess"],
                          "metrics":global_metrics(pairs,cfg)})
    final=global_metrics(pairs,cfg)
    out.mkdir(parents=True,exist_ok=True)
    if completed:
        svg=ET.tostring(tree.getroot(),encoding="utf-8",xml_declaration=True)
        (out/"provisional.svg").write_bytes(svg)
    report={"status":"provisional_screen_pass" if (final["collision_count"]==0
            and final["risk_count"]==0)
            else ("partial_improvement" if completed and
                  final["collision_excess"] < original["collision_excess"]
                  else "review_only_improvement" if completed else "no_improvement"),
            "human_validated":False,"original":original,"final":final,
            "accepted_glyph_changes":changed_count,
            "review_pairs":[],
            "review_pair_changes":{p:{"before":original_pairs[p],
                                      "after":pairs[p],
                                      "improvement":original_pairs[p]-pairs[p]}
                                   for p in cfg.get("review_pairs",[])},
            "accepted_steps":completed,"attempts":attempts,
            "seed":seed,"max_evals":max_evals,"max_changes":max_changes,
            "source_sha256":sha(ET.tostring(reference.getroot())),
            "config_sha256":sha(json.dumps(cfg,sort_keys=True).encode()),
            "notes":"Similarity and repulsion are uncalibrated engineering proxies. No research admission."}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description='Local-only automatic SVG skeleton experiment')
    parser.add_argument('command',choices=['audit','run','verify'])
    parser.add_argument('--input',type=Path,default=HERE/'baseline'/'T021_G6_approved_123.svg.gz')
    parser.add_argument('--config',type=Path,default=HERE/'config.json')
    parser.add_argument('--out',type=Path,default=Path('.ci-work/skeleton'))
    parser.add_argument('--target',choices=list(CHARS))
    parser.add_argument('--seed',type=int,default=0)
    parser.add_argument('--max-evals',type=int,default=48)
    parser.add_argument('--max-changes',type=int,default=1)
    args=parser.parse_args(argv)
    try:
        cfg=json.loads(args.config.read_text())
        if args.max_evals<1 or args.max_evals>100000 or args.max_changes<1 or args.max_changes>36:
            raise ValueError('invalid bounded-work controls')
        tree=load_svg(args.input)
        baseline=load_svg(HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        verify_identity(tree,baseline)
        if args.command=='verify':
            prov=json.loads((HERE/'baseline'/'provenance.json').read_text())
            unpatched=gzip.decompress((HERE/'baseline'/'T021_G6_original.svg.gz').read_bytes())
            patched=gzip.decompress((HERE/'baseline'/'T021_G6_approved_123.svg.gz').read_bytes())
            if sha(unpatched)!=prov['source_sha256'] or sha(patched)!=prov['approved_sha256']:
                raise InvalidGeometry('baseline SHA mismatch')
            old=groups(ET.ElementTree(ET.fromstring(unpatched)))
            new=groups(ET.ElementTree(ET.fromstring(patched)))
            for c in CHARS:
                if c not in '123' and ET.tostring(old[c])!=ET.tostring(new[c]):
                    raise InvalidGeometry(f'unapproved baseline change {c}')
            print('baseline verified: 33 unchanged, approved 1/2/3, 26 uppercase definitions')
            return 0
        if args.command=='audit':
            result=audit(tree,cfg);args.out.mkdir(parents=True,exist_ok=True)
            (args.out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
            print(f"audit: {result['composite']['collision_count']} flagged pairs; worst {result['composite']['worst']}; report {args.out/'audit.json'}")
            return 0
        report=run(tree,cfg,args.target,args.seed,args.max_evals,args.max_changes,args.out)
        print(f"{report['status']}: {len(report['accepted_steps'])} local steps; {report['final']['collision_count']} flagged pairs; {args.out}")
        return 0 if report['status']=='provisional_screen_pass' else 3
    except (OSError,ValueError, ET.ParseError, KeyError, InvalidGeometry) as exc:
        print(f"auto-skeleton: {exc}",file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
