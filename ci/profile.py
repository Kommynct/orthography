"""Inspect measured task resource use and advisory timeout estimates; no scheduler changes."""
import argparse
import json
import math
from pathlib import Path
import statistics
from collections import defaultdict


def summarize(paths):
    groups=defaultdict(list)
    for root in paths:
        for p in root.rglob('manifest.json'):
            m=json.loads(p.read_text())
            for s in m.get('steps',[]):
                if s.get('status')=='pass' and isinstance(s.get('seconds'),(int,float)):
                    key=(s['script'],tuple(s['args']))
                    groups[key].append(s)
    rows=[]
    for (script,args),steps in sorted(groups.items()):
        secs=[s['seconds'] for s in steps]
        rss=[s['maxrss_kib'] for s in steps if 'maxrss_kib' in s]
        rows.append({'script':script,'args':list(args),'samples':len(steps),'median_seconds':statistics.median(secs),'max_seconds':max(secs),'maxrss_kib':max(rss) if rss else None,'advisory_timeout_seconds':max(30,math.ceil(3*max(secs)+10))})
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results',type=Path,nargs='+');a=p.parse_args()
    print(json.dumps({'warning':'Advisory task-only estimate, excludes setup and publication; group by runtime before changing a reviewed budget.','tasks':summarize(a.results)},indent=2))
