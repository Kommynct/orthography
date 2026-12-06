"""Run the committed request without GitHub Actions; optional explicit Git publication."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid
from run import ROOT, IDENT


def main():
    p=argparse.ArgumentParser();p.add_argument('--run-key',default='local-'+uuid.uuid4().hex);p.add_argument('--publish',action='store_true');p.add_argument('--resume-from',type=Path);p.add_argument('--reuse',action='store_true');p.add_argument('--remote',default='origin');p.add_argument('--work',type=Path,default=ROOT/'.ci-work');a=p.parse_args()
    if not IDENT.fullmatch(a.run_key):raise ValueError('invalid run key')
    if a.reuse and a.resume_from:raise ValueError('choose reuse or resume')
    if a.reuse:
        from registry import find_complete
        from run import check_source
        match=find_complete(a.remote,check_source())
        if match:
            print('Existing verified evidence, not a rerun:',match['ref']);return 0
    base=a.work.resolve()/a.run_key;base.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    env.update(PYTHONUNBUFFERED='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1')
    env.pop('GITHUB_SHA',None)
    cmd=[sys.executable,str(ROOT/'ci/run.py'),'--all','--run-key',a.run_key,'--output',str(base/'results'),'--scratch',str(base/'scratch')]
    if a.resume_from:cmd+=['--resume-from',str(a.resume_from.resolve())]
    status=subprocess.run(cmd,cwd=ROOT,env=env).returncode
    if (base/'results').is_dir():
        cmd=[sys.executable,str(ROOT/'ci/publish.py'),'--source',str(base/'results'),'--run-key',a.run_key,'--remote',a.remote]
        if not a.publish:cmd+=['--verify-only']
        status=max(status,subprocess.run(cmd,cwd=ROOT,env=env).returncode)
    print('Local evidence:',base)
    return status


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError) as e:print(f'local: {e}',file=sys.stderr);raise SystemExit(2)
