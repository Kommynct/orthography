"""Append-only regression/fixture manifest for new phases."""
import argparse
import json
from pathlib import Path
from run import ROOT, atomic_json, safe_rel, sha

MANIFEST = ROOT/'ci/frozen.json'


def read():
    rows=json.loads(MANIFEST.read_text())
    if not isinstance(rows,dict):raise ValueError('invalid frozen manifest')
    return rows


def verify(rows=None):
    rows=read() if rows is None else rows
    for name,digest in rows.items():
        p=ROOT/safe_rel(name)
        if p.is_symlink():raise ValueError('frozen fixture symlink: '+name)
        if not p.is_file():raise ValueError('frozen fixture missing or nonregular: '+name)
        if not p.resolve().is_relative_to(ROOT):raise ValueError('frozen fixture outside root: '+name)
        actual=sha(p)
        if actual!=digest:raise ValueError(f'frozen fixture changed: {name}; expected sha256={digest}; observed sha256={actual}; bytes={p.stat().st_size}')
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('paths',nargs='*');a=p.parse_args();rows=verify()
    for name in a.paths:
        rel=safe_rel(name);path=ROOT/rel
        if path==MANIFEST or path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT):raise ValueError('freeze only explicit regular source files')
        rows[rel.as_posix()]=sha(path)
    if a.paths:atomic_json(MANIFEST,dict(sorted(rows.items())))
    print(f'{len(rows)} additional frozen entries verified')


if __name__=='__main__':main()
