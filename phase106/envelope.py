"""Joint native restoration under the full finite sampling envelope."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase105'))
from raster_stability import FastNative, T, coverage
from sampling_guard import CONDITIONS, constraint_keys
from restore_joint import live_blocks, fingerprint, atomic_npz
from polygon_coverage import area_coverage
PROTOCOL = tuple(('sample', s, tuple(p)) for s, p in CONDITIONS) + tuple(
    ('polygon_area', None, tuple(p)) for p in dict.fromkeys(p for _, p in CONDITIONS))
TOL = 1e-8

def measure(matrix):
    p = np.maximum(matrix.max(axis=0), 0.)
    return float(p.max()), float(p @ p)

def allowed(before, after):
    if before.shape != after.shape or before.ndim != 2 or before.shape[0] != len(PROTOCOL) or not np.isfinite(before).all() or not np.isfinite(after).all():
        raise ValueError('incomplete or invalid condition matrix')
    a, b = np.maximum(before.max(0), 0), np.maximum(after.max(0), 0)
    return bool(not np.any(b > a + TOL) and (b < a - TOL).any())

class Evaluator:
    def __init__(self):
        self.native = FastNative(102)
        self.keys = None
        self.count = 0
        self.conditions_evaluated = 0

    def evaluate(self, x, ceiling=None, order=None):
        self.count += 1
        self.native.assign(x)
        try:
            shapes, programs = self.native.m.native()
        except ValueError as error:
            return None, {'reason': 'invalid native geometry', 'detail': str(error)}
        if any(s.is_empty or not s.is_valid or min(s.bounds[:2]) < 0 or s.bounds[2] > self.native.m.cell[0]
               or s.bounds[3] > self.native.m.cell[1] for s in shapes):
            return None, {'reason': 'invalid native cell geometry'}
        order = list(range(len(PROTOCOL))) if order is None else list(order)
        if sorted(order) != list(range(len(PROTOCOL))):
            raise ValueError('incomplete condition order')
        rows, witnesses = {}, {}
        for index in order:
            kind, samples, offset = PROTOCOL[index]
            try:
                raster = (area_coverage(shapes, self.native.m.cell, offset) if kind == 'polygon_area'
                          else coverage(shapes, self.native.m.cell, samples, offset))
                residual = self.native.assess_raster(raster)[0]
            except ValueError as error:
                return None, {'reason': 'invalid condition', 'case': int(index), 'detail': str(error)}
            self.conditions_evaluated += 1
            if self.keys is None:
                self.keys = tuple(residual)
                if set(self.keys) != constraint_keys(self.native.p):
                    raise ValueError('incomplete fixture constraint set')
            if tuple(residual) != self.keys:
                raise ValueError('condition constraint set changed')
            values = np.array([residual[k] for k in self.keys])
            if not np.isfinite(values).all():
                raise ValueError('nonfinite condition residual')
            if ceiling is not None:
                bad = np.maximum(values, 0.) > ceiling + TOL
                if bad.any():
                    k = int(np.argmax(np.where(bad, values - ceiling, -np.inf)))
                    return None, {'reason': 'envelope regression', 'case': int(index),
                                  'constraint': self.keys[k], 'value': float(values[k]),
                                  'ceiling': float(ceiling[k]), 'checked_conditions': len(rows)+1,
                                  'witness': self.native.last_witnesses.get(self.keys[k])}
            rows[index] = values
            witnesses[index] = self.native.last_witnesses.copy()
        matrix = np.stack([rows[i] for i in range(len(PROTOCOL))])
        return matrix, {'witnesses': [witnesses[i] for i in range(len(PROTOCOL))], 'programs': programs}

def summary(matrix, keys):
    e = matrix.max(0)
    return {'maximum': measure(matrix)[0], 'squared_positive': measure(matrix)[1],
            'violations': {k: {'residual': float(v), 'case': int(matrix[:, i].argmax())}
                           for i, (k, v) in enumerate(zip(keys, e)) if v > TOL},
            'condition_maxima': np.maximum(matrix, 0).max(1).tolist()}

def run(source, destination, budget, seed, step):
    destination.mkdir(parents=True, exist_ok=True)
    e = Evaluator()
    with np.load(source, allow_pickle=False) as data:
        start = data['parameters'].copy()
    before, original = e.evaluate(start)
    if before is None:
        raise ValueError('invalid comparison baseline')
    x, current, evidence = start.copy(), before.copy(), original
    rng = np.random.default_rng(seed)
    trace = []
    fp = fingerprint(e.native)
    for file in ('phase105/raster_stability.py','phase105/sampling_guard.py','phase106/envelope.py','phase106/polygon_coverage.py'):
        fp['source'][file] = sha256((ROOT / file).read_bytes()).hexdigest()
    def save():
        atomic_npz(destination / 'checkpoint.npz', baseline=start, parameters=x, initial=before, current=current,
                   keys=np.array(e.keys), protocol=np.array(json.dumps(PROTOCOL)),
                   rng=np.array(json.dumps(rng.bit_generator.state)),
                   metadata=np.array(json.dumps({'fingerprint': fp, 'step': step, 'seed': seed, 'trials': len(trace),
                                                  'source_sha256': sha256(source.read_bytes()).hexdigest()})))
        report = {'scope': 'four-identity fixed-topology fixture, not production synthesis',
                  'protocol': PROTOCOL, 'baseline': summary(before,e.keys), 'current': summary(current,e.keys),
                  'conditions_evaluated': e.conditions_evaluated, 'evaluations': e.count,
                  'baseline_witnesses': original['witnesses'], 'current_witnesses': evidence['witnesses'],
                  'trace': trace, 'fingerprint': fp, 'production_qualified': False,
                  'continuous_phase_certified': False,
                  'all_conditions_feasible': bool((current <= TOL).all())}
        (destination / 'report.json').write_text(json.dumps(report, indent=2)+'\n')
    save()
    for trial in range(budget):
        block_masks = live_blocks(e.native, x)
        active = np.any(block_masks, axis=0)
        direction = np.zeros_like(x)
        direction[active] = rng.normal(size=active.sum())
        direction /= np.linalg.norm(direction)
        radius = step * (0.5, 1., 2., 4.)[trial % 4]
        proposal = x + radius * direction
        ceiling = np.maximum(current.max(0), 0.)
        order = np.argsort(-np.maximum(current,0).max(1), kind='stable')
        t = monotonic()
        proposed, detail = e.evaluate(proposal, ceiling, order)
        row = {'trial': trial, 'radius': radius, 'direction_norms': [float(np.linalg.norm(direction[b])) for b in block_masks],
               'accepted': False, 'seconds': monotonic()-t}
        if proposed is None:
            row.update(detail)
        else:
            row.update(reason='complete evaluation', result=summary(proposed,e.keys))
            if allowed(current, proposed):
                x, current, evidence = proposal, proposed, detail
                row['accepted'] = True
        trace.append(row)
        save()
        print(json.dumps({k: v for k, v in row.items() if k != 'result'},default=float),flush=True)
        if (current <= TOL).all():
            break
    return current

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=ROOT/'phase104/restored/native_checkpoint.npz')
    parser.add_argument('--output', type=Path, default=ROOT/'phase106/native')
    parser.add_argument('--budget',type=int,default=24)
    parser.add_argument('--seed',type=int,default=106)
    parser.add_argument('--step',type=float,default=.12)
    args = parser.parse_args()
    T.set_num_threads(1)
    try:
        if args.budget < 0 or not np.isfinite(args.step) or args.step <= 0:
            raise ValueError('invalid trial budget or step')
        run(args.source,args.output,args.budget,args.seed,args.step)
    except Exception as error:
        print('envelope: '+str(error or type(error).__name__).replace('\n',' '),file=sys.stderr)
        raise SystemExit(2)
