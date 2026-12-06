"""Cheap local high-confidence secret checks on changed text; never print matched values."""
import re
import subprocess
from run import ROOT

PATTERNS=(
    re.compile(rb'-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----'),
    re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{30,255}\b'),
    re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{40,255}\b'),
    re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
)


def changed(base,head='HEAD'):
    def git(*args):
        return subprocess.check_output(['git','-C',str(ROOT),*args])
    paths=git('diff','--name-only','--diff-filter=ACMR','-z',base,head).split(b'\0')
    flagged=[]
    for path in paths:
        if not path:continue
        name=path.decode('utf-8')
        obj=head+':'+name
        if int(git('cat-file','-s',obj))>4*1024**2:continue
        data=git('show',obj)
        if b'\0' not in data and any(p.search(data) for p in PATTERNS):
            flagged.append(name)
    return flagged
