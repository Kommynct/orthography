"""Resolve recorded checkout opens against the manifest checked by the job."""
from hashlib import sha1
from importlib.util import source_from_cache,cache_from_source
from pathlib import Path


def sources(paths,root=Path(__file__).resolve().parents[2]):
    pins = {}
    for row in (root/"ci/response-audit-inputs.txt").read_text().splitlines():
        digest,name = row.split("  ")
        assert name not in pins
        pins[name] = digest
    found = {}
    assert paths and paths==sorted(set(paths))
    for name in paths:
        p = Path(name)
        assert str(p)==name and not p.is_absolute() and not {"..","results"}.intersection(p.parts)
        if p.suffix==".pyc":
            name = source_from_cache(name)
            assert cache_from_source(name)==str(p)
        assert name.endswith(".py") or name=="experiments/canonical-skeleton/config.json"
        assert name in pins
        if name not in found:
            source = root/name
            assert source.resolve()==source and source.is_file()
            data = source.read_bytes()
            header = f"blob {len(data)}".encode()+b"\0"
            digest = sha1(header+data).hexdigest()
            assert digest==pins[name]
            found[name] = digest
    return found
