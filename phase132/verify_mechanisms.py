"""Frozen transform, ownership-partition, and multi-position migration controls."""
import json
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Point,LineString,Polygon
from shapely.affinity import rotate,scale,translate
from scipy.ndimage import gaussian_filter
from controls import fixture
from observer import Canvas,group_masks,parts,SetObserver,summarize
from invariant import Equivalent
import itertools

def run(out):
    c=Canvas();g=fixture(c)[0];E=Equivalent();x=g[4];y=translate(scale(rotate(x,37,origin='centroid'),.61,.61,origin='centroid'),2,3)
    ref=E.matrix(g);result={'transform37_scaled':E.pair(x,y),'coherent_invariant_min':float(ref.min())}
    a=Point(4,7).buffer(2,quad_segs=32);b=Point(10,15).buffer(2,quad_segs=32);d=a.union(b);bridge=d.union(LineString([(4,7),(10,15)]).buffer(.2))
    result['bridge']={'components':len(parts(bridge)),'groups':{str(s):len(group_masks(bridge,Canvas(scale=s))) for s in (2,4,8)}}
    assert result['bridge']['components']==1 and all(v>=2 for v in result['bridge']['groups'].values())
    # One group's actual relocation changes TWO sequence identities. Exact
    # contiguous arrays are compared; this is not a trialwise human migration rate.
    gs=[Polygon(),d,a,b];im=np.stack([c.raster(p) for p in gs]);codes=np.array(list(itertools.product(range(4),repeat=3)));templates=np.concatenate([im[codes[:,k]] for k in range(3)],axis=2)
    original=np.concatenate([im[0],im[1],im[0]],1);observed=original.copy();observed[:,c.shape[1]:2*c.shape[1]]-=im[3];observed[:,2*c.shape[1]:]+=im[3]
    pred=gaussian_filter(templates,(0,.8*c.scale,.8*c.scale),mode='constant');q=gaussian_filter(observed,.8*c.scale,mode='constant');loss=((pred-q)**2).sum((1,2));win=codes[loss.argmin()];truth=np.array([0,1,0]);result['migration']={'truth':truth.tolist(),'best_rival':win.tolist(),'changed_positions':int((win!=truth).sum()),'rival_sse':float(loss.min()),'truth_sse':float(loss[np.all(codes==truth,axis=1)][0]),'contexts':len(codes)}
    assert np.array_equal(win,[0,2,3]) and loss.min()<1e-20
    # Final observer's coherent/position-only/satellite-copy development comparison.
    obs=SetObserver(c,n=32);result['final_controls']={k:summarize(obs.evaluate(v+[Polygon()]),len(v)) for k,v in zip(('coherent','translation','satellite'),fixture(c))}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':run(Path(__import__('sys').argv[1]))
