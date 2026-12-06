"""Native four-identity restoration with live probes and complete checkpoints."""
import argparse
from hashlib import sha256
from importlib import metadata as packages
import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog

from fast_native import FastNative, T, ROOT
from gate import compare


def measure(a):
    p = np.maximum(a, 0.)
    return float(p.max(initial=0.)), float(p @ p)


def improves(before, after, tol=1e-8):
    a, b = measure(before), measure(after)
    return b[0] < a[0] - tol or (b[0] <= a[0] + tol and b[1] < a[1] - tol)


def live_blocks(native, x):
    native.assign(x)
    m = native.m
    ij = m.ij.numpy()
    active = m.edge.detach().numpy() >= 0
    masks = [np.zeros(tuple(p.shape), bool) for p in native.params]
    xy = m.xy.detach().numpy()
    pos = 2.9 + (np.array(m.cell) - 5.8) / (1 + np.exp(-xy))
    smooth = m.smooth.detach().numpy() >= 0
    angle = m.angle.detach().numpy()
    for i in range(m.n):
        degree = np.bincount(ij[active[i]].ravel(), minlength=m.k)
        used = degree > 0
        masks[0][i, used] = True
        masks[1][i, used] = True
        aligned = smooth[i] & (degree == 2)
        for e, (u, v) in enumerate(ij):
            if active[i, e]:
                masks[2][i, e] = [not aligned[u], not aligned[v]]
        for u in np.flatnonzero(aligned):
            neighbors = [v if u == a else a for a, v in ij[active[i]] if u in (a, v)]
            rays = pos[i, neighbors] - pos[i, u]
            rays /= np.maximum(np.linalg.norm(rays, axis=1, keepdims=True), 1e-6)
            axis = np.array([np.cos(angle[i, u]), np.sin(angle[i, u])])
            masks[3][i, u] = np.prod(rays @ axis) < -1e-5
    blocks = []
    for i in range(m.n):
        parts = []
        for mask in masks:
            q = np.zeros_like(mask)
            q[i] = mask[i]
            parts.append(q.ravel())
        blocks.append(np.concatenate(parts))
    return blocks


def linear_step(a, jacobian, owners, radius):
    """Minimize worst violation, then positive slack at that same optimum."""
    k = jacobian.shape[1]
    m = len(a)
    if not k:
        return None
    trust = np.array([np.r_[np.array(owners) == i, np.array(owners) == i, 0.]
                      for i in sorted(set(owners))], float)
    first_a = np.vstack((np.c_[jacobian, -jacobian, -np.ones(m)], trust))
    first_b = np.r_[-a, np.full(len(trust), radius)]
    first = linprog(np.r_[np.zeros(2 * k), 1.], A_ub=first_a, b_ub=first_b,
                    bounds=[(0, None)] * (2 * k + 1), method='highs')
    if not first.success:
        return None
    ceiling = max(0., float(first.x[-1])) + 1e-9
    second_a = np.vstack((
        np.c_[jacobian, -jacobian, np.zeros((m, m))],
        np.c_[jacobian, -jacobian, -np.eye(m)],
        np.c_[trust[:, :-1], np.zeros((len(trust), m))],
    ))
    second_b = np.r_[ceiling - a, -a, np.full(len(trust), radius)]
    second = linprog(np.r_[np.zeros(2 * k), np.ones(m)], A_ub=second_a,
                     b_ub=second_b, bounds=[(0, None)] * (2 * k + m), method='highs')
    solution = second.x if second.success else first.x
    step = solution[:k] - solution[k:2 * k]
    predicted = a + jacobian @ step
    return step, {'predicted_maximum': measure(predicted)[0],
                  'predicted_positive_sum': float(np.maximum(predicted, 0).sum()),
                  'secondary_solved': bool(second.success)}


def atomic_npz(path, **arrays):
    temp = path.with_suffix('.tmp')
    with temp.open('wb') as handle:
        np.savez_compressed(handle, **arrays)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def fingerprint(native):
    names = ('phase104/restore_joint.py', 'phase104/fast_native.py',
             'phase102/native_solver.py', 'phase102/path_witness.py',
             'phase101/continuation.py', 'phase100/joint_graph.py',
             'phase100/gate.py', 'phase100/observer.py', 'phase100/family.py',
             'phase100/context.py', 'phase100/test_overhaul.py', 'phase97/latent.py')
    policy = {key: repr(value) for key, value in vars(native.p).items()}
    return {'source': {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in names},
            'policy': policy, 'python': sys.version,
            'packages': {name: packages.version(name) for name in
                         ('numpy', 'scipy', 'torch', 'scikit-image', 'shapely')}}


