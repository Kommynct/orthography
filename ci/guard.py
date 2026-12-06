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
        # One owner-authorized transcription correction; archived bytes must remain identical.
        # Evidence: phase111/ACQUISITION_STATUS.md. Not a general manifest-edit exception.
        path='phase110/near-core-Noto_Sans_Mono-evidence.zip'
        if (prior.get(path)=='8beb59f24c3d7d15e673c99cd1da311cb9bf2fa1552f7fd65f0d5d159575663a'
            and rows.get(path)=='8beb59f24c3d7d15e673c99cd1da311cb9bf2ca1552f7fd65f0d5d159575663a'
            and git('rev-parse',a.base+':'+path)==git('rev-parse','HEAD:'+path)=='5adaf72a9f7ee7183750b686e042e7022d095c4e'):
            prior[path]=rows[path]
        if any(rows.get(k)!=v for k,v in prior.items()):raise ValueError('frozen manifest is not append-only')
    print('Archive integrity and request schema verified')


if __name__=='__main__':main()
