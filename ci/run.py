"""Bounded, backend-neutral experiment execution. Never promotes research results."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.metadata as metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = 'SHA256SUMS_PHASE109'
POLICY = {'max_runner_minutes': 180, 'max_parallel': 2, 'max_shards': 8,
          'setup_cleanup_minutes': 10, 'plan_minutes': 5, 'publish_minutes': 8,
          'max_result_bytes': 24 * 1024**2, 'max_result_files': 1000}
IDENT = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z')


def step(script, seconds, args=(), evidence='assertion', writes=()):
    return dict(script=script, args=list(args), timeout_seconds=seconds,
                evidence=evidence, writes=list(writes))


SUITES = {
    'core': [step('smoke_check.py', 180),
             step('phase104/solver_regression.py', 120, writes=['phase104/solver_regression.json']),
             step('phase105/test_path_evidence.py', 60, evidence='stored-evidence-assertion', writes=['phase105/path_evidence_validation.json']),
             step('ci/phase109_checks.py', 180, ['synthetic'])],
    'structure': [step('phase105/test_path_pruning.py', 180, writes=['phase105/path_pruning_validation.json']),
                  step('phase106/test_medial.py', 180, writes=['phase106/medial_regression.json']),
                  step('phase107/test_geometry.py', 300, writes=['phase107/geometry_tests.json']),
                  step('phase108/test_correspondence.py', 180, evidence='mixed-fresh-and-stored-assertions', writes=['phase108/correspondence_tests.json'])],
    'envelope': [step('phase105/test_sampling_guard.py', 180, evidence='stored-evidence-assertion', writes=['phase105/sampling_guard_tests.json']),
                 step('phase106/test_envelope.py', 600, writes=['phase106/envelope_validation.json','phase106/rejected105_replay.npz']),
                 step('ci/phase109_checks.py', 300, ['replay'], writes=['phase109/replay.json'])],
    'resume': [step('phase104/solver_regression.py', 900, ['--native-resume'], writes=['phase104/solver_regression.json'])],
    'development-core': [step('ci/test_witness_contract.py', 30)],
}


PROFILES = {'quick': ('core',), 'observer': ('core','structure'), 'solver': ('core','envelope','resume'), 'synthesis': ('core','structure','envelope','resume'), 'full': ('core','structure','envelope','resume'), 'development': ('development-core',)}

def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as handle:
        tmp=Path(handle.name)
        try:
            handle.write(json.dumps(value,indent=2,allow_nan=False)+'\n')
            handle.flush();os.fsync(handle.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True);raise
    try:
        tmp.replace(path)
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:tmp.unlink(missing_ok=True)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def git(*args, root=ROOT):
    return subprocess.check_output(['git','-C',str(root),*args], text=True).strip()


def fetch_exact(remote,ref,expected):
    """Fetch an advertised immutable object without shared FETCH_HEAD races."""
    if not re.fullmatch(r'[0-9a-f]{40}',expected):raise ValueError('invalid advertised object')
    temporary='refs/orthography-fetch/'+uuid.uuid4().hex
    try:
        git('fetch','--no-tags','--no-write-fetch-head',remote,ref+':'+temporary)
        if git('rev-parse',temporary)!=expected:raise ValueError('advertised ref changed during fetch')
        return expected
    finally:
        git('update-ref','-d',temporary)


def safe_rel(s):
    if not isinstance(s, str) or not s or '\\' in s or any(x in ('', '.', '..') for x in s.split('/')) or Path(s).is_absolute():
        raise ValueError('unsafe relative path')
    return Path(s)


def read_plan(path=ROOT/'ci/experiment.json'):
    data = json.loads(path.read_text())
    fields={'request_id','suite','max_runner_minutes','experiments'}
    if not isinstance(data,dict) or (set(data)-{'runtime'}) not in (fields, fields|{'stage','hypothesis'}):
        raise ValueError('invalid request fields')
    if not isinstance(data['request_id'],str) or not IDENT.fullmatch(data['request_id']):
        raise ValueError('invalid request id')
    if data['suite'] not in PROFILES:
        raise ValueError('unknown regression profile')
    runtime=data.get('runtime','locked')
    if runtime not in ('locked','stdlib') or (runtime=='stdlib')!=(data['suite']=='development'):
        raise ValueError('stdlib requires development suite; all independent regression profiles require locked runtime')
    if runtime=='stdlib' and data.get('stage') not in (None,'observer','solver','infrastructure','ablation'):
        raise ValueError('development runtime cannot synthesize, qualify or evaluate human reading')
    budget = data['max_runner_minutes']
    if type(budget) is not int or not 1 <= budget <= POLICY['max_runner_minutes']:
        raise ValueError('invalid runner-minute budget')
    jobs = data['experiments']
    if not isinstance(jobs,list) or len(jobs)>POLICY['max_shards']:
        raise ValueError('invalid number of experiment shards')
    ids = set(SUITES)|{'__batch','inheritance'}
    for job in jobs:
        if not isinstance(job,dict) or set(job) not in ({'id','steps'}, {'id','steps','resume_capable'}) or not isinstance(job['id'],str) or not IDENT.fullmatch(job['id']) or job['id'] in ids:
            raise ValueError('invalid or duplicate shard id')
        ids.add(job['id'])
        if 'resume_capable' in job and type(job['resume_capable']) is not bool: raise ValueError('invalid resume capability')
        if not isinstance(job['steps'],list) or not 1 <= len(job['steps']) <= 12:
            raise ValueError('invalid step count')
        for s in job['steps']:
            if not isinstance(s,dict) or set(s) != {'script','args','timeout_seconds'}:
                raise ValueError('invalid step fields')
            p=safe_rel(s['script'])
            if len(p.parts)<2 or not re.fullmatch(r'phase[0-9]+|ci',p.parts[0]) or p.suffix!='.py' or not (ROOT/p).is_file() or not (ROOT/p).resolve().is_relative_to(ROOT):
                raise ValueError('expected an existing repository Python entry point')
            if not isinstance(s['args'],list) or len(s['args'])>128 or not all(isinstance(a,str) and '\x00' not in a and len(a)<=4096 for a in s['args']):
                raise ValueError('invalid arguments')
            if type(s['timeout_seconds']) is not int or not 1 <= s['timeout_seconds'] <= 7200:
                raise ValueError('invalid step timeout')
    from science import validate_request
    validate_request(data)
    reg={k:SUITES[k] for k in (PROFILES[data['suite']])}
    exp={j['id']:[step(s['script'],s['timeout_seconds'],s['args'],evidence='experiment') for s in j['steps']] for j in jobs}
    from budget import rate
    def choose(seconds):
        minutes=math.ceil(seconds/60)+(2 if runtime=='stdlib' else POLICY['setup_cleanup_minutes'])
        return {'timeout_minutes':minutes,'runner':'ubuntu-slim' if runtime=='stdlib' and minutes<=14 else 'ubuntu-24.04'}
    def matrix(jobs):
        return {'include':[dict(id=k,**choose(sum(s['timeout_seconds']+10 for s in v))) for k,v in jobs.items()]}
    rm,em=matrix(reg),matrix(exp)
    rows=rm['include']+em['include']
    matrix_minutes=sum(j['timeout_minutes'] for j in rows)
    matrix_cost=sum(j['timeout_minutes']*rate(j['runner']) for j in rows)
    batch=choose(sum(s['timeout_seconds']+10 for steps in [*reg.values(),*exp.values()] for s in steps))
    batch_timeout=batch['timeout_minutes']
    batch_cost=batch_timeout*rate(batch['runner'])
    strategy='batch' if batch_timeout<=40 and batch_cost<=matrix_cost else 'matrix'
    total=POLICY['plan_minutes']+POLICY['publish_minutes']+(batch_timeout if strategy=='batch' else matrix_minutes)
    reserved=(POLICY['plan_minutes']+POLICY['publish_minutes'])*rate('ubuntu-slim')+(batch_cost if strategy=='batch' else matrix_cost)
    if total>budget:
        raise ValueError(f'plan reserves {total} runner-minutes, above requested {budget}')
    return data,reg,exp,{'regressions':rm,'experiments':em,'reserved_runner_minutes':total,'reserved_compute_micros':reserved,'reserved_artifact_bytes':len(rows)*(POLICY['max_result_bytes']+1024**2),'has_experiments':bool(exp),'strategy':strategy,'batch_timeout_minutes':batch_timeout,'batch_runner':batch['runner'],'matrix_compute_minutes':matrix_minutes,'runtime':runtime}


def require_active(request):
    if request['request_id']=='idle':raise ValueError('no active request; prepare a reviewed experiment first')


def write_outputs(values):
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            for k,v in values.items():
                f.write(k+'='+json.dumps(v,separators=(',',':'))+'\n')
    print(json.dumps(values,indent=2))


def check_source():
    if git('status','--porcelain','--untracked-files=no'):
        raise ValueError('tracked source is dirty; commit first')
    subprocess.run(['sha256sum','-c','--quiet',REFERENCE],cwd=ROOT,check=True)
    from freeze import verify
    verify()
    return git('rev-parse','HEAD')


def environment(runtime='locked'):
    if runtime=='stdlib':
        return {'environment_id':'stdlib-development-v1','scope':'nonqualifying stdlib development only','python':platform.python_version(),'platform':platform.platform(),'python_executable_sha256':sha(Path(sys.executable).resolve()),'cpu_count':os.cpu_count(),'available_cpus':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count(),'reference_packages_match':False,'reference_fonts_match':False}
    packages = ('numpy','scipy','torch','scikit-image','shapely','pillow','cairosvg','cairocffi','fonttools')
    fonts={}
    for name in ('DejaVu Sans Mono','Liberation Mono','Noto Sans Mono'):
        family,file=subprocess.check_output(['fc-match','-f','%{family}\n%{file}',name],text=True).splitlines()
        if name not in family.split(','):
            raise ValueError(f'font fallback: {name} -> {family}')
        fonts[name]={'family':family,'sha256':sha(Path(file))}
    versions={p:metadata.version(p) for p in packages}
    import shapely
    import cairocffi
    from PIL import features
    native={'libc':list(platform.libc_ver()),'geos':shapely.geos_version_string,
            'cairo':cairocffi.cairo_version_string(),'freetype':features.version_module('freetype2'),
            'shapely_extension_sha256':sha(Path(shapely.lib.__file__))}
    reference=json.loads((ROOT/'environment.json').read_text())
    return {'python':platform.python_version(),'platform':platform.platform(),'cpu_count':os.cpu_count(),'available_cpus':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count(),
            'packages':versions,'fonts':fonts,'native':native,'python_executable_sha256':sha(Path(sys.executable).resolve()),
            'installed_distributions':sorted([d.metadata['Name'],d.version] for d in metadata.distributions() if d.metadata['Name']),
            'environment_id':os.environ.get('ORTHOGRAPHY_ENVIRONMENT','unlocked'),
            'threads':{k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},'reference_python_matches':platform.python_version()==reference['python'],
            'reference_packages_match':versions==reference['packages'],'reference_fonts_match':fonts==reference['fonts']}


def same_environment(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def snapshot(root):
    result={}
    for path in root.rglob('*'):
        rel=path.relative_to(root)
        if rel.parts[0]=='.ci-output' or '__pycache__' in rel.parts:
            continue
        if path.is_symlink():
            raise ValueError(f'symlink in work tree: {rel}')
        if path.is_file():
            result[str(rel)]=sha(path)
        elif not path.is_dir():
            raise ValueError(f'nonregular work tree entry: {rel}')
    return result


def copy_outputs(src,dst):
    if not src.exists():
        return
    for p in sorted(src.rglob('*')):
        if p.is_symlink() or (not p.is_dir() and not p.is_file()):
            raise ValueError('nonregular output entry')
        if p.is_file():
            target=dst/p.relative_to(src)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)


def inventory(out):
    entries=[]
    for p in sorted(out.rglob('*')):
        if p.is_symlink() or (not p.is_dir() and not p.is_file()):
            raise ValueError('nonregular result entry')
        if p.is_file() and p!=out/'manifest.json':
            entries.append({'path':str(p.relative_to(out)),'bytes':p.stat().st_size,'sha256':sha(p)})
    return entries


def check_size(out):
    entries=inventory(out)
    manifest=out/'manifest.json'
    manifest_size=manifest.stat().st_size if manifest.exists() else 0
    if len(entries)+1>POLICY['max_result_files'] or sum(x['bytes'] for x in entries)+manifest_size>POLICY['max_result_bytes']:
        raise ValueError('result storage cap exceeded; retain raw scratch, explicitly reduce output or raise reviewed policy')
    return entries


def execute(command,cwd,log,seconds,env=None):
    start=time.monotonic()
    with log.open('wb') as f:
        p=subprocess.Popen(command,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env=env)
        usage=None
        def wait_until(deadline):
            nonlocal usage
            while True:
                pid,status,usage_now=os.wait4(p.pid,os.WNOHANG)
                if pid:
                    usage=usage_now
                    p.returncode=os.waitstatus_to_exitcode(status)
                    return p.returncode
                remaining=deadline-time.monotonic()
                if remaining<=0:raise subprocess.TimeoutExpired(command,seconds)
                time.sleep(min(.05,remaining))
        try:
            code=wait_until(start+seconds)
        except (subprocess.TimeoutExpired,KeyboardInterrupt):
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:wait_until(time.monotonic()+10)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                _,status,usage=os.wait4(p.pid,0)
                p.returncode=os.waitstatus_to_exitcode(status)
            code=124
    row={'exit_code':code,'status':'pass' if code==0 else 'timeout' if code==124 else 'fail','seconds':round(time.monotonic()-start,3)}
    if usage is not None:
        row.update(cpu_user_seconds=round(usage.ru_utime,3),cpu_system_seconds=round(usage.ru_stime,3),maxrss_kib=usage.ru_maxrss)
    return row


def extract_source(commit,work):
    work.mkdir(parents=True,exist_ok=False)
    p=subprocess.Popen(['git','-C',str(ROOT),'archive',commit],stdout=subprocess.PIPE)
    try:subprocess.run(['tar','-x','-C',str(work)],stdin=p.stdout,check=True)
    finally:p.stdout.close()
    if p.wait():raise ValueError('git archive failed')


def execution_backend():
    backend=os.environ.get('ORTHOGRAPHY_EXECUTION_BACKEND','local')
    if backend not in ('hosted','self-hosted','local','chatgpt'):raise ValueError('invalid execution backend')
    return backend


def run_shard(request,shard,steps,output,scratch,commit,run_key,resume_from=None):
    out=output/shard;out.mkdir(parents=True,exist_ok=False)
    work=scratch/shard;work.parent.mkdir(parents=True,exist_ok=True)
    manifest={'schema':2,'source_commit':commit,'request_id':request['request_id'],'request_sha256':sha(ROOT/'ci/experiment.json'),
              'stage':request.get('stage','regression-only'),'hypothesis':request.get('hypothesis'),'execution_backend':execution_backend(),
              'run_key':run_key,'shard':shard,'environment':None,'resumed_from':None,'status':'incomplete','release_qualified':False,'steps':[],'files':[]}
    can_resume=any(j['id']==shard and j.get('resume_capable') is True for j in request['experiments'])
    mirror=None
    if can_resume and os.environ.get('ORTHOGRAPHY_CHECKPOINT_MIRROR_ROOT'):
        root=Path(os.environ['ORTHOGRAPHY_CHECKPOINT_MIRROR_ROOT']).resolve()
        for directory in (output.resolve(),scratch.resolve()):
            if root==directory or root.is_relative_to(directory) or directory.is_relative_to(root):
                raise ValueError('checkpoint mirror must be disjoint from scratch and results')
        mirror=root/run_key/shard
    def save():
        atomic_json(out/'manifest.json',manifest)
        if mirror is not None:atomic_json(mirror/'manifest.json',manifest)
    save()
    result=2
    try:
        manifest['environment']=environment(request.get('runtime','locked'));save()
        extract_source(commit,work)
        original=snapshot(work)
        cp_path=work/'.ci-output'/'checkpoint.bin'
        identity={'source_commit':commit,'request_sha256':manifest['request_sha256'],'shard':shard,'task':'0'}
        if resume_from is not None and can_resume:
            from checkpoint import load
            old=resume_from/shard
            prev=json.loads((old/'manifest.json').read_text())
            if any(prev.get(k)!=manifest[k] for k in ('source_commit','request_sha256','request_id','shard')) or prev.get('run_key')==run_key or prev.get('release_qualified') is not False:raise ValueError('resume provenance mismatch')
            if prev.get('status') not in ('failed','runner-error','incomplete','checkpointed') or not prev.get('steps') or prev['steps'][0].get('status') not in ('timeout','fail','running','checkpointed'):raise ValueError('only an unfinished first experiment task can resume')
            if any(prev['steps'][0].get(k)!=steps[0][k] for k in ('script','args','evidence','timeout_seconds')):raise ValueError('resume task signature mismatch')
            if check_size(old)!=prev['files']:raise ValueError('resume inventory mismatch')
            old_cp=old/'generated'/'checkpoint.bin'
            header,_=load(old_cp,identity)
            cp_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old_cp,cp_path)
            manifest['resumed_from']={'run_key':prev['run_key'],'step':header['step'],'sha256':sha(old_cp),'same_recorded_environment':same_environment(prev.get('environment'),manifest['environment'])};save()
        for i,s in enumerate(steps):
            # Each legacy assertion is executed against a clean archive. Explicit experiment
            # steps share their workspace so later audits can consume earlier outputs.
            if i and s['evidence']!='experiment':
                shutil.rmtree(work);extract_source(commit,work)
            log=out/f'{i:02d}-{Path(s["script"]).stem}.log'
            cmd=[sys.executable,s['script'],*s['args']]
            row={'script':s['script'],'args':s['args'],'timeout_seconds':s['timeout_seconds'],'evidence':s['evidence'],'log':log.name,'status':'running'}
            manifest['steps'].append(row);save()
            allowed={'PATH','LANG','LANGUAGE','TZ','FONTCONFIG_FILE','FONTCONFIG_PATH','LD_LIBRARY_PATH','PYTHONPATH','PYTHONNOUSERSITE','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','CUDA_VISIBLE_DEVICES','TMPDIR','PYTHONUNBUFFERED'}
            env={k:v for k,v in os.environ.items() if k in allowed or k.startswith('LC_')}
            home=work.parent/('home-'+shard)
            home.mkdir(exist_ok=True)
            env.update(HOME=str(home),XDG_CACHE_HOME=str(home/'cache'))
            # Only the declared first experiment task may load/save a resumable state.
            env.pop('ORTHOGRAPHY_CHECKPOINT',None)
            env.pop('ORTHOGRAPHY_CHECKPOINT_MIRROR',None)
            if can_resume and i==0:
                env.update(ORTHOGRAPHY_CHECKPOINT=str(cp_path),ORTHOGRAPHY_SOURCE_COMMIT=commit,ORTHOGRAPHY_REQUEST_SHA256=manifest['request_sha256'],ORTHOGRAPHY_SHARD=shard,ORTHOGRAPHY_TASK=str(i))
                if mirror is not None:env['ORTHOGRAPHY_CHECKPOINT_MIRROR']=str(mirror/'checkpoint.bin')
            row.update(execute(cmd,work,log,s['timeout_seconds'],env=env))
            if row['exit_code']==75 and can_resume and i==0:
                from checkpoint import load
                header,_=load(cp_path,identity)
                row.update(status='checkpointed',checkpoint_step=header['step'])
            after=snapshot(work)
            changed={p for p in original.keys()|after.keys() if original.get(p)!=after.get(p)}
            unexpected=sorted(changed-set(s['writes']))
            row['changed_paths']=sorted(changed)
            if unexpected:
                row.update(status='unexpected-worktree-mutation',unexpected_paths=unexpected)
            for p in sorted(changed):
                if p in after:
                    target=out/'legacy-output'/f'{i:02d}'/p
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(work/p,target)
            generated=out/'generated'
            if generated.exists():shutil.rmtree(generated)
            copy_outputs(work/'.ci-output',generated)
            manifest['files']=check_size(out);save()
            print(f'{shard}/{i:02d} {row["status"]} {row["seconds"]:.2f}s',flush=True)
            if row['status']!='pass':
                manifest['status']='checkpointed' if row['status']=='checkpointed' else 'failed';result=1;break
        else:
            manifest['status']='completed-unqualified' if any(s['evidence']=='experiment' for s in steps) else 'assertions-completed'
            result=0
    except Exception as e:
        manifest['status']='runner-error';manifest['error']=f'{type(e).__name__}: {e}'
        print(manifest['error'],file=sys.stderr);result=2
    finally:
        try:manifest['files']=check_size(out)
        except Exception as e:
            manifest['status']='result-cap-or-integrity-failure';manifest['error']=str(e);manifest['files']=[];result=2
        save()
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',action='store_true');p.add_argument('--validate-only',action='store_true')
    p.add_argument('--shard');p.add_argument('--all',action='store_true');p.add_argument('--jobs',type=int,choices=(1,2),default=1);p.add_argument('--resume-from',type=Path);p.add_argument('--recover-from',type=Path);p.add_argument('--output',type=Path);p.add_argument('--scratch',type=Path);p.add_argument('--run-key')
    a=p.parse_args();request,reg,exp,plan=read_plan()
    if a.plan or a.validate_only:
        commit=check_source() if a.plan else None
        write_outputs({**plan,'request_id':request['request_id'],'source_commit':commit,'request_sha256':sha(ROOT/'ci/experiment.json')});return 0
    require_active(request)
    if bool(a.shard)==bool(a.all):raise ValueError('select --shard or --all')
    commit=check_source();run_key=a.run_key or 'local-'+uuid.uuid4().hex
    if not IDENT.fullmatch(run_key):raise ValueError('invalid run key')
    output=(a.output or ROOT/'.ci-output'/run_key).resolve();output.mkdir(parents=True,exist_ok=True)
    scratch=(a.scratch or ROOT/'.ci-work'/run_key).resolve()
    if output==scratch or output.is_relative_to(scratch) or scratch.is_relative_to(output):raise ValueError('output and scratch must be disjoint')
    jobs={**reg,**exp}
    if a.resume_from:
        a.resume_from=a.resume_from.resolve()
        if not a.resume_from.is_dir() or not any(j.get('resume_capable') for j in request['experiments']):raise ValueError('no compatible resumable experiment')
    inherited={}
    if a.recover_from:
        if a.shard:raise ValueError('recovery requires --all')
        from shards import prepare
        inherited=prepare(a.recover_from.resolve(),output,request,commit,run_key,reg,exp)
        print('Inherited completed shards:', ', '.join(sorted(inherited)) or 'none',flush=True)
    if a.shard:
        if a.shard not in jobs:raise ValueError('unknown shard')
        resume=a.resume_from if a.resume_from and (a.resume_from/a.shard/'generated'/'checkpoint.bin').is_file() else None
        return run_shard(request,a.shard,jobs[a.shard],output,scratch,commit,run_key,resume)
    def batch(entries, resume=None):
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            futures=[pool.submit(run_shard,request,name,steps,output,scratch,commit,run_key,resume if resume and (resume/name/'generated'/'checkpoint.bin').is_file() else None) for name,steps in entries.items() if name not in inherited]
            return any([bool(f.result()) for f in futures])
    failed=batch(reg)
    if not failed:failed=batch(exp,a.resume_from)
    return int(failed)


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print(f'research: {e}',file=sys.stderr);raise SystemExit(2)
