"""Export exact private source history for temporary offline ChatGPT execution.

No secrets or result branches, no external services. Only a deliberate
source-export request should invoke this; ordinary code edits never do.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from run import ROOT, atomic_json, check_source, git, sha

SOURCE_BUNDLE_LIMIT=100*1024**2
REF='refs/heads/orthography-source'
SHA=re.compile('[0-9a-f]{40}\\Z')


def export(destination, root=ROOT, source=None):
    if source is None:source=check_source()
    if source!=git('rev-parse','HEAD',root=root) or not SHA.fullmatch(source):
        raise ValueError('source must be exact current commit')
    if git('rev-parse','--is-shallow-repository',root=root)!='false':
        raise ValueError('full source ancestry required for portable Git bundle')
    destination=destination.resolve()
    destination.mkdir(parents=True,exist_ok=False)
    bundle=destination/'orthography-source.bundle'
    git('update-ref',REF,source,'0'*40,root=root)
    try:
        git('bundle','create',str(bundle),REF,root=root)
    finally:
        git('update-ref','-d',REF,source,root=root)
    subprocess.run(['git','-C',str(root),'bundle','verify',str(bundle)],check=True)
    size=bundle.stat().st_size
    if size>SOURCE_BUNDLE_LIMIT:raise ValueError('portable source exceeds reviewed artifact limit')
    tree=git('rev-parse','HEAD^{tree}',root=root)
    info={'schema':1,'source_commit':source,'source_tree':tree,'bundle_sha256':sha(bundle),'bundle_bytes':size,'bundle_ref':REF,
          'request_sha256':sha(root/'ci/experiment.json'),'scope':'source ancestry only; not result refs, not scientific execution'}
    atomic_json(destination/'source.json',info)
    return info


def restore(directory,destination,expected_commit,expected_tree):
    if not SHA.fullmatch(expected_commit) or not SHA.fullmatch(expected_tree):raise ValueError('trusted connector commit and tree SHA required')
    info=json.loads((directory/'source.json').read_text())
    bundle=directory/'orthography-source.bundle'
    if bundle.is_symlink() or not bundle.is_file() or info['schema']!=1 or info['bundle_ref']!=REF or (info['source_commit'],info['source_tree'])!=(expected_commit,expected_tree) or bundle.stat().st_size!=info['bundle_bytes'] or bundle.stat().st_size>SOURCE_BUNDLE_LIMIT or sha(bundle)!=info['bundle_sha256']:
        raise ValueError('source bundle identity/integrity mismatch')
    if destination.exists():raise ValueError('new checkout required')
    subprocess.run(['git','clone','--quiet','--no-tags','--branch','orthography-source',str(bundle.resolve()),str(destination)],check=True)
    if (git('rev-parse','HEAD',root=destination),git('rev-parse','HEAD^{tree}',root=destination))!=(expected_commit,expected_tree) or sha(destination/'ci/experiment.json')!=info['request_sha256']:
        raise ValueError('restored commit/tree/request mismatch')
    subprocess.run(['git','-C',str(destination),'fsck','--full','--strict'],check=True)
    git('checkout','--detach',expected_commit,root=destination)
    git('update-ref','-d',REF,expected_commit,root=destination)
    git('remote','remove','origin',root=destination)
    return info


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('export');q.add_argument('destination',type=Path)
    q=sub.add_parser('restore');q.add_argument('directory',type=Path);q.add_argument('destination',type=Path);q.add_argument('--commit',required=True);q.add_argument('--tree',required=True)
    a=p.parse_args()
    try:
        info=export(a.destination) if a.command=='export' else restore(a.directory,a.destination,a.commit,a.tree)
        print(json.dumps(info,indent=2))
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print(f'source bundle: {e}',file=sys.stderr);raise SystemExit(2)
