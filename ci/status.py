"""Concise agent-facing state, no expensive scientific computation."""
import argparse
import json
from run import ROOT, git, read_plan
from science import load


def main():
    p=argparse.ArgumentParser();p.add_argument('--remote',default=None);a=p.parse_args()
    state,protocol,hypotheses=load()
    req,_,_,plan=read_plan()
    result={'source_commit':git('rev-parse','HEAD'),'research':state,'request':req,'plan':plan,
            'next_hypotheses':[hypotheses[x['hypothesis']] for x in state['next_actions']],
            'continuation':state['continuation'],'history_search':'python ci/history.py search QUERY','zero_paid_github':True,'execution_policy':{'small_development':'chatgpt if suitable; otherwise explicit hosted slim','heavy':'explicit free hosted; chatgpt fallback','owner_worker':'explicit last resort only','hosted_push_marker':'ci/hosted-request.json','owner_worker_marker':'ci/owner-worker-request.json'}}
    if a.remote:
        from registry import refs
        from lease import owner
        result['published_refs']=refs(a.remote)
        result['active_claim']=owner(a.remote)
        result['recovery_refs']=git('ls-remote','--heads',a.remote,'refs/heads/recoveries/*').splitlines()
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