class Restoration:
    def __init__(self, destination, seed=104, directions=4, radius=1.0):
        self.dest = Path(destination)
        self.dest.mkdir(parents=True, exist_ok=True)
        self.native = FastNative(102)
        self.rng = np.random.default_rng(seed)
        self.config = {'seed': seed, 'directions_per_identity': directions,
                       'initial_radius': radius, 'fixture_seed': 102}
        self.radius = radius
        self.round = 0
        self.history = []
        self.journal = []
        self.verification_evaluations = 0
        self.fingerprint = fingerprint(self.native)

    def validate_parameters(self, value):
        if value.shape != (sum(self.native.sizes),) or not np.isfinite(value).all():
            raise ValueError('invalid checkpoint parameter shape or values')

    def retain_eligible(self):
        if compare(self.initial[0], self.current[0])['accepted']:
            if (self.committed is None or
                    improves(self.vector(self.committed), self.vector(self.current))):
                self.committed_x = self.x.copy()
                self.committed = tuple(dict(row) for row in self.current)

    def vector(self, outcome, which=0):
        if tuple(outcome[which]) != self.keys:
            raise ValueError('constraint keys changed')
        value = np.array([outcome[which][k] for k in self.keys])
        if not np.isfinite(value).all():
            raise ValueError('nonfinite constraint')
        return value

    def initialize(self, source=None):
        self.start = self.native.pack()
        self.initial = self.native.eval(self.start)
        if self.initial is None:
            raise ValueError('invalid initial native fixture')
        self.keys = tuple(self.initial[0])
        self.x = self.start.copy()
        self.current = self.initial
        self.committed_x, self.committed = None, None
        if source is not None:
            with np.load(source, allow_pickle=False) as checkpoint:
                self.x = checkpoint['parameters'].copy()
                self.validate_parameters(self.x)
                self.current = self.native.eval(self.x)
                if self.current is None or tuple(checkpoint['keys']) != self.keys:
                    raise ValueError('invalid imported checkpoint')
                for field, actual in [('initial', self.vector(self.initial)),
                                      ('current', self.vector(self.current))]:
                    if (checkpoint[field].shape != actual.shape or
                            not np.allclose(checkpoint[field], actual, rtol=0, atol=1e-10)):
                        raise ValueError('imported checkpoint residual mismatch')
            self.journal.append({'event': 'import_state',
                                 'source': str(source), 'trajectory_resumed': False})
        self.imported = self.x.copy()
        self.retain_eligible()
        self.native.assign(self.x)
        self.save()

    def load_eligible(self, path):
        with np.load(path, allow_pickle=False) as checkpoint:
            point = checkpoint['parameters'].copy()
            self.validate_parameters(point)
            outcome = self.native.eval(point)
            if (outcome is None or tuple(checkpoint['keys']) != self.keys
                    or not np.array_equal(checkpoint['current'], self.vector(outcome))
                    or not compare(self.initial[0], outcome[0])['accepted']):
                raise ValueError('imported state is not commit eligible')
        if self.committed is None or improves(self.vector(self.committed), self.vector(outcome)):
            self.committed_x, self.committed = point, outcome
        self.native.assign(self.x)
        self.journal.append({'event': 'import_eligible_state', 'source': str(path)})
        self.save()

    def resume(self, path):
        with np.load(path, allow_pickle=False) as checkpoint:
            metadata = json.loads(str(checkpoint['metadata']))
            if metadata['schema'] != 2:
                raise ValueError('unsupported checkpoint schema')
            if metadata['fingerprint'] != self.fingerprint:
                raise ValueError('checkpoint source, policy, or runtime mismatch')
            self.config = metadata['config']
            if (self.config['fixture_seed'] != 102 or self.config['directions_per_identity'] < 1
                    or self.config['initial_radius'] <= 0):
                raise ValueError('invalid checkpoint configuration')
            self.radius = metadata['radius']
            self.round = metadata['round']
            self.history = metadata['history']
            self.journal = metadata['journal']
            self.rng.bit_generator.state = metadata['rng_state']
            self.keys = tuple(checkpoint['keys'])
            self.start = checkpoint['start'].copy()
            self.imported = checkpoint['imported'].copy()
            self.x = checkpoint['parameters'].copy()
            for value in (self.start, self.imported, self.x):
                self.validate_parameters(value)
            self.initial = self.native.eval(self.start)
            self.current = self.native.eval(self.x)
            if self.initial is None or self.current is None:
                raise ValueError('invalid resumed native geometry')
            for field, actual in [('initial', self.vector(self.initial)),
                                  ('current', self.vector(self.current)),
                                  ('current_anchored', self.vector(self.current, 1))]:
                if not np.array_equal(checkpoint[field], actual):
                    raise ValueError('resumed checkpoint residual mismatch')
            self.committed_x, self.committed = None, None
            verification_count = 2
            if metadata['has_committed']:
                self.committed_x = checkpoint['committed_parameters'].copy()
                self.validate_parameters(self.committed_x)
                self.committed = self.native.eval(self.committed_x)
                verification_count += 1
                if (self.committed is None or not compare(self.initial[0], self.committed[0])['accepted']
                        or not np.array_equal(checkpoint['committed'], self.vector(self.committed))
                        or not np.array_equal(checkpoint['committed_anchored'], self.vector(self.committed, 1))):
                    raise ValueError('invalid committed checkpoint')
            self.native.count = metadata['evaluation_count']
            self.verification_evaluations = metadata['verification_evaluations'] + verification_count
        self.native.assign(self.x)
        self.journal.append({'event': 'resume_verified', 'round': self.round})

    def save(self):
        metadata = {'schema': 2, 'config': self.config, 'round': self.round,
                    'radius': self.radius, 'rng_state': self.rng.bit_generator.state,
                    'evaluation_count': self.native.count,
                    'verification_evaluations': self.verification_evaluations,
                    'history': self.history, 'journal': self.journal,
                    'fingerprint': self.fingerprint, 'has_committed': self.committed is not None}
        atomic_npz(self.dest / 'native_checkpoint.npz', parameters=self.x,
                   start=self.start, imported=self.imported, keys=np.array(self.keys),
                   initial=self.vector(self.initial), current=self.vector(self.current),
                   current_anchored=self.vector(self.current, 1),
                   committed_parameters=self.committed_x if self.committed is not None else np.empty(0),
                   committed=self.vector(self.committed) if self.committed is not None else np.empty(0),
                   committed_anchored=self.vector(self.committed, 1) if self.committed is not None else np.empty(0),
                   metadata=np.array(json.dumps(metadata, sort_keys=True)))
        output = self.summary()
        temp = self.dest / 'native_validation.tmp'
        temp.write_text(json.dumps(output, indent=2) + '\n')
        os.replace(temp, self.dest / 'native_validation.json')

    def summary(self):
        decision = compare(self.initial[0], self.current[0])
        return {'scope': 'four synthetic identities, fixed five-node capacity, not an alphabet',
                'config': self.config, 'initial': measure(self.vector(self.initial)),
                'final': measure(self.vector(self.current)),
                'anchored_maximum': measure(self.vector(self.current, 1))[0],
                'strict_commit': decision, 'feasible': decision['feasible'],
                'retained_commit': (None if self.committed is None else {
                    'measure': measure(self.vector(self.committed)),
                    'decision': compare(self.initial[0], self.committed[0]),
                    'violations': {k: v for k, v in self.committed[0].items() if v > 1e-8}}),
                'native_evaluations': self.native.count,
                'resume_verification_evaluations': self.verification_evaluations,
                'violations': {k: v for k, v in self.current[0].items() if v > 1e-8},
                'coordinate_change_from_initial': np.linalg.norm(
                    (self.x - self.start)[:self.native.sizes[0]].reshape(4, -1), axis=1).tolist(),
                'coordinate_change_from_import': np.linalg.norm(
                    (self.x - self.imported)[:self.native.sizes[0]].reshape(4, -1), axis=1).tolist(),
                'history': self.history, 'journal': self.journal,
                'release_qualified': False}

    def iterate(self):
        before = self.vector(self.current)
        blocks = live_blocks(self.native, self.x)
        basis, derivatives, owners = [], [], []
        epsilon = min(.6, max(.15, self.radius * .5))
        skipped = invalid = 0
        measured = {}
        for i, mask in enumerate(blocks):
            indices = np.flatnonzero(mask)
            if not len(indices):
                continue
            for _ in range(self.config['directions_per_identity']):
                d = np.zeros_like(self.x)
                d[indices] = self.rng.choice([-1., 1.], size=len(indices)) / np.sqrt(len(indices))
                left = self.native.eval(self.x - epsilon * d)
                right = self.native.eval(self.x + epsilon * d)
                if left is None or right is None:
                    invalid += 1
                    continue
                for sign, outcome in ((-1., left), (1., right)):
                    value = self.vector(outcome)
                    if improves(before, value) and (i not in measured or improves(measured[i][0], value)):
                        measured[i] = (value, sign * epsilon * d)
                gradient = (self.vector(right) - self.vector(left)) / (2 * epsilon)
                if np.max(abs(gradient)) < 1e-12:
                    skipped += 1
                    continue
                basis.append(d)
                derivatives.append(gradient)
                owners.append(i)
        accepted = []
        trials = []
        model = None
        if basis:
            basis = np.stack(basis)
            model = linear_step(before, np.stack(derivatives, 1), owners, self.radius)
            if model is not None:
                coefficients, detail = model
                step = coefficients @ basis
                for fraction in (1., .5, .25):
                    trial = self.x + fraction * step
                    outcome = self.native.eval(trial)
                    trials.append({'kind': 'linear', 'fraction': fraction,
                                   'measure': measure(self.vector(outcome)) if outcome is not None else None})
                    if outcome is not None and improves(before, self.vector(outcome)):
                        self.x, self.current = trial, outcome
                        self.retain_eligible()
                        accepted.append('continuous')
                        break
        if not accepted and measured:
            step = np.sum([entry[1] for entry in measured.values()], axis=0)
            for fraction in (1., .5, .25):
                trial = self.x + fraction * step
                outcome = self.native.eval(trial)
                trials.append({'kind': 'measured_joint', 'fraction': fraction,
                               'owners': sorted(measured),
                               'measure': measure(self.vector(outcome)) if outcome is not None else None})
                if outcome is not None and improves(before, self.vector(outcome)):
                    self.x, self.current = trial, outcome
                    self.retain_eligible()
                    accepted.append('measured_joint')
                    break
        active = set()
        for key, value in self.current[0].items():
            if value > 0 and key.startswith(('pair/', 'optical/')):
                active.update(map(int, key.split('/')[-2:]))
        if len(active) < 2:
            active = set(range(4))
        for _ in range(3):
            trial = self.x.copy()
            gates = trial[self.native.offset[-2]:].reshape(4, -1)
            for i in sorted(active):
                j = self.rng.integers(gates.shape[1])
                gates[i, j] = 1. if gates[i, j] < 0 else -1.
                if not (gates[i] >= 0).any():
                    gates[i, j] = 1.
            outcome = self.native.eval(trial)
            trials.append({'kind': 'topology',
                           'measure': measure(self.vector(outcome)) if outcome is not None else None})
            if outcome is not None and improves(self.vector(self.current), self.vector(outcome)):
                self.x, self.current = trial, outcome
                self.retain_eligible()
                accepted.append('coupled_topology')
                break
        self.round += 1
        row = {'round': self.round, 'evaluations': self.native.count,
               'maximum': measure(self.vector(self.current))[0],
               'sum_squared': measure(self.vector(self.current))[1],
               'violations': int((self.vector(self.current) > 1e-8).sum()),
               'radius_used': self.radius, 'live_dimensions': [int(b.sum()) for b in blocks],
               'probe_directions': len(owners), 'zero_response_probes': skipped,
               'invalid_probes': invalid, 'accepted_transactions': accepted,
               'strict_commit': compare(self.initial[0], self.current[0])['accepted'],
               'trials': trials,
               'linear_model': model[1] if model else None}
        self.history.append(row)
        self.radius = min(2., self.radius * 1.15) if accepted else max(.15, self.radius * .65)
        self.native.assign(self.x)
        self.save()
        return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rounds', type=int, default=8)
    parser.add_argument('--directions', type=int, default=4)
    parser.add_argument('--seed', type=int, default=104)
    parser.add_argument('--radius', type=float, default=1.)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'native')
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--import-state', type=Path)
    parser.add_argument('--eligible-state', type=Path)
    parser.add_argument('--fresh', action='store_true')
    parser.add_argument('--progress', action='store_true')
    args = parser.parse_args()
    if args.rounds < 0 or args.directions < 1 or args.radius <= 0:
        parser.error('positive directions/radius and nonnegative rounds required')
    T.set_num_threads(1)
    try:
        solver = Restoration(args.output, args.seed, args.directions, args.radius)
        if args.resume:
            solver.resume(args.resume)
        else:
            solver.initialize(args.import_state if args.import_state else
                              (None if args.fresh else ROOT / 'phase103/native_checkpoint.npz'))
        if args.eligible_state:
            solver.load_eligible(args.eligible_state)
        for _ in range(args.rounds):
            if measure(solver.vector(solver.current))[0] <= 1e-8:
                break
            row = solver.iterate()
            if args.progress:
                print(json.dumps(row), flush=True)
        solver.save()
    except (ValueError, OSError) as error:
        print('restoration: ' + str(error).replace('\n', ' '), file=sys.stderr)
        return 3
    except Exception as error:
        print('restoration: ' + type(error).__name__ + ': ' + str(error).replace('\n', ' '), file=sys.stderr)
        return 4
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
