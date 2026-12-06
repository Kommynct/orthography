"""Normalize single-artifact and multi-artifact download layouts before publication."""
import argparse
import json
from pathlib import Path
import sys
from run import IDENT, check_size, read_plan


def normalize(root, key, expected):
    if not IDENT.fullmatch(key):
        raise ValueError('invalid run key')
    if not root.is_dir() or root.is_symlink():
        raise ValueError('invalid artifact directory')
    entries = list(root.iterdir())
    prefix = 'research-' + key + '-'
    batch=root/(prefix+'__batch')
    if batch.exists():
        if batch.is_symlink() or not batch.is_dir() or entries!=[batch]:
            raise ValueError('ambiguous batch artifact layout')
        children=list(batch.iterdir())
        if any(p.is_symlink() or (not p.is_file() if p.name=='inheritance.json' else p.name not in expected or not p.is_dir()) for p in children):
            raise ValueError('unexpected batch shard')
        for entry in children:entry.rename(root/entry.name)
        batch.rmdir()
        return
    flat = root / 'manifest.json'
    if flat.exists():
        if flat.is_symlink() or not flat.is_file():
            raise ValueError('invalid flat artifact manifest')
        manifest = json.loads(flat.read_text())
        shard = manifest.get('shard')
        if shard not in expected or manifest.get('run_key') != key:
            raise ValueError('flat artifact identity mismatch')
        if check_size(root) != manifest.get('files'):
            raise ValueError('flat artifact inventory mismatch')
        target = root / shard
        target.mkdir(exist_ok=False)
        for entry in entries:
            entry.rename(target / entry.name)
        return
    for entry in entries:
        if entry.name.startswith(prefix):
            shard = entry.name.removeprefix(prefix)
            if shard not in expected or entry.is_symlink() or not entry.is_dir():
                raise ValueError('invalid named artifact')
            target = root / shard
            if target.exists():
                raise ValueError('duplicate artifact shard')
            entry.rename(target)
    # Unknown entries remain visible to the publisher, never silently dropped.


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('run_key')
    args = parser.parse_args()
    _, reg, exp, _ = read_plan()
    normalize(args.directory, args.run_key, set(reg) | set(exp))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(f'transport: {e}', file=sys.stderr)
        raise SystemExit(2)
