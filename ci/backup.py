"""Encrypted backup of all fetched private source, result and recovery refs. Explicit opt-in."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import sys
from run import ROOT, git, sha


def backup(remote,destination,recipient):
    if not recipient or destination.exists():
        raise ValueError('explicit encryption recipient and new destination required')
    destination=destination.resolve();destination.parent.mkdir(parents=True,exist_ok=True)
    git('fetch','--prune','--tags',remote,'+refs/heads/*:refs/remotes/'+remote+'/*')
    advertised=git('ls-remote','--refs',remote)
    for line in advertised.splitlines():
        commit,ref=line.split('\t')
        if ref.startswith('refs/heads/'):
            local='refs/remotes/'+remote+'/'+ref.removeprefix('refs/heads/')
        elif ref.startswith('refs/tags/'):local=ref
        else:continue
        if git('rev-parse',local)!=commit:
            raise ValueError('remote changed during backup; retry after inspection')
    with tempfile.TemporaryDirectory(prefix='orthography-backup-') as tmp:
        bundle=Path(tmp)/'private.bundle'
        git('bundle','create',str(bundle),'--all')
        subprocess.run(['git','-C',str(ROOT),'bundle','verify',str(bundle)],check=True)
        with tempfile.TemporaryDirectory(prefix='.orthography-encrypted-',dir=destination.parent) as encrypted_dir:
            encrypted=Path(encrypted_dir)/'backup.age'
            subprocess.run(['age','-r',recipient,'-o',str(encrypted),str(bundle)],check=True)
            encrypted.chmod(0o600)
            os.link(encrypted,destination)
    print('Encrypted backup SHA256:',sha(destination))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('destination',type=Path);p.add_argument('--recipient',required=True);p.add_argument('--remote',default='origin');a=p.parse_args()
    try:backup(a.remote,a.destination,a.recipient)
    except (ValueError,OSError,subprocess.CalledProcessError) as e:print(f'backup: {e}',file=sys.stderr);raise SystemExit(2)
