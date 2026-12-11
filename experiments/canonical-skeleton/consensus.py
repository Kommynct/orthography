"""Cross-view, identity-blind structural consensus experiment.

Diagnostic only. Never substitutes for native-size human evidence or changes
the scorer until geometric correctness is independently established.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

import engine
import skeleton_geometry as graph


def fingerprint(mask: np.ndarray) -> tuple:
    points={tuple(int(v) for v in p) for p in np.argwhere(mask)}
    degrees={p:len(graph._neighbors(p,points)) for p in points}
    junction=np.zeros_like(mask,dtype=bool)
    for (y,x),degree in degrees.items():
        if degree>=3:
            junction[y,x]=True
    junction_groups=ndi.label(junction,np.ones((3,3),dtype=np.uint8))[1]
    return (*graph.topology(mask),
            sum(degree==1 for degree in degrees.values()),junction_groups)


def model_cost(trace: dict) -> float:
    if trace.get("fallback"):
        return float("inf")
    chains=trace.get("chains",[])
    return sum(
        float(step["cost"]) if step["accepted"]
        else 1.5+float(step["source_ink"])/6.0
        for chain in chains for step in chain["steps"]
    )


def optical_graph_fingerprint(mask: np.ndarray, native_px: int, normalized_height: int,
                              max_spur_native_px: float) -> tuple:
    # A tiny terminal twig present only at one raster scale must not define
    # a new graph identity. This changes graph COMPARISON, never scoring ink.
    limit=max_spur_native_px*normalized_height/native_px
    canonical=graph._prune_subvisual_terminal_branches(mask,limit)
    return fingerprint(canonical)


def directed_chamfer(a: np.ndarray, b: np.ndarray) -> float:
    if not a.any() or not b.any():
        return float("inf")
    distances_to_b=ndi.distance_transform_edt(~b)
    distances_to_a=ndi.distance_transform_edt(~a)
    return max(float(distances_to_b[a].max()),
               float(distances_to_a[b].max()))


def choose(raw: list[np.ndarray], modeled: list[np.ndarray],
           traces: list[dict], observer_px: list[int],
           normalized_height: int, tolerance_native_px: float,
           graph_spur_native_px: float = 0.0) -> dict:
    """Select simplest fully cross-view-consistent candidate, else abstain.

    This is a diagnostic comparison. Do not average scale-specific masks or
    manufacture a new topology; retain originals when cross-view shape differs.
    """
    if len(raw)!=len(modeled) or len(raw)!=len(traces) or len(raw)!=len(observer_px):
        raise ValueError("all observers and traces must correspond")
    if not raw or normalized_height<=0 or tolerance_native_px<=0:
        raise ValueError("invalid consensus configuration")
    signatures=[optical_graph_fingerprint(r,px,normalized_height,
                                           graph_spur_native_px)
                for r,px in zip(raw,observer_px)]
    base=signatures[0]
    if any(signature!=base for signature in signatures[1:]):
        return {"chosen":None,"reason":"raw graph disagrees across sizes",
                "raw_graphs":signatures,"eligible":[]}
    eligible=[]
    for index,candidate in enumerate(modeled):
        if optical_graph_fingerprint(candidate,observer_px[index],
                                     normalized_height,graph_spur_native_px)!=base:
            continue
        errors=[directed_chamfer(candidate,r)*px/normalized_height
                for r,px in zip(raw,observer_px)]
        if max(errors)>tolerance_native_px:
            continue
        complexity=model_cost(traces[index])
        if not np.isfinite(complexity):
            continue
        eligible.append({"index":index,"description_cost":round(complexity,4),
                         "max_native_error":round(max(errors),4),
                         "native_errors":[round(x,4) for x in errors]})
    if not eligible:
        return {"chosen":None,"reason":"no candidate preserves all viewing scales",
                "raw_graphs":signatures,"eligible":[]}
    best=min(eligible,key=lambda x:(x["description_cost"],
                                    x["max_native_error"],x["index"]))
    return {"chosen":best["index"],"reason":"cross-view fit and topology verified",
            "raw_graphs":signatures,"eligible":eligible}


def inventory(tree, cfg: dict) -> tuple[dict[str,list[np.ndarray]],dict]:
    glyphs=engine.groups(tree)
    by_label={}
    provenance={}
    for name,glyph in glyphs.items():
        traces=[]
        raster=engine.render(glyph,cfg["analysis_px"])
        stages=engine.observer_skeleton_stages(raster,cfg,model_traces=traces)
        raw=[a for a,_ in stages]
        modeled=[b for _,b in stages]
        decision=choose(raw,modeled,traces,cfg["skeleton_observer_sizes_px"],
                        cfg["canonical_canvas"]-16,
                        cfg["consensus_max_deviation_native_px"],
                        cfg["consensus_graph_spur_native_px"])
        index=decision["chosen"]
        by_label[name]=modeled if index is None else [modeled[index].copy()
                                                     for _ in modeled]
        provenance[name]=decision
    return by_label,{"algorithm":"diagnostic cross-view MDL selection, not scoring",
                     "tolerance_native_px":cfg["consensus_max_deviation_native_px"],
                     "graph_spur_native_px":cfg["consensus_graph_spur_native_px"],
                     "qualified":sum(x["chosen"] is not None
                                     for x in provenance.values()),
                     "glyphs":provenance}
