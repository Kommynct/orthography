"""Compare independent run evidence without conflating protocols or environments."""
import argparse
import json
import math
from pathlib import Path
from run import check_size


def load_shard(path):
    m=json.loads((path/'manifest.json').read_text())
    if check_size(path)!=m['files'] or m['status'] not in ('assertions-completed','completed-unqualified') or m.get('release_qualified') is not False:
        raise ValueError('invalid or incomplete shard')
    return m


def compare(a,b,relative=0.,absolute=0.):
    if not all(math.isfinite(x) and x>=0 for x in (relative,absolute)):
        raise ValueError('invalid tolerances')
    ma,mb=load_shard(a),load_shard(b)
    if any(ma[k]!=mb[k] for k in ('source_commit','request_sha256','shard')):
        raise ValueError('parity requires same committed protocol, request and shard')
    if ma['run_key']==mb['run_key']:
        raise ValueError('parity requires independent executions')
    def sig(m):
        return [(s['script'],s['args'],s['evidence'],s['status']) for s in m['steps']]
    if sig(ma)!=sig(mb):raise ValueError('task mismatch')
    ea,eb=ma['environment'],mb['environment']
    envdiff={k:[ea.get(k),eb.get(k)] for k in sorted(ea.keys()|eb.keys()) if ea.get(k)!=eb.get(k)}
    fa={x['path']:x['sha256'] for x in ma['files'] if not x['path'].endswith('.log')}
    fb={x['path']:x['sha256'] for x in mb['files'] if not x['path'].endswith('.log')}
    differences=[p for p in sorted(fa.keys()|fb.keys()) if fa.get(p)!=fb.get(p)]
    # Structured metrics are separately compared by identity and protocol, not raw file hash.
    from metrics import collect_metrics
    def rows(path):
        return {(r['candidate'],r['protocol'],r['metric'],r['unit'],r['direction']):r['value'] for r in collect_metrics(path)}
    ra,rb=rows(a),rows(b)
    metric_differences=[{'key':list(k),'a':ra.get(k),'b':rb.get(k)} for k in sorted(ra.keys()|rb.keys()) if k not in ra or k not in rb or not math.isclose(ra[k],rb[k],rel_tol=relative,abs_tol=absolute)]
    return {'scope':'independent execution parity only, not reading evidence','environment_differences':envdiff,'nonlog_file_differences':differences,'metric_differences':metric_differences,'metric_count':len(ra),'exact_nonlog_parity':bool(fa) and not differences,'metric_parity':bool(ra) and not metric_differences}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('first',type=Path);p.add_argument('second',type=Path);p.add_argument('--relative',type=float,default=0);p.add_argument('--absolute',type=float,default=0);p.add_argument('--require',choices=('exact','metrics'),default='exact');a=p.parse_args()
    result=compare(a.first,a.second,a.relative,a.absolute);print(json.dumps(result,indent=2));raise SystemExit(int(not result['exact_nonlog_parity' if a.require=='exact' else 'metric_parity']))
