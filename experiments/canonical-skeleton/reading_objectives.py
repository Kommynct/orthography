"""Context, mapping and spacing diagnostics for a proposed 36-glyph inventory.

These are NOT learned-reader measurements. Never use synthetic sequence scores
to qualify an alphabet, alter spelling, or change the preserved identity map.
"""
from __future__ import annotations

import itertools
import math
from collections import Counter

import numpy as np
from scipy import ndimage as ndi

CHARS = "abcdefghijklmnopqrstuvwxyz0123456789"
SPECIMEN = ("quick nymph bugs vex fjord waltz\n"
            "QUICK NYMPH BUGS VEX FJORD WALTZ\n0123456789")


def pair_key(a: str, b: str) -> str:
    if a == b or a not in CHARS or b not in CHARS:
        raise ValueError("pair requires two distinct known identities")
    return a+b if CHARS.index(a) < CHARS.index(b) else b+a


def text_contexts(text: str) -> tuple[dict[str, float], list[tuple[str, str, str, int]]]:
    """Observed contexts only. Never infer frequencies from a toy specimen."""
    normalized = "".join(c if c in CHARS else " " for c in text.lower())
    counts = Counter(c for c in normalized if c in CHARS)
    total = sum(counts.values())
    if not total:
        raise ValueError("text contains no recognized identities")
    triples = Counter()
    for word in normalized.split():
        padded = " " + word + " "
        for i in range(1, len(padded)-1):
            triples[(padded[i-1], padded[i], padded[i+1])] += 1
    frequency = {c: counts[c]/total for c in CHARS}
    contexts = [(a, b, c, int(n)) for (a,b,c),n in
                sorted(triples.items(), key=lambda kv:(-kv[1], kv[0]))]
    return frequency, contexts


def mapping_cost(pairs: dict[str, float], text: str,
                 assignment: dict[str, str] | None = None,
                 floor: float = .70) -> float:
    """Frequency-weighted geometric collision surrogate, NOT a word model."""
    if set(pairs) != {a+b for i,a in enumerate(CHARS) for b in CHARS[i+1:]}:
        raise ValueError("requires exact 630 complete pair scores")
    mapping = assignment or {c:c for c in CHARS}
    if set(mapping) != set(CHARS) or set(mapping.values()) != set(CHARS):
        raise ValueError("mapping must be a permutation of 36 identities")
    freq, _ = text_contexts(text)
    base = 1.0/(2*len(CHARS))  # Every rare letter and digit remains protected.
    return float(math.fsum((base+(freq[a]+freq[b])/2) *
                            max(0.,pairs[pair_key(mapping[a], mapping[b])]-floor)**2
                            for i,a in enumerate(CHARS) for b in CHARS[i+1:]))


def mapping_swap_diagnostic(pairs: dict[str, float], text: str,
                            max_swaps: int = 4) -> dict:
    """Bounded deterministic permutation analysis; NO glyphs are reassigned."""
    assignment = {c:c for c in CHARS}
    initial = mapping_cost(pairs, text, assignment)
    old = initial
    moves=[]
    for _ in range(max_swaps):
        best = (old, None, None)
        for a,b in itertools.combinations(CHARS,2):
            assignment[a], assignment[b] = assignment[b], assignment[a]
            value = mapping_cost(pairs,text,assignment)
            assignment[a], assignment[b] = assignment[b], assignment[a]
            if value < best[0]-1.e-12:
                best=(value,a,b)
        value,a,b=best
        if a is None:
            break
        assignment[a], assignment[b] = assignment[b], assignment[a]
        moves.append({"swap":[a,b],"cost_after":round(value,7)})
        old=value
    return {"method":"unqualified specimen-conditioned mapping proxy",
            "applied":False,"human_validated":False,
            "cost_initial":round(initial,7),"cost_proposed":round(old,7),
            "suggested_swaps":moves,
            "proposed_permutation":assignment}


def _normalize(v: np.ndarray) -> np.ndarray:
    return v/max(1.e-12,float(np.linalg.norm(v)))


def crowded_pair(a: np.ndarray, b: np.ndarray,
                 left: np.ndarray | None, right: np.ndarray | None,
                 sigma: float = .85) -> float:
    """Physical raster surrogate: compare changed center against fixed neighbors.

    Crop a fixed central window so shared neighbor ink cannot drown a weak
    difference. This deliberately does not model learned feature ownership.
    """
    if a.shape != b.shape:
        raise ValueError("different central raster shapes")
    h,w=a.shape
    if left is not None and left.shape != a.shape:
        raise ValueError("mismatched left context")
    if right is not None and right.shape != a.shape:
        raise ValueError("mismatched right context")
    one = np.zeros((h,3*w),dtype=float)
    two = np.zeros_like(one)
    one[:,w:2*w] = a
    two[:,w:2*w] = b
    if left is not None:
        one[:,:w] = left
        two[:,:w] = left
    if right is not None:
        one[:,2*w:] = right
        two[:,2*w:] = right
    margin=max(1,int(math.ceil(2*sigma)))
    s=max(0,w-margin)
    e=min(3*w,2*w+margin)
    x=ndi.gaussian_filter(one,sigma)[:,s:e]
    y=ndi.gaussian_filter(two,sigma)[:,s:e]
    return float(np.clip(_normalize(x.ravel()) @ _normalize(y.ravel()),0.,1.))


