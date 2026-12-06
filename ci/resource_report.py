"""Advisory measured resource estimates with exact provenance and inherited-run deduplication."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
from collections import defaultdict
from run import check_size,sha


def summarize(paths):
    groups=defaultdict(list);seen={}
    for root in paths:
        for p in sorted(root.rglob('manifest.json')):
            m=json.loads(p.read_text())
            if m.get('schema')!=2 or not isinstance(m.get('steps'),list):continue
            if check_size(p.parent)!=m.get('files'):raise ValueError('invalid result inventory: '+str(p))
            identity=(m['source_commit'],m['request_sha256'],m['run_key'],m['shard'])
            digest=sha(p)
            if identity in seen:
                if seen[identity]!=digest:raise ValueError('conflicting original shard identity')
                continue
            seen[identity]=digest
            environment=json.dumps(m.get('environment'),sort_keys=True,separators=(',',':'),allow_nan=False)
            runtime=hashlib.sha256(environment.encode()).hexdigest()
            for s in m['steps']:
                seconds=s.get('seconds')
                if s.get('status')=='pass' and type(seconds) in (float,int) and math.isfinite(seconds) and seconds>=0:
                    key=(m['source_commit'],runtime,s['script'],tuple(s['args']),s['evidence'])
                    groups[key].append(s)
    rows=[]
    for (source,runtime,script,args,evidence),steps in sorted(groups.items()):
        secs=[s['seconds'] for s in steps]
        rss=[s['maxrss_kib'] for s in steps if 'maxrss_kib' in s]
        rows.append({'source_commit':source,'environment_sha256':runtime,'script':script,'args':list(args),'evidence':evidence,'independent_shard_count':len(steps),'median_seconds':statistics.median(secs),'max_seconds':max(secs),'maxrss_kib':max(rss) if rss else None,'advisory_timeout_seconds':max(30,math.ceil(3*max(secs)+10))})
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results',type=Path,nargs='+');a=p.parse_args()
    print(json.dumps({'warning':'Exact-source/environment task-only estimates; deduplicated original shard manifests. Excludes setup and publication. No automatic budget changes.','tasks':summarize(a.results)},indent=2))
