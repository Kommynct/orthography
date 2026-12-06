"""Run the committed request without GitHub Actions; optional explicit Git publication."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid
from run import ROOT, IDENT, check_source, read_plan, require_active


def main():
    p=argparse.ArgumentParser();p.add_argument('--run-key');p.add_argument('--publish',action='store_true');p.add_argument('--backend',choices=('local','chatgpt'),default='local');p.add_argument('--resume-from',type=Path);p.add_argument('--recover-from',type=Path);p.add_argument('--reuse',action='store_true');p.add_argument('--remote',default='origin');p.add_argument('--work',type=Path,default=ROOT/'.ci-work');p.add_argument('--jobs',type=int,choices=(1,2),default=1);p.add_argument('--threads',type=int);a=p.parse_args()
    require_active(read_plan()[0])
    a.run_key=a.run_key or a.backend+'-'+uuid.uuid4().hex
    if not IDENT.fullmatch(a.run_key):raise ValueError('invalid run key')
    if a.reuse and (a.resume_from or a.recover_from):raise ValueError('choose reuse or explicit recovery/resume')
    if a.reuse:
        from registry import find_complete
        match=find_complete(a.remote,check_source())
        if match:
            print('Existing verified evidence, not a rerun:',match['ref']);return 0
    base=a.work.resolve()/a.run_key;base.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    cores=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else (os.cpu_count() or 1)
    threads=a.threads if a.threads is not None else max(1,min(2,cores//a.jobs))
    if threads<1 or a.jobs*threads>cores:raise ValueError('job/thread allocation exceeds available CPUs')
    env.update(ORTHOGRAPHY_EXECUTION_BACKEND=a.backend,PYTHONUNBUFFERED='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS='1')
    claim=None
    if a.publish:
        from lease import acquire
        claim=acquire(a.remote,a.run_key,a.backend)
        if a.reuse:
            match=find_complete(a.remote,check_source())
            if match:
                from lease import release
                release(a.remote,claim)
                base.rmdir()
                print('Existing verified evidence, not a rerun:',match['ref']);return 0
    env.pop('GITHUB_SHA',None)
    cmd=[sys.executable,str(ROOT/'ci/run.py'),'--all','--jobs',str(a.jobs),'--run-key',a.run_key,'--output',str(base/'results'),'--scratch',str(base/'scratch')]
    if a.resume_from:cmd+=['--resume-from',str(a.resume_from.resolve())]
    if a.recover_from:cmd+=['--recover-from',str(a.recover_from.resolve())]
    status=subprocess.run(cmd,cwd=ROOT,env=env).returncode
    if (base/'results').is_dir():
        cmd=[sys.executable,str(ROOT/'ci/publish.py'),'--source',str(base/'results'),'--run-key',a.run_key,'--remote',a.remote]
        if not a.publish:cmd+=['--prepare-dir',str(base/'publication')]
        status=max(status,subprocess.run(cmd,cwd=ROOT,env=env).returncode)
    if claim and status==0:
        from lease import release
        release(a.remote,claim)
    elif claim:
        print('Claim retained for explicit recovery:',claim)
    print('Local evidence:',base)
    return status


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,subprocess.CalledProcessError) as e:print(f'local: {e}',file=sys.stderr);raise SystemExit(2)
