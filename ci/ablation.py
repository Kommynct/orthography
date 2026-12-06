"""Compare declared matched ablations by protocol; no global fitness or inferred causal claim."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import statistics
from metrics import validate


def rows(path,candidate):
    out={}
    for r in json.loads(path.read_text()):
        validate(r)
        if r['candidate']!=candidate:continue
        key=(r['metric'],r['protocol'],r['unit'],r['direction'])
        if key in out:raise ValueError('duplicate metric in ablation')
        out[key]=r['value']
    if not out:raise ValueError('candidate has no metric evidence')
    return out


def summarize(plan,root):
    if not plan.get('factor') or not isinstance(plan.get('fixed_controls'),dict) or not plan['fixed_controls'] or not plan['pairs']:
        raise ValueError('declare factor, fixed controls and paired replicates')
    ids=set();groups=defaultdict(list);missing=[]
    for p in plan['pairs']:
        if p['replicate'] in ids:raise ValueError('duplicate replicate')
        ids.add(p['replicate'])
        a=rows(root/p['baseline_metrics'],p['baseline_candidate'])
        b=rows(root/p['variant_metrics'],p['variant_candidate'])
        for key in sorted(a.keys()|b.keys()):
            if key not in a or key not in b:missing.append({'replicate':p['replicate'],'metric':list(key)});continue
            groups[key].append(b[key]-a[key])
    output=[]
    rng=random.Random(0)
    for key,values in sorted(groups.items()):
        n=len(values);ci=None
        if n>=2:
            bootstrap=sorted(statistics.mean(rng.choices(values,k=n)) for _ in range(2000))
            ci=[bootstrap[50],bootstrap[1949]]
        output.append({'metric':list(key),'n_paired_runs':n,'paired_deltas':values,'mean_delta':statistics.mean(values),'conditional_bootstrap_95_percentile':ci})
    return {'factor':plan['factor'],'declared_fixed_controls':plan['fixed_controls'],'scope':'conditional on declared paired runs, not human population uncertainty or proven causality','missing':missing,'comparisons':output}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('plan',type=Path);a=p.parse_args();print(json.dumps(summarize(json.loads(a.plan.read_text()),a.plan.parent),indent=2))
