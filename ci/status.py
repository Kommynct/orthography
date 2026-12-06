"""Small, local-first status; full plans and remote history are opt-in."""
import argparse
import json
from run import git, read_plan, ROOT
from science import load


def summary(state, hypotheses, request, plan, source, full=False):
    result={'source_commit':source,'phase':state['phase'],'qualification':state['qualification'],
            'gates':{k:v['status'] for k,v in state['gates'].items()},
            'next':[{'id':row['hypothesis'],'reason':row['reason']} for row in state['next_actions']],
            'request':{'id':request['request_id'],'idle':request['request_id']=='idle'},
            'active_report':state['active_report'],'start_here':'PROJECT_STATE.md'}
    if request['request_id']!='idle':
        result['request'].update(suite=request['suite'],strategy=plan['strategy'],reserved_runner_minutes=plan['reserved_runner_minutes'],reserved_compute_micros=plan['reserved_compute_micros'])
    if full:result.update(research=state,request_detail=request,plan=plan,next_hypotheses=[hypotheses[x['hypothesis']] for x in state['next_actions']])
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--remote');p.add_argument('--full',action='store_true');a=p.parse_args()
    state,_,hypotheses=load();request,_,_,plan=read_plan();source=git('rev-parse','HEAD')
    result=summary(state,hypotheses,request,plan,source,a.full)
    if a.remote:
        from registry import refs
        from lease import owner
        result['published_refs']=refs(a.remote,None if a.full else source)
        if request['request_id']!='idle':result['active_claim']=owner(a.remote)
        if a.full:result['recovery_refs']=git('ls-remote','--heads',a.remote,'refs/heads/recoveries/*').splitlines()
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
