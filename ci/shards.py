"""Verify individual shard evidence and explicitly inherit completed shards, never rewrite it."""
import json
import shutil
from run import ROOT, IDENT, POLICY, atomic_json, check_size, sha

SUCCESS = ('assertions-completed', 'completed-unqualified')
STATUSES = (*SUCCESS, 'incomplete', 'failed', 'runner-error', 'checkpointed', 'result-cap-or-integrity-failure')


def verify(folder, request, commit, name, steps, regression, run_key):
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError('invalid shard directory')
    path=folder/'manifest.json'
    if path.is_symlink() or not path.is_file() or path.stat().st_size>POLICY['max_result_bytes']:
        raise ValueError('invalid manifest file')
    m=json.loads(path.read_text())
    if (m['schema'],m['source_commit'],m['request_id'],m['request_sha256'],m['run_key'],m['shard'],m['release_qualified'])!=(2,commit,request['request_id'],sha(ROOT/'ci/experiment.json'),run_key,name,False):
        raise ValueError('mismatched provenance')
    files=check_size(folder)
    if files!=m['files']:
        raise ValueError('result inventory mismatch')
    if m['status'] not in STATUSES:
        raise ValueError('unknown shard status')
    if m['status'] in SUCCESS:
        if not isinstance(m.get('environment'),dict) or m['status']!=('assertions-completed' if regression else 'completed-unqualified') or len(m['steps'])!=len(steps):
            raise ValueError('incomplete successful shard')
        from pathlib import Path
        paths={x['path'] for x in files}
        for i,(step,ref) in enumerate(zip(m['steps'],steps)):
            log=f'{i:02d}-{Path(ref["script"]).stem}.log'
            if step.get('log')!=log or log not in paths or step.get('status')!='pass' or step.get('exit_code')!=0 or any(step.get(k)!=ref[k] for k in ('script','args','evidence','timeout_seconds')):
                raise ValueError('wrong or incomplete task')
    return m


def inheritance(root, expected, run_key):
    path=root/'inheritance.json'
    if not path.exists():
        return {}
    if path.is_symlink() or not path.is_file() or path.stat().st_size>65536:
        raise ValueError('invalid inheritance manifest')
    data=json.loads(path.read_text())
    if not isinstance(data,dict) or set(data)!={'schema','shards'} or data['schema']!=1 or not isinstance(data['shards'],dict):
        raise ValueError('invalid inheritance schema')
    rows=data['shards']
    for name,row in rows.items():
        if name not in expected or not isinstance(row,dict) or set(row)!={'origin_run_key','manifest_sha256'}:
            raise ValueError('unexpected inherited shard')
        key=row['origin_run_key'];digest=row['manifest_sha256']
        if not isinstance(key,str) or not IDENT.fullmatch(key) or key==run_key or not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('invalid inherited identity')
    return rows


def prepare(prior, output, request, commit, run_key, reg, exp):
    """Copy only independently verified, completed shards. Prior manifests remain byte-identical."""
    if not prior.is_dir() or prior.is_symlink() or prior==output or prior.is_relative_to(output) or output.is_relative_to(prior):
        raise ValueError('separate prior result directory required')
    if any(output.iterdir()):
        raise ValueError('recovery output must be empty')
    expected={**reg,**exp};rows={};index=None
    if (prior/'index.json').is_file():
        index=json.loads((prior/'index.json').read_text())
        if index.get('source_commit')!=commit or index.get('request_sha256')!=sha(ROOT/'ci/experiment.json') or index.get('request_id')!=request['request_id'] or index.get('release_qualified') is not False:
            raise ValueError('prior index provenance mismatch')
    for name,steps in expected.items():
        folder=prior/name
        if not folder.exists():
            continue
        path=folder/'manifest.json'
        if folder.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError('invalid prior shard')
        m=json.loads(path.read_text())
        if m.get('source_commit')!=commit or m.get('request_sha256')!=sha(ROOT/'ci/experiment.json') or m.get('request_id')!=request['request_id'] or m.get('shard')!=name or m.get('release_qualified') is not False:
            raise ValueError('prior shard provenance mismatch')
        if m.get('status') not in SUCCESS:
            continue
        key=m.get('run_key')
        if not isinstance(key,str) or not IDENT.fullmatch(key) or key==run_key:
            raise ValueError('invalid prior run key')
        verify(folder,request,commit,name,steps,name in reg,key)
        digest=sha(path)
        if index is not None and (index.get('shards',{}).get(name,{}).get('manifest_sha256')!=digest or index['shards'][name].get('status')!=m['status']):
            raise ValueError('prior index does not attest shard')
        rows[name]={'origin_run_key':key,'manifest_sha256':digest}
    for name in rows:
        shutil.copytree(prior/name,output/name)
    if rows:
        atomic_json(output/'inheritance.json',{'schema':1,'shards':rows})
    return rows
