"""Opt-in content-addressed cache for intermediates, never experimental acceptance evidence."""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def key(source, protocol, runtime, inputs):
    if not isinstance(source,str) or len(source)!=40 or not isinstance(protocol,str) or not protocol:
        raise ValueError('invalid cache provenance')
    if not isinstance(runtime,dict) or not runtime or not isinstance(inputs,dict) or not inputs:
        raise ValueError('runtime and input fingerprints required')
    if any(not isinstance(v,str) or len(v)!=64 or any(c not in '0123456789abcdef' for c in v) for v in inputs.values()):
        raise ValueError('inputs must be SHA256 digests')
    return digest(json.dumps({'schema':1,'source':source,'protocol':protocol,'runtime':runtime,'inputs':inputs},sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def location(root, fingerprint):
    if not isinstance(fingerprint,str) or len(fingerprint)!=64 or any(c not in '0123456789abcdef' for c in fingerprint):
        raise ValueError('invalid cache key')
    return Path(root)/fingerprint[:2]/(fingerprint+'.bin')


def get(root, fingerprint):
    path=location(root,fingerprint)
    if not path.exists():return None
    if path.is_symlink() or not path.is_file():raise ValueError('nonregular cache entry')
    with path.open('rb') as f:
        header=json.loads(f.readline(1024));data=f.read()
    if header!={'schema':1,'key':fingerprint,'sha256':digest(data),'bytes':len(data)}:raise ValueError('cache corruption')
    return data


def put(root, fingerprint, data):
    if not isinstance(data,bytes):raise TypeError('cache payload must be bytes')
    path=location(root,fingerprint);path.parent.mkdir(parents=True,exist_ok=True)
    header={'schema':1,'key':fingerprint,'sha256':digest(data),'bytes':len(data)}
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(json.dumps(header,sort_keys=True).encode()+b'\n'+data)
            f.flush();os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True);raise
    try:
        try:os.link(tmp,path)
        except FileExistsError:
            if get(root,fingerprint)!=data:raise ValueError('cache key collision or nondeterministic payload')
    finally:tmp.unlink(missing_ok=True)
    return path
