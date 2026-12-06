"""Discover and restore durable experiment evidence using ordinary Git, without Actions."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from run import ROOT, IDENT, git, sha, read_plan, check_size
from publish import collect

SHA = re.compile(r'[0-9a-f]{40}\Z')


def refs(remote, source=None):
    if source is not None and not SHA.fullmatch(source): raise ValueError('invalid source commit')
    prefixes=('refs/tags/research/','refs/heads/evidence/')
    raw=git('ls-remote','--refs',remote,*(p+(source or '*')+'/*' for p in prefixes))
    rows={}
    for line in raw.splitlines():
        commit,ref=line.split('\t')
        prefix=next((p for p in prefixes if ref.startswith(p)),None)
        if prefix is None:raise ValueError('unexpected evidence ref')
        src,key=ref.removeprefix(prefix).split('/')
        if not SHA.fullmatch(commit) or not SHA.fullmatch(src) or not IDENT.fullmatch(key):raise ValueError('invalid evidence ref')
        row={'result_commit':commit,'source_commit':src,'run_key':key,'ref':ref}
        identity=(src,key)
        if identity in rows and rows[identity]['result_commit']!=commit:raise ValueError('conflicting evidence refs for '+src+'/'+key)
        if identity not in rows or prefix==prefixes[0]:rows[identity]=row
    return [rows[k] for k in sorted(rows)]


def fetch(row, remote):
    # Fetch the immutable advertised object, not an unverified moving branch tip.
    git('fetch', '--no-tags', remote, row['ref'])
    if git('rev-parse', 'FETCH_HEAD') != row['result_commit']: raise ValueError('research ref changed during fetch')
    return row['result_commit']


def index(row, remote):
    obj = fetch(row, remote)
    data = json.loads(git('show', obj+':results/index.json'))
    if (data.get('source_commit'), data.get('run_key'), data.get('release_qualified')) != (row['source_commit'], row['run_key'], False):
        raise ValueError('result index provenance mismatch')
    return data


def export(row, remote, destination):
    obj = fetch(row, remote)
    destination.mkdir(parents=True, exist_ok=False)
    # All paths are Git-authenticated, but still refuse symlinks and nonregular files.
    paths = subprocess.check_output(['git','-C',str(ROOT),'ls-tree','-r','-z',obj,'results/'])
    for entry in paths.split(b'\0'):
        if entry and entry.split(b' ',1)[0] not in (b'100644',b'100755'): raise ValueError('nonregular result tree entry')
    p = subprocess.Popen(['git','-C',str(ROOT),'archive',obj,'results'],stdout=subprocess.PIPE)
    try: subprocess.run(['tar','-x','-C',str(destination)],stdin=p.stdout,check=True)
    finally: p.stdout.close()
    if p.wait(): raise ValueError('result archive failed')
    return destination/'results'


def find_complete(remote, source):
    # Deduplication means finding existing evidence, not claiming an independent replay.
    request,reg,exp,_ = read_plan()
    for row in reversed(refs(remote, source)):
        m = index(row, remote)
        if m.get('status') != 'completed-unqualified' or m.get('request_sha256') != sha(ROOT/'ci/experiment.json'): continue
        with tempfile.TemporaryDirectory() as d:
            incoming = export(row, remote, Path(d)/'download')
            # Ignore generated aggregate index and README; revalidate every shard.
            for name in ('index.json','README.md','metrics.json','counterexamples.json'):
                (incoming/name).unlink(missing_ok=True)
            if (incoming/'reports').exists():
                import shutil
                shutil.rmtree(incoming/'reports')
            verified = collect(incoming,row['run_key'],source,Path(d)/'checked')
            if verified['status']=='completed-unqualified': return row
    return None


def main():
    p=argparse.ArgumentParser();p.add_argument('--remote',default='origin');sub=p.add_subparsers(dest='mode',required=True)
    q=sub.add_parser('list');q.add_argument('--source')
    q=sub.add_parser('find');q.add_argument('--source',default=None)
    q=sub.add_parser('compare');q.add_argument('runs',nargs='+',help='source SHA/run key')
    for mode in ('show','export','resolve'):
        q=sub.add_parser(mode);q.add_argument('run_key');q.add_argument('--source',required=True)
        if mode=='export':q.add_argument('destination',type=Path)
    a=p.parse_args()
    if a.mode=='list':result=refs(a.remote,a.source)
    elif a.mode=='find':result=find_complete(a.remote,a.source or git('rev-parse','HEAD'))
    elif a.mode=='compare':
        from metrics import comparable, markdown
        rows=[]
        for key in a.runs:
            source,run_key=key.split('/',1)
            match=[r for r in refs(a.remote,source) if r['run_key']==run_key]
            if len(match)!=1:raise ValueError('unknown result '+key)
            obj=fetch(match[0],a.remote)
            m=json.loads(git('show',obj+':results/index.json'))
            if m.get('status')!='completed-unqualified':raise ValueError('incomplete run cannot be used as a comparable result')
            for metric in json.loads(git('show',obj+':results/metrics.json')):
                rows.append(dict(metric,candidate=run_key+'/'+metric['candidate']))
        print('\n'.join(markdown(rows)));return
    else:
        matches=[r for r in refs(a.remote,a.source) if r['run_key']==a.run_key]
        if len(matches)!=1:raise ValueError('research result not found or ambiguous')
        row=matches[0]
        if a.mode=='resolve':
            index(row,a.remote);result=row
        else:result=index(row,a.remote) if a.mode=='show' else {'directory':str(export(row,a.remote,a.destination))}
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:print(f'registry: {e}',file=sys.stderr);raise SystemExit(2)
