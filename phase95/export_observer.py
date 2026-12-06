"""Recompute active and stress channels on delivered cubic contours."""
import json,sys
from pathlib import Path
import numpy as np
import synth95c as M
Q=M.Q
from regress import load
for arg in sys.argv[1:]:
    p=Path(arg);a=load(p);f=[Q.features(x) for x in a];d,_,_=Q.matrices(f);v=d[:,Q.I,Q.J];b=v<Q.FLOORS[:,None]-1e-6;out={'channels':Q.CHANNELS,'floors':Q.FLOORS.tolist(),'minima':v.min(1).tolist(),'violations_by_channel':b.sum(1).tolist(),'hard_pair_violations':int(b[:12].any(0).sum()),'hard_pairs':[Q.CH[i]+Q.CH[j] for i,j,k in zip(Q.I,Q.J,b[:12].any(0)) if k]};(p.parent/'export_observer.json').write_text(json.dumps(out,indent=2));print(p.parent.name,out['hard_pair_violations'],out['violations_by_channel'])
