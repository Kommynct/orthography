"""Create-only remote job ownership, shared by trusted Actions and direct Git workers."""
import argparse
import json
import os
import re
import subprocess
import sys
from run import ROOT, IDENT, check_source, git, sha

BACKENDS = ('hosted', 'self-hosted', 'local', 'chatgpt')
SHA = re.compile(r'[0-9a-f]{40}\Z')


def ref():
    return 'refs/heads/claims/' + sha(ROOT/'ci/experiment.json')


def owner(remote):
    row = git('ls-remote', '--refs', remote, ref())
    if not row:
        return None
    commit, actual_ref = row.split('\t')
    if actual_ref != ref() or not SHA.fullmatch(commit):
        raise ValueError('invalid claim ref')
    return commit


def acquire(remote, run_key, backend):
    if not IDENT.fullmatch(run_key) or backend not in BACKENDS:
        raise ValueError('invalid claim identity')
    source = check_source()
    if owner(remote):
        raise ValueError('request already claimed; inspect owner and evidence before explicit recovery')
    payload = json.dumps({'schema':1,'source_commit':source,'request_sha256':sha(ROOT/'ci/experiment.json'),'run_key':run_key,'backend':backend},sort_keys=True)+'\n'
    env = dict(os.environ, GIT_AUTHOR_NAME='Orthography research', GIT_AUTHOR_EMAIL='orthography-research@users.noreply.github.com', GIT_COMMITTER_NAME='Orthography research', GIT_COMMITTER_EMAIL='orthography-research@users.noreply.github.com')
    def command(*args, data=None):
        return subprocess.check_output(['git','-C',str(ROOT),*args],input=data,text=True,env=env).strip()
    blob = command('hash-object','-w','--stdin',data=payload)
    tree = command('mktree',data='100644 blob '+blob+'\tclaim.json\n')
    commit = command('commit-tree',tree,'-m','Claim request '+run_key)
    subprocess.run(['git','-C',str(ROOT),'push','--atomic','--force-with-lease='+ref()+':',remote,commit+':'+ref()],check=True)
    return commit


def release(remote, expected):
    if not SHA.fullmatch(expected) or owner(remote) != expected:
        raise ValueError('claim changed or is missing; refusing release')
    subprocess.run(['git','-C',str(ROOT),'push','--force-with-lease='+ref()+':'+expected,remote,':'+ref()],check=True)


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
        commit=owner(a.remote)
        if commit:
            git('fetch','--no-tags',a.remote,ref())
            if git('rev-parse','FETCH_HEAD')!=commit:raise ValueError('claim changed during fetch')
            print(git('show',commit+':claim.json'))
            print('claim_commit='+commit)
        else:print('unclaimed')
    else:release(a.remote,a.expected)


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError) as e:
        print(f'lease: {e}',file=sys.stderr);raise SystemExit(2)
