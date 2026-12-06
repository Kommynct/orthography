"""Read-only check of the retained active pipeline, not a fresh optimization."""
import hashlib
import importlib.metadata as md
import json
import platform
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'phase91'))
import audit
import refine
import synth as s
import numpy as np


def main():
    results = {}
    results['corpus'] = {k: {'types': len(v), 'tokens': sum(v.values())}
                         for k in ('word', 'number_strict', 'mixed') if (v := s.L.read(k))}
    assert len(results['corpus']) == 3
    for name in ('91005', '91006'):
        j = json.loads((root / 'phase91' / name / 'programs.json').read_text())
        assert list(j['mapping']) == list(s.CH)
        invalid = [c for c, g in j['mapping'].items() if not s.valid(g, j['layout'][0])]
        assert not invalid, (name, invalid)
        results[name] = {'valid_programs': 36}
    d = root / 'phase91' / '91006'
    j = json.loads((d / 'programs.json').read_text())
    k = json.loads((d / 'alphabet91.json').read_text())
    assert j['layout'] == k['layout'] and list(k['mapping']) == list(s.CH)
    A, P = j['layout']
    shapes = [[np.array(q) for q in k['mapping'][c]] for c in s.CH]
    raw = np.stack([s.O.raster(q, round(A), round(P), ss=8) for q in shapes])
    audit.C.exact_gate(raw)
    results['collision'] = audit.gate(raw)
    assert results['collision'] == {'copy_rejected': 630, 'blank_rejected': 36}
    parity = []
    for c, q in zip(s.CH, shapes):
        x = s.raster(j['mapping'][c], A, 16)
        y = s.O.raster(q, x.shape[1], x.shape[0], ss=2)
        parity.append(float(abs(x-y).mean()))
        assert s.fit.topology(x) == s.fit.topology(y)
    recorded = json.loads((d / 'export.json').read_text())
    assert max(parity) <= max(r['mae'] for r in recorded) + 1e-5
    results['export'] = {'max_mae': max(parity), 'topology_mismatches': 0}
    results['environment'] = {'python': platform.python_version(), 'packages': {p: md.version(p) for p in ('numpy','scipy','torch','scikit-image','shapely','pillow','cairosvg','cairocffi','fonttools')}, 'fonts': {}}
    for name in audit.P85.NAMES:
        family, path = subprocess.check_output(['fc-match','-f','%{family}\n%{file}',name],text=True).splitlines()
        assert name in family, (name, family)
        results['environment']['fonts'][name] = {'family':family,'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()}
    print(json.dumps(results, indent=2))

if __name__ == '__main__':
    main()
