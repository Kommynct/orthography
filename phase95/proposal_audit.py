"""Measure proposal bias, without using old glyphs as seeds."""
import json
from collections import defaultdict
import numpy as np
import synth95d as M
Q=M.Q
r=np.random.default_rng(950099);counts=defaultdict(lambda:[0,0,0])
for i in range(450):
    g=Q.fresh(r)
    if g is None:continue
    e=g['e'];deg=np.bincount(np.array(e).ravel(),minlength=len(g['p'])) if e else np.zeros(len(g['p']));kind='face' if g['faces'] else 'branched' if deg.max()>2 else 'path';key=f'{kind}/{min(6,len(e))}'
    counts[key][0]+=1
    try:
        z=Q.shape(g)
        if z is None:continue
        counts[key][1]+=1
        if Q.record(g) is not None:counts[key][2]+=1
    except (Q.GEOSException,ValueError):pass
print(json.dumps(dict(sorted(counts.items())),indent=2))
(M.M.ROOT/'phase95/proposals95.json').write_text(json.dumps(dict(sorted(counts.items())),indent=2))
