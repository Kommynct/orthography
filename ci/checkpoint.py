"""Atomic, content-verified checkpoint transport. Solver owns serialization and RNG state."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

KEYS = ('source_commit', 'request_sha256', 'shard', 'task')
ENV = ('ORTHOGRAPHY_SOURCE_COMMIT', 'ORTHOGRAPHY_REQUEST_SHA256', 'ORTHOGRAPHY_SHARD', 'ORTHOGRAPHY_TASK')


def context():
    return dict(zip(KEYS, (os.environ[k] for k in ENV)))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path, identity, format_id=None):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>24*1024**2:raise ValueError('invalid checkpoint file or size')
    with path.open('rb') as f:
        header = json.loads(f.readline(16384))
        data = f.read()
    if header.get('schema') != 1 or any(header.get(k) != identity[k] for k in KEYS):
        raise ValueError('checkpoint identity mismatch')
    if (format_id is not None and header.get('format') != format_id) or not isinstance(header.get('format'), str):
        raise ValueError('checkpoint format mismatch')
    if type(header.get('step')) is not int or header['step'] < 0 or header.get('sha256') != digest(data) or header.get('bytes') != len(data):
        raise ValueError('checkpoint integrity mismatch')
    return header, data


def save(data, step, format_id, path=None, identity=None):
    identity = context() if identity is None else identity
    primary = path is None
    path = Path(path or os.environ['ORTHOGRAPHY_CHECKPOINT'])
    if not isinstance(data, bytes) or len(data)>23*1024**2 or type(step) is not int or step < 0 or not isinstance(format_id, str) or not format_id:
        raise ValueError('invalid checkpoint')
    if path.exists():
        previous, _ = load(path, identity, format_id)
        if step <= previous['step']:
            raise ValueError('checkpoint step must advance')
    header = dict(identity, schema=1, format=format_id, step=step, sha256=digest(data), bytes=len(data))
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(json.dumps(header, sort_keys=True, allow_nan=False).encode() + b'\n' + data)
            f.flush(); os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True); raise
    try:
        os.replace(tmp, path)
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally: tmp.unlink(missing_ok=True)
    if primary and os.environ.get('ORTHOGRAPHY_CHECKPOINT_MIRROR'):
        mirror=Path(os.environ['ORTHOGRAPHY_CHECKPOINT_MIRROR'])
        if mirror.resolve()!=path.resolve():
            save(data,step,format_id,mirror,identity)
    return header


def resume(format_id):
    """Return verified (header, bytes), or None on a fresh run. Never unpickle remote input."""
    path = Path(os.environ['ORTHOGRAPHY_CHECKPOINT'])
    return load(path, context(), format_id) if path.exists() else None


def yield_run(data, step, format_id):
    """Save a complete restart state and intentionally end the current bounded chunk."""
    save(data,step,format_id)
    raise SystemExit(75)
