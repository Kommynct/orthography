"""Restore a private encrypted Git bundle into a new bare repository and verify every advertised ref."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import sys
from run import sha


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()


def restore_bundle(bundle,destination):
    if destination.exists():raise ValueError('destination must not exist')
    bundle=bundle.resolve();destination=destination.resolve()
    subprocess.run(['git','init','--bare','--quiet',str(destination)],check=True)
    git(destination,'bundle','verify',str(bundle))
    advertised={}
    for line in git(destination,'bundle','list-heads',str(bundle)).splitlines():
        digest,ref=line.split(' ',1)
        if ref.startswith('refs/'):advertised[ref]=digest
    if not advertised:raise ValueError('bundle contains no durable refs')
    git(destination,'fetch','--no-tags',str(bundle),'+refs/*:refs/*')
    actual=dict((ref,digest) for digest,ref in (x.split(' ',1) for x in git(destination,'for-each-ref','--format=%(objectname) %(refname)').splitlines()))
    if actual!=advertised:raise ValueError('restored refs differ from bundle')
    if 'refs/heads/main' in actual:git(destination,'symbolic-ref','HEAD','refs/heads/main')
    subprocess.run(['git','-C',str(destination),'fsck','--full','--strict'],check=True)
    return actual


def restore(encrypted,destination,identity,expected):
    if destination.exists():raise ValueError('destination must not exist')
    if expected and sha(encrypted)!=expected:raise ValueError('encrypted backup SHA256 mismatch')
    with tempfile.TemporaryDirectory(prefix='orthography-restore-') as tmp:
        bundle=Path(tmp)/'private.bundle'
        subprocess.run(['age','-d','-i',str(identity),'-o',str(bundle),str(encrypted)],check=True)
        refs=restore_bundle(bundle,destination)
    print('Restored and verified',len(refs),'refs')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('encrypted',type=Path);p.add_argument('destination',type=Path);p.add_argument('--identity',type=Path,required=True);p.add_argument('--sha256');a=p.parse_args()
    try:restore(a.encrypted,a.destination,a.identity,a.sha256)
    except (ValueError,OSError,subprocess.CalledProcessError) as e:print(f'restore: {e}',file=sys.stderr);raise SystemExit(2)
