"""Append-only CAS ownership, shared by Actions, direct Git and authorized connector workers."""
import argparse
import json
import os
import re
import subprocess
import sys
from run import ROOT, IDENT, check_source, fetch_exact, git, sha

BACKENDS = ('hosted', 'self-hosted', 'local', 'chatgpt')
SHA = re.compile(r'[0-9a-f]{40}\Z')


def ref():
    return 'refs/heads/claims/' + sha(ROOT/'ci/experiment.json')


def record(remote):
    row=git('ls-remote','--refs',remote,ref())
    if not row:return None,None
    commit,actual_ref=row.split('\t')
    if actual_ref!=ref() or not SHA.fullmatch(commit):raise ValueError('invalid claim ref')
    fetch_exact(remote,ref(),commit)
    data=json.loads(git('show',commit+':claim.json'))
    if data.get('schema') not in (1,2) or data.get('request_sha256')!=sha(ROOT/'ci/experiment.json') or not isinstance(data.get('source_commit'),str) or not SHA.fullmatch(data['source_commit']) or not isinstance(data.get('run_key'),str) or not IDENT.fullmatch(data['run_key']) or data.get('backend') not in BACKENDS:
        raise ValueError('invalid claim identity')
    state=data.get('state','active') if data['schema']==1 else data.get('state')
    if state not in ('active','released'):raise ValueError('invalid claim state')
    if state=='released' and (not isinstance(data.get('released_claim'),str) or not SHA.fullmatch(data['released_claim']) or git('rev-parse',commit+'^')!=data['released_claim']):
        raise ValueError('invalid release predecessor')
    if state=='released':
        prior=json.loads(git('show',data['released_claim']+':claim.json'))
        if prior.get('schema') not in (1,2) or prior.get('state','active')!='active' or any(prior.get(k)!=data[k] for k in ('source_commit','request_sha256','run_key','backend')):
            raise ValueError('release identity differs from active predecessor')
    return commit,dict(data,state=state)


def owner(remote):
    commit,data=record(remote)
    return commit if data and data['state']=='active' else None


def append(remote,expected,payload,message):
    env=dict(os.environ,GIT_AUTHOR_NAME='Orthography research',GIT_AUTHOR_EMAIL='orthography-research@users.noreply.github.com',GIT_COMMITTER_NAME='Orthography research',GIT_COMMITTER_EMAIL='orthography-research@users.noreply.github.com')
    def command(*args,data=None):
        return subprocess.check_output(['git','-C',str(ROOT),*args],input=data,text=True,env=env).strip()
    blob=command('hash-object','-w','--stdin',data=json.dumps(payload,sort_keys=True)+'\n')
    tree=command('mktree',data='100644 blob '+blob+'\tclaim.json\n')
    parent=['-p',expected] if expected else []
    commit=command('commit-tree',tree,*parent,'-m',message)
    subprocess.run(['git','-C',str(ROOT),'push','--atomic','--force-with-lease='+ref()+':'+(expected or ''),remote,commit+':'+ref()],check=True)
    return commit


def acquire(remote,run_key,backend):
    if not IDENT.fullmatch(run_key) or backend not in BACKENDS:raise ValueError('invalid claim identity')
    source=check_source()
    previous,data=record(remote)
    if data and data['state']=='active':raise ValueError('request already claimed; inspect owner and evidence before explicit recovery')
    payload={'schema':2,'state':'active','source_commit':source,'request_sha256':sha(ROOT/'ci/experiment.json'),'run_key':run_key,'backend':backend}
    return append(remote,previous,payload,'Claim request '+run_key)


def release(remote,expected):
    previous,data=record(remote)
    if not SHA.fullmatch(expected) or previous!=expected or not data or data['state']!='active':
        raise ValueError('claim changed or is missing; refusing release')
    payload=dict(data,schema=2,state='released',released_claim=expected)
    return append(remote,expected,payload,'Release request '+data['run_key'])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--remote',default='origin')
    subs=p.add_subparsers(dest='command',required=True)
    q=subs.add_parser('acquire');q.add_argument('run_key');q.add_argument('backend',choices=BACKENDS);q.add_argument('--reuse',action='store_true')
    q=subs.add_parser('release');q.add_argument('expected')
    subs.add_parser('status')
    a=p.parse_args()
    if a.command=='acquire':
        commit=acquire(a.remote,a.run_key,a.backend)
        match=None
        if a.reuse:
            from registry import find_complete
            match=find_complete(a.remote,check_source())
            if match:
                release(a.remote,commit)
                commit=''
                print('Existing verified evidence, not a rerun:',match['ref'])
        if 'GITHUB_OUTPUT' in os.environ:
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('lease='+commit+'\nreuse_after_claim='+str(bool(match)).lower()+'\n')
        if commit:print(commit)
    elif a.command=='status':
        commit,data=record(a.remote)
        if data and data['state']=='active':
            print(json.dumps(data,sort_keys=True));print('claim_commit='+commit)
        else:print('unclaimed')
    else:release(a.remote,a.expected)


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError) as e:
        print(f'lease: {e}',file=sys.stderr);raise SystemExit(2)
