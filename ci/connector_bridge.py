"""Portable Git delta and verified publication packet; no network credentials or Actions."""
import argparse
import base64
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from run import ROOT, IDENT, atomic_json, git, safe_rel, sha

SHA=re.compile(r'[0-9a-f]{40}\Z')


def object_sha(kind,payload):
    return hashlib.sha1(f'{kind} {len(payload)}\0'.encode()+payload).hexdigest()


def git_bytes(root,*args,data=None,env=None):
    return subprocess.check_output(['git','-C',str(root),*args],input=data,env=env)


def raw_commit(meta,expected):
    if meta.get('sha')!=expected or not SHA.fullmatch(expected):raise ValueError('commit identity mismatch')
    verification=meta.get('verification',{})
    if verification.get('reason')!='unsigned' or verification.get('signature') or verification.get('payload'):
        raise ValueError('signed or unsupported commit; obtain exact Git bundle')
    tree=meta['tree']['sha'];parents=[x['sha'] for x in meta['parents']]
    if not SHA.fullmatch(tree) or len(parents)!=1 or not SHA.fullmatch(parents[0]):raise ValueError('only linear unsigned connector commits supported')
    def person(key):
        row=meta[key];name,email=row['name'],row['email']
        if not isinstance(name,str) or not isinstance(email,str) or any(c in name+email for c in '\r\n\0<>'):
            raise ValueError('invalid commit identity')
        stamp=int(datetime.fromisoformat(row['date'].replace('Z','+00:00')).timestamp())
        offset=meta.get(key+'_offset','+0000')
        if not re.fullmatch(r'[+-][0-9]{4}',offset):raise ValueError('invalid commit timezone')
        return f'{key} {name} <{email}> {stamp} {offset}'
    prefix=('tree '+tree+'\nparent '+parents[0]+'\n'+person('author')+'\n'+person('committer')+'\n\n').encode()
    message=meta['message'].encode()
    for suffix in (b'',b'\n'):
        payload=prefix+message+suffix
        if object_sha('commit',payload)==expected:return payload
    raise ValueError('cannot reproduce exact commit object; retain previous source or export fresh bundle')


def temporary_index(root):
    fd,index=tempfile.mkstemp(prefix='orthography-index-');os.close(fd);os.unlink(index)
    return Path(index),dict(os.environ,GIT_INDEX_FILE=index)


def apply_delta(packet,expected_commit,expected_tree,root=ROOT):
    if git('status','--porcelain','--untracked-files=all',root=root):raise ValueError('clean checkout required')
    if packet.get('schema')!=1 or not SHA.fullmatch(expected_commit) or not SHA.fullmatch(expected_tree):raise ValueError('invalid delta identity')
    meta=packet['commit'];raw=raw_commit(meta,expected_commit)
    if meta['tree']['sha']!=expected_tree or meta['parents'][0]['sha']!=git('rev-parse','HEAD',root=root):raise ValueError('delta base or tree mismatch')
    index,env=temporary_index(root)
    try:
        git_bytes(root,'read-tree','HEAD',env=env)
        seen=set()
        for row in packet['changes']:
            path=row['path'];safe_rel(path)
            if path in seen or any(x.casefold()=='.git' for x in Path(path).parts):raise ValueError('duplicate or unsafe delta path')
            seen.add(path)
            if row.get('delete') is True:
                git_bytes(root,'update-index','--force-remove','--',path,env=env)
                continue
            mode=row['mode'];blob=row['sha']
            if mode not in ('100644','100755') or not SHA.fullmatch(blob):raise ValueError('nonregular or invalid delta entry')
            data=base64.b64decode(row['base64'],validate=True)
            if object_sha('blob',data)!=blob:raise ValueError('delta blob digest mismatch')
            actual=git_bytes(root,'hash-object','-w','--stdin',data=data).decode().strip()
            if actual!=blob:raise ValueError('delta Git blob mismatch')
            git_bytes(root,'update-index','--add','--cacheinfo',mode,blob,path,env=env)
        tree=git_bytes(root,'write-tree',env=env).decode().strip()
        if tree!=expected_tree:raise ValueError('incomplete or different source tree')
        actual=git_bytes(root,'hash-object','-t','commit','-w','--stdin',data=raw).decode().strip()
        if actual!=expected_commit:raise ValueError('remote commit digest mismatch')
    finally:index.unlink(missing_ok=True)
    git_bytes(root,'checkout','--detach',expected_commit)
    return {'source_commit':expected_commit,'source_tree':expected_tree,'changed_entries':len(seen)}


def publication_packet(stage,source,run_key,root=ROOT):
    if not SHA.fullmatch(source) or not IDENT.fullmatch(run_key) or git('rev-parse','HEAD',root=root)!=source:raise ValueError('publication must use exact source')
    results=stage/'results';index_data=json.loads((results/'index.json').read_text())
    if (index_data.get('source_commit'),index_data.get('run_key'),index_data.get('release_qualified'))!=(source,run_key,False):raise ValueError('publication index mismatch')
    rows=[]
    for path in sorted(results.rglob('*')):
        if path.is_symlink() or not(path.is_dir() or path.is_file()):raise ValueError('invalid publication entry')
        if path.is_file():
            rel=path.relative_to(stage).as_posix()
            mode='100755' if path.stat().st_mode&0o111 else '100644'
            rows.append({'path':rel,'bytes':path.stat().st_size,'mode':mode,'sha256':sha(path),'git_blob_sha':git_bytes(root,'hash-object',str(path.resolve())).decode().strip()})
    index,env=temporary_index(root)
    try:
        gitdir=git('rev-parse','--absolute-git-dir',root=root)
        def command(*args):return subprocess.check_output(['git','--git-dir='+gitdir,'--work-tree='+str(stage.resolve()),*args],env=env,cwd=stage)
        command('add','-f','--','results')
        tree=command('write-tree').decode().strip()
    finally:index.unlink(missing_ok=True)
    data={'schema':1,'source_commit':source,'run_key':run_key,'request_sha256':index_data['request_sha256'],'result_tree':tree,'branch':'evidence/'+source+'/'+run_key,'status':index_data['status'],'files':rows}
    atomic_json(stage/'connector-packet.json',data)
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('packet',type=Path);p.add_argument('--commit',required=True);p.add_argument('--tree',required=True);a=p.parse_args()
    try:print(json.dumps(apply_delta(json.loads(a.packet.read_text()),a.commit,a.tree),indent=2))
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:print(f'connector bridge: {e}',file=sys.stderr);raise SystemExit(2)
