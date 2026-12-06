"""Fast check usable locally or on trusted pull requests; no scientific claims."""
import argparse
import json
from freeze import verify
import subprocess
from run import ROOT, REFERENCE, git, read_plan


def main():
    p=argparse.ArgumentParser();p.add_argument('--base');a=p.parse_args()
    read_plan()
    subprocess.run(['sha256sum','-c','--quiet',REFERENCE],cwd=ROOT,check=True)
    rows=verify()
    if a.base:
        previous=git('show',a.base+':'+REFERENCE)
        if previous.strip()!=(ROOT/REFERENCE).read_text().strip():raise ValueError('immutable historical manifest changed')
        for name in git('ls-tree','-r','--name-only',a.base,'ci/protocols').splitlines():
            if not (ROOT/name).is_file() or subprocess.check_output(['git','-C',str(ROOT),'show',a.base+':'+name])!=(ROOT/name).read_bytes():
                raise ValueError('historical protocol is immutable: '+name)
        from security import changed
        flagged=changed(a.base)
        if flagged:raise ValueError('possible credentials in changed files: '+', '.join(flagged))
        prior=json.loads(git('show',a.base+':ci/frozen.json'))
        if any(rows.get(k)!=v for k,v in prior.items()):raise ValueError('frozen manifest is not append-only')
    print('Archive integrity and request schema verified')


if __name__=='__main__':main()
