"""Untrained local contour correspondence candidate; no human inference or synthesis."""
from dataclasses import dataclass
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

@dataclass(frozen=True)
class Contour:
    points: np.ndarray
    context: np.ndarray
    normals: np.ndarray
    mass: int

def describe(ink, limit=96):
    """Finite [0,1] foreground raster, same physical pixel pitch across images.

    Preserve absolute scale and orientation. Center translation only. Sample
    boundary pixels uniformly in deterministic lexicographic scan order.
    """
    a = np.asarray(ink, dtype=float)
    if a.ndim != 2 or min(a.shape) < 3 or not np.isfinite(a).all() or np.any((a < 0) | (a > 1)):
        raise ValueError("invalid ink raster")
    if not isinstance(limit, int) or limit < 8:
        raise ValueError("invalid limit")
    mask = a >= .5
    if not mask.any() or mask.all() or mask[[0,-1],:].any() or mask[:,[0,-1]].any():
        raise ValueError("empty, full or clipped foreground")
    boundary = mask & ~ndi.binary_erosion(mask)
    coords = np.argwhere(boundary)
    if len(coords) < 3:
        raise ValueError("too few contour pixels")
    mass = len(coords)
    q = coords[(np.arange(min(limit,mass))*mass)//min(limit,mass)]
    span = max(a.shape)
    pos = (q - np.argwhere(mask).mean(axis=0)) / span
    delta = (coords[None,:,:] - q[:,None,:]) / span
    radius = np.linalg.norm(delta,axis=2)
    angle = np.arctan2(delta[:,:,0], delta[:,:,1])
    # Fixed multi-scale polar bins, preserving absolute orientation.
    radial = np.searchsorted([.025,.05,.1,.2,.4],radius,side="right")
    azimuth = np.floor((angle+np.pi)*(8/(2*np.pi))).astype(int) % 8
    hist = np.zeros((len(q),48))
    for i in range(len(q)):
        keep = radius[i] > 0
        hist[i] = np.bincount((radial[i]*8+azimuth[i])[keep],minlength=48)
    hist /= np.maximum(hist.sum(axis=1,keepdims=True),1)
    # Smoothed signed foreground normal; zero direction at a degenerate point.
    gy,gx = np.gradient(ndi.gaussian_filter(a,1.0))
    norm = np.column_stack((gy[tuple(q.T)],gx[tuple(q.T)]))
    norm /= np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12)
    return Contour(pos,hist,norm,mass)

def components(a,b):
    h = cdist(np.sqrt(a.context),np.sqrt(b.context),"sqeuclidean") / 2
    n = np.minimum(cdist(a.normals,b.normals,"sqeuclidean") / 4,1)
    d = np.minimum(cdist(a.points,b.points,"euclidean") / .25,1)
    return h,n,d

def correspondence(a,b,spatial=True):
    """Partial assignment, unmatched cost .5 per point; no learned weights.

    Augmented square assignment charges a separate dummy for each unmatched
    contour point. Descriptor, normals and spatial cost are bounded [0,1].
    """
    h,n,d = components(a,b)
    cost = (h+n+d)/3 if spatial else (h+n)/2
    m,k = cost.shape
    aug = np.zeros((m+k,m+k))
    aug[:m,:k] = cost
    aug[:m,k:] = .5
    aug[m:,:k] = .5
    rows,cols = linear_sum_assignment(aug)
    match = aug[rows,cols].sum()/max(m,k)
    # Retain contour amount separately from the assignment.
    amount = abs(a.mass-b.mass)/max(a.mass,b.mass)
    return float(match),float(amount)

def matrix(images):
    labels = sorted(images)
    features = [describe(images[k]) for k in labels]
    n = len(labels)
    values = np.zeros((3,n,n))
    for i in range(n):
        for j in range(i):
            spatial,amount = correspondence(features[i],features[j])
            local,_ = correspondence(features[i],features[j],False)
            values[:,i,j] = values[:,j,i] = spatial,local,amount
    return labels,values
