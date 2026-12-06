"""On-demand OSV review of public pinned package versions; no private data or Actions jobs."""
import json
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from run import ROOT


def main():
    pins=dict(line.strip().split('==') for line in (ROOT/'ci/constraints.txt').read_text().splitlines() if line.strip() and not line.startswith('#'))
    pins['torch']='2.10.0'
    queries=[{'package':{'name':n,'ecosystem':'PyPI'},'version':v} for n,v in sorted(pins.items())]
    results=[]
    pending=[(i,q) for i,q in enumerate(queries)]
    found=[set() for _ in queries]
    for _ in range(10):
        if not pending:break
        request=Request('https://api.osv.dev/v1/querybatch',data=json.dumps({'queries':[q for _,q in pending]}).encode(),headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=30) as response:rows=json.load(response)['results']
        if len(rows)!=len(pending):raise ValueError('OSV response count mismatch')
        next_pending=[]
        for (i,q),r in zip(pending,rows):
            found[i].update(x['id'] for x in r.get('vulns',[]))
            if r.get('next_page_token'):next_pending.append((i,dict(q,page_token=r['next_page_token'])))
        pending=next_pending
    if pending:raise ValueError('OSV pagination incomplete')
    for q,ids in zip(queries,found):
        results.append({'package':q['package']['name'],'version':q['version'],'advisory_ids':sorted(ids)})
    print(json.dumps({'checked_utc':datetime.now(timezone.utc).isoformat(),'scope':'OSV PyPI advisory IDs only; native dependencies excluded; absence is not a security guarantee','packages':results},indent=2))


if __name__=='__main__':main()
