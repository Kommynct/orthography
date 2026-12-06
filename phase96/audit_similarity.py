"""Audit Phase 95's active observer on the rejected exported alphabet."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'phase95'), str(ROOT / 'phase92')]
import synth95c as observer
from regress import load

Q = observer.Q
source = ROOT / 'phase95/95005/alphabet94.json'
d, _, _ = Q.matrices([Q.features(a) for a in load(source)])
z = d[:12] / Q.FLOORS[:12, None, None]
margin = z.min(0)
np.fill_diagonal(margin, np.inf)
group = 'jx4567'
pairs = []
for a, b in itertools.combinations(group, 2):
    i, j = map(Q.CH.index, (a, b))
    k = int(z[:, i, j].argmin())
    pairs.append({'pair': a+b, 'ratio': float(z[k, i, j]), 'limiting_channel': Q.CHANNELS[k], 'passes': bool(z[k, i, j] >= 1)})
nearest = {c: [{'rival': Q.CH[j], 'ratio': float(margin[i, j])} for j in np.argsort(margin[i])[:5]] for i, c in enumerate(Q.CH)}
report = {'source': str(source.relative_to(ROOT)), 'group': group, 'pair_count': len(pairs), 'pairs_passing': sum(p['passes'] for p in pairs), 'pairs': pairs, 'nearest': nearest, 'all_pairs_below_1_25x_floor': int((margin[Q.I, Q.J] < 1.25).sum()), 'all_pairs_below_1_5x_floor': int((margin[Q.I, Q.J] < 1.5).sum())}
print(json.dumps(report, indent=2))