class ExhaustiveTrigramContrast:
    """Vectorized all 36x36 neighbor backgrounds around a substituted center.

    Gaussian filtering is linear. Cache contributions and evaluate cosine
    similarity algebraically instead of allocating 1,296 image pairs per rival.
    """

    def __init__(self, rasters: dict[str,np.ndarray], sigma: float):
        if set(rasters)!=set(CHARS):
            raise ValueError("all 36 raster identities required")
        shape=rasters[CHARS[0]].shape
        if any(array.shape!=shape for array in rasters.values()):
            raise ValueError("inconsistent raster dimensions")
        h,w=shape
        margin=max(1,int(math.ceil(2*sigma)))
        start=max(0,w-margin)
        stop=min(3*w,2*w+margin)

        def contribution(glyph,slot):
            canvas=np.zeros((h,3*w),dtype=np.float32)
            canvas[:,slot*w:(slot+1)*w]=glyph
            return ndi.gaussian_filter(canvas,sigma)[:,start:stop].ravel()

        self.left=np.stack([contribution(rasters[c],0) for c in CHARS])
        self.center=np.stack([contribution(rasters[c],1) for c in CHARS])
        self.right=np.stack([contribution(rasters[c],2) for c in CHARS])
        self.background_energy=(np.sum(self.left*self.left,axis=1)[:,None]
                                +np.sum(self.right*self.right,axis=1)[None,:]
                                +2*self.left@self.right.T)

    def compare(self, a: str, b: str) -> dict:
        aa,bb=self.center[CHARS.index(a)],self.center[CHARS.index(b)]
        energy_a=(self.left@aa)[:,None]+(self.right@aa)[None,:]
        energy_b=(self.left@bb)[:,None]+(self.right@bb)[None,:]
        base=self.background_energy
        top=(base+energy_a+energy_b+float(aa@bb))
        n_a=base+2*energy_a+float(aa@aa)
        n_b=base+2*energy_b+float(bb@bb)
        score=np.clip(top/np.sqrt(np.maximum(n_a*n_b,1e-20)),0.,1.)
        index=np.unravel_index(int(np.argmax(score)),score.shape)
        digits=score[26:,26:]
        digit_index=np.unravel_index(int(np.argmax(digits)),digits.shape)
        return {"evaluated_trigrams":1296,
                "worst_neighbors":CHARS[index[0]]+CHARS[index[1]],
                "worst_similarity":round(float(score[index]),6),
                "mean_similarity":round(float(score.mean()),6),
                "worst_digit_neighbors":CHARS[digit_index[0]+26]+CHARS[digit_index[1]+26],
                "worst_digit_similarity":round(float(digits[digit_index]),6)}


def context_diagnostic(tree, cfg: dict, pairs: dict[str,float],
                       text: str = SPECIMEN, pair_count: int = 60,
                       context_limit: int = 24) -> dict:
    """Exhaust observed specimen contexts, separately preserving digit identities."""
    import engine
    _,trigrams=text_contexts(text)
    ranked=sorted(pairs,key=lambda p:(-pairs[p],p))[:pair_count]
    groups=engine.groups(tree)
    px=cfg["native_sizes"][len(cfg["native_sizes"])//2]
    rasters={c:engine.render(g,px) for c,g in groups.items()}
    masks={c:ndi.gaussian_filter(r,cfg["native_blur"]) for c,r in rasters.items()}
    exhaustive=ExhaustiveTrigramContrast(masks,cfg["native_blur"])
    output=[]
    for pair in ranked:
        contexts=sorted({(a,c) for a,b,c,_ in trigrams if b in pair})
        if not contexts:
            contexts=[(" "," ")]
        context_scores=[]
        for left,right in contexts[:context_limit]:
            score=crowded_pair(masks[pair[0]],masks[pair[1]],
                               masks.get(left),masks.get(right))
            context_scores.append({"neighbors":left+right,
                                   "similarity":round(score,6)})
        context_scores.sort(key=lambda r:-r["similarity"])
        output.append({"pair":pair, "isolated_similarity":round(pairs[pair],6),
                       "worst_context":context_scores[0],
                       "observed_contexts":len(contexts),
                       "exhaustive":exhaustive.compare(pair[0],pair[1])})
    widths={}
    for c, mask in rasters.items():
        ys,xs=np.nonzero(mask>.5)
        widths[c]=int(xs.max()-xs.min()+1) if len(xs) else 0
    return {"method":"native raster center-field proxy; all 1296 left/right neighbor pairs per high-risk rivalry; specimen contexts separately tagged",
            "human_validated":False,"native_size_px":px,
            "observed_distinct_trigrams":len(trigrams),
            "pairs":output,
            "max_ink_width_px":max(widths.values()),
            "current_cell_width_px":next(iter(rasters.values())).shape[1],
            "width_note":"Ink span alone omits sidebearings, case marks and reader comfort."}
