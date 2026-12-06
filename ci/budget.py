"""Conservative repository-only monthly estimate, not an account billing limit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
import json
import math
import os
from urllib.parse import urlencode
from urllib.request import Request,urlopen

RATES={'ubuntu-slim':2000,'ubuntu-24.04':6000,'ubuntu-22.04':6000,'ubuntu-26.04':6000,'ubuntu-latest':6000,'ubuntu-24.04-arm':5000,'ubuntu-22.04-arm':5000,'ubuntu-26.04-arm':5000}
PROJECT_MONTHLY_MICROS=9_000_000
PROJECT_ARTIFACT_BYTES=300*1024**2


def rate(label):
    return RATES[label]


def instant(value):
    return datetime.fromisoformat(value.replace('Z','+00:00'))


def job_cost(job,month):
    if job.get('conclusion')=='skipped':return 0
    labels=job.get('labels',[])
    if 'self-hosted' in labels:return 0
    matches=[rate(label) for label in labels if label in RATES]
    if len(matches)!=1:raise ValueError('unknown hosted runner label: '+repr(labels))
    start,end=job.get('started_at'),job.get('completed_at')
    if not start or not end:raise ValueError('unfinished job cannot be priced')
    a,b=instant(start),instant(end)
    if b<a:raise ValueError('negative job duration')
    if b<month:return 0
    return max(1,math.ceil((b-a).total_seconds()/60))*matches[0]


def fetch_json(path,params):
    api=os.environ.get('GITHUB_API_URL','https://api.github.com').rstrip('/')
    repo=os.environ['GITHUB_REPOSITORY']
    url=api+'/repos/'+repo+path+'?'+urlencode(params)
    request=Request(url,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    with urlopen(request,timeout=15) as response:return json.load(response)


def pages(path,key,params=None,limit=1000):
    rows=[];page=1
    while True:
        data=fetch_json(path,dict(params or {},per_page=100,page=page))
        if data['total_count']>limit:raise ValueError('ledger query too large; review usage manually')
        items=data[key]
        rows.extend(items)
        if len(items)<100:return rows
        page+=1


def estimate(now,current_run=None,current_attempt=1):
    month=now.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    # Include runs created shortly before the month to cover boundary-spanning jobs.
    since=(month-timedelta(days=8)).isoformat().replace('+00:00','Z')
    runs=pages('/actions/runs','workflow_runs',{'created':'>='+since})
    attempts=[]
    for row in runs:
        if row.get('actor',{}).get('login')=='dependabot[bot]' and row.get('path','').startswith('dynamic/dependabot/'):continue
        latest=int(row['run_attempt'])
        if row['id']==current_run:
            latest=min(latest,current_attempt-1)
        elif row['status']!='completed':
            if row['status'] in ('queued','requested','waiting','pending'):
                # This admission is serialized with other explicit research and verification jobs.
                # Earlier attempts may already have consumed compute.
                latest-=1
            else:raise ValueError('another running workflow prevents safe estimate')
        for attempt in range(1,latest+1):attempts.append((row['id'],attempt))
    def costs(item):
        rid,attempt=item
        jobs=pages(f'/actions/runs/{rid}/attempts/{attempt}/jobs','jobs',limit=500)
        return sum(job_cost(job,month) for job in jobs)
    with ThreadPoolExecutor(max_workers=6) as pool:
        used=sum(pool.map(costs,attempts))
    return {'month_utc':month.strftime('%Y-%m'),'completed_attempts_checked':len(attempts),'estimated_used_micros':used}


def admission(used,reserve,cap=PROJECT_MONTHLY_MICROS):
    if any(type(x) is not int or x<0 for x in (used,reserve,cap)):raise ValueError('invalid estimate')
    return used+reserve<=cap


def artifact_bytes():
    rows=pages('/actions/artifacts','artifacts',limit=1000)
    sizes=[r['size_in_bytes'] for r in rows if not r.get('expired')]
    if any(type(s) is not int or s<0 for s in sizes):raise ValueError('invalid artifact inventory')
    return sum(sizes)


def main():
    p=argparse.ArgumentParser();p.add_argument('--reserve-micros',type=int,default=0);p.add_argument('--reserve-artifact-bytes',type=int,default=0);a=p.parse_args()
    if min(a.reserve_micros,a.reserve_artifact_bytes)<0:raise ValueError('negative reservation')
    run=os.environ.get('GITHUB_RUN_ID')
    result=estimate(datetime.now(timezone.utc),int(run) if run else None,int(os.environ.get('GITHUB_RUN_ATTEMPT','1')))
    used=result['estimated_used_micros'];reserve=a.reserve_micros
    stored=artifact_bytes() if a.reserve_artifact_bytes else None
    storage_ok=stored is None or stored+a.reserve_artifact_bytes<=PROJECT_ARTIFACT_BYTES
    result.update(artifact_bytes=stored,reserved_artifact_bytes=a.reserve_artifact_bytes,project_artifact_cap_bytes=PROJECT_ARTIFACT_BYTES,artifact_admitted=storage_ok,project_cap_micros=PROJECT_MONTHLY_MICROS,reserved_micros=reserve,remaining_after_reservation_micros=PROJECT_MONTHLY_MICROS-used-reserve,admitted=admission(used,reserve) and storage_ok,scope='repository-only estimate; excludes other repositories, cloud sandboxes, account-wide storage billing and possible deleted runs; not billing enforcement')
    print(json.dumps(result,indent=2))
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            out.write(f"\nCompute estimate: repository used ${used/1e6:.3f}, reserve ${reserve/1e6:.3f}, project cap ${PROJECT_MONTHLY_MICROS/1e6:.2f}. Not account billing.\n")
    raise SystemExit(0 if result['admitted'] else 2)


if __name__=='__main__':main()
