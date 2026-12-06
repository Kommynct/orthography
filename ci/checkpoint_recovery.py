"""Turn a locally mirrored checkpoint and original interrupted manifest into resumable input."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from checkpoint import load
from run import ROOT, IDENT, atomic_json, check_size, check_source, read_plan, sha


def recover(manifest_path, checkpoint_path, destination):
    m=json.loads(manifest_path.read_text())
    request,_,_,_=read_plan()
    name=m.get('shard')
    if not isinstance(name,str) or not IDENT.fullmatch(name) or not any(x['id']==name and x.get('resume_capable') for x in request['experiments']):
        raise ValueError('not a resumable declared shard')
    if (m.get('source_commit'),m.get('request_id'),m.get('request_sha256'),m.get('release_qualified'))!=(check_source(),request['request_id'],sha(ROOT/'ci/experiment.json'),False):
        raise ValueError('original manifest provenance mismatch')
    if m.get('status') not in ('incomplete','failed','runner-error','checkpointed') or not m.get('steps') or m['steps'][0].get('status') not in ('running','timeout','fail','checkpointed'):
        raise ValueError('not an interrupted first task')
    identity=dict(source_commit=m['source_commit'],request_sha256=m['request_sha256'],shard=name,task='0')
    header,_=load(checkpoint_path,identity)
    target=destination/name
    (target/'generated').mkdir(parents=True,exist_ok=False)
    shutil.copyfile(checkpoint_path,target/'generated'/'checkpoint.bin')
    load(target/'generated'/'checkpoint.bin',identity)
    m.update(status='incomplete',files=check_size(target),recovered_checkpoint={'step':header['step'],'original_manifest_sha256':sha(manifest_path),'checkpoint_sha256':sha(checkpoint_path)})
    atomic_json(target/'manifest.json',m)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
    try:recover(a.manifest,a.checkpoint,a.destination)
    except (ValueError,OSError,KeyError,TypeError) as e:print(f'checkpoint recovery: {e}',file=sys.stderr);raise SystemExit(2)
