"""Repair clearance-induced correspondence loss without redoing registration."""
import os,json
from concurrent.futures import ProcessPoolExecutor
from test_specificity import ROOT,describe,apply,graph_evidence,historical,CH,NAMES,load_font,families
import shapely as S
import numpy as np


def one(task):
    row,p,q=task;a,b=describe(p),describe(q);z=graph_evidence(a.p,apply(b.p,row['whole']['transform']));return {'id':row.get('id',row.get('font',row.get('bank'))),'pair':row.get('pair'),'split':row['split'],'relation':row.get('relation'),'original':row['graph'],'repaired':z}


def main():
    dest=ROOT/'.ci-output/phase110';rows=[json.loads(x) for x in (dest/'specificity.jsonl').read_text().splitlines()];families_by_id={f['id']:f for seed in (110071,110081) for f in families(seed)};fonts={name:load_font(name)[0] for name in NAMES};h=historical();tasks=[]
    for r in rows:
        if r['split'] in ('development','holdout'):f=families_by_id[r['id']];p,q=f['a'],f['b']
        elif r['split']=='conventional':p,q=[fonts[r['font']][CH.index(c)] for c in r['pair']]
        else:p,q=[h[c] for c in r['pair']]
        tasks.append((r,p,q))
    # Independent long-thin path counterexample (not a seed): regardless of
    # physical stroke width, bounded leaf removal must retain most of its spine.
    for width in (.001,.003,.01,.03):
        p=S.LineString([(0.,0.),(.8,0.)]).buffer(width,quad_segs=8);z=graph_evidence(p,p);assert z['status']=='witness' and min(z['retained_lengths'])>.7 and z['a']['unmatched_fraction']==z['b']['unmatched_fraction']==0.,(width,z)
    with ProcessPoolExecutor(max_workers=min(4,os.cpu_count() or 1)) as pool:
        with (dest/'specificity_graph_repaired.jsonl').open('w') as f:
            for i,r in enumerate(pool.map(one,tasks)):
                f.write(json.dumps(r,allow_nan=False)+'\n');f.flush();z=r['repaired'];print(i+1,len(tasks),r['id'],r['pair'],r['relation'],z['status'],[z[k]['unmatched_fraction'] for k in ('a','b')] if z['status']=='witness' else z.get('reason'),flush=True)


if __name__=='__main__':main()
