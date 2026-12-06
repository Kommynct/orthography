"""Opt-in offline worker for a dedicated trusted checkout; never install or start automatically."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from run import ROOT, atomic_json, git, sha


def main():
    p=argparse.ArgumentParser();p.add_argument('--remote',default='origin');p.add_argument('--state',type=Path,default=ROOT/'.ci-work/worker.json');a=p.parse_args()
    if git('status','--porcelain','--untracked-files=no'):raise ValueError('dedicated checkout must be clean')
    state=a.state.resolve();state.parent.mkdir(parents=True,exist_ok=True)
    # An exclusive file lock prevents overlapping timers. Linux is the supported host.
    import fcntl
    with state.with_suffix('.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        git('fetch','--no-tags',a.remote,'main')
        commit=git('rev-parse','FETCH_HEAD')
        # Reject a rewritten main rather than blindly running arbitrary new history.
        if not subprocess.run(['git','merge-base','--is-ancestor','HEAD',commit],cwd=ROOT).returncode==0:raise ValueError('remote main is not a descendant of checkout; review manually')
        git('switch','--detach',commit)
        marker=ROOT/'ci/owner-worker-request.json'
        if not marker.is_file():
            print('No explicit owner-worker dispatch; skip');return 0
        from dispatch import verify
        try:verify(ROOT/'ci/experiment.json',marker,'local')
        except (ValueError,OSError,KeyError,TypeError):
            print('Owner-worker marker does not match current request; skip');return 0
        fingerprint=sha(ROOT/'ci/experiment.json')
        old=json.loads(state.read_text()) if state.exists() else {}
        if old.get('request_sha256')==fingerprint:
            print('Request already attempted; inspect its evidence instead of repeating automatically');return 0
        from uuid import uuid4
        key='offline-'+uuid4().hex
        atomic_json(state,{'source_commit':commit,'request_sha256':fingerprint,'run_key':key,'status':'started'})
        code=subprocess.run([sys.executable,str(ROOT/'ci/local.py'),'--publish','--reuse','--remote',a.remote,'--run-key',key],cwd=ROOT).returncode
        atomic_json(state,{'source_commit':commit,'request_sha256':fingerprint,'run_key':key,'status':'attempted','exit_code':code})
        return code


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,subprocess.CalledProcessError) as e:print(f'worker: {e}',file=sys.stderr);raise SystemExit(2)
