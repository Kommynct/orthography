"""Separate physical sampling check on exact curves contracted over degree-two knots."""
import numpy as np

from adaptive_support import geometry,locus
from feasibility_observations import a,d
from response_audit import PAIRS


def resample(graph,n,spacing):
    structure,error = geometry(graph,n)
    clouds = []
    for path in structure.paths:
        m = max(3,int(np.ceil(path.length/spacing)))
        # Equal physical arc intervals and no doubled contribution from a subdivision.
        clouds.append(locus(path,(np.arange(m)+.5)/m))
    return np.vstack(clouds),error


def assess(group,independent=False):
    out = []
    for n,s in ((32,.35),(64,.175)):
        points,errors = zip(*(resample(z["s"].graph,n,s) for z in group))
        if independent:
            refs = np.stack([d.fields(v,d.IDENTITY)[0] for v in points])
        else:
            refs = np.stack([a.old.point_vectors(x,[a.ID],dtype=np.float64)[0] for x in points])
        scores = []
        for i,v in enumerate(points):
            moved = (d.fields(v,d.GRID) if independent else
                     a.old.point_vectors(v,a.old.FINE,dtype=np.float64))
            scores.append(moved@refs.T if independent else (refs@moved.T).T)
        values = np.array(scores).transpose(0,2,1)
        rows = np.array([[values[i,k],values[k,i]] for i,k in PAIRS])
        out.append(dict(resolution=n,spacing=s,chord_error=list(errors),
                        counts=list(map(len,points)),scores=rows))
    return out
