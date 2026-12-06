"""Diagnostic only: show simplification vs native fit, do not choose a threshold."""
import glob
import json
import numpy as np
import shapely as S
from signed_region import Native,rings_of
from test_signed_region import topology


def run():
    n=Native(); result=[]
    for path in sorted(glob.glob('evidence-*.json')):
        row=json.load(open(path))['rows'][0]
        target,fit=(S.from_wkt(row[k]) for k in ('target_wkt','output_wkt'))
        native=n.render(target)
        values=[]
        for tolerance in (0.,.05,.1,.2,.4,.8):
            g=fit.simplify(tolerance,preserve_topology=True)
            values.append({'tolerance':tolerance,'vertices':sum(len(r) for p in rings_of(g) for r in p),'native_loss':n.loss(g,native),'iou':target.intersection(g).area/target.union(g).area,'topology':topology(g),'valid':g.is_valid})
        result.append({'seed':row['seed'],'name':row['name'],'frontier':values})
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
