"""Bounded dense joint polling of native constraints, without a derivative model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase104'))
from restore_joint import Restoration, T, compare, improves, live_blocks, measure


class NativePoll(Restoration):
    def __init__(self, destination, seed=105, step=.1, batch=8):
        if not np.isfinite(step) or step <= 0 or not isinstance(batch, int) or batch < 1:
            raise ValueError('invalid poll step or batch size')
        super().__init__(destination, seed=seed, directions=1, radius=step)
        self.fingerprint['source']['phase105/native_poll.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
        self.config.update(method='dense_joint_native_poll_v1', radius_metric='total_live_parameter_Euclidean_norm',
                           poll_state={'basis': [], 'indices': [], 'cursor': 0, 'generation': 0,
                                       'trial_evaluations': 0, 'batch_directions': batch})

    @property
    def state(self):
        return self.config['poll_state']

    def resume(self, path):
        super().resume(path)
        if self.config.get('method') != 'dense_joint_native_poll_v1' or not np.isfinite(self.radius) or self.radius <= 0:
            raise ValueError('invalid poll checkpoint configuration')
        indices = np.asarray(self.state['indices'])
        basis = np.asarray(self.state['basis'])
        if len(indices):
            if (indices.ndim != 1 or not np.issubdtype(indices.dtype, np.integer)
                    or len(np.unique(indices)) != len(indices) or indices.min() < 0
                    or indices.max() >= len(self.x) or basis.shape != (len(indices), len(indices))
                    or not np.isfinite(basis).all()
                    or not np.allclose(basis @ basis.T, np.eye(len(indices)), atol=1e-10, rtol=0)):
                raise ValueError('invalid poll basis checkpoint')
        elif basis.size:
            raise ValueError('poll basis has no active indices')
        for name in ('cursor', 'generation', 'trial_evaluations', 'batch_directions'):
            if not isinstance(self.state[name], int) or self.state[name] < 0:
                raise ValueError('invalid poll counter')
        if self.state['cursor'] > len(indices) or self.state['batch_directions'] < 1:
            raise ValueError('invalid poll cursor or batch size')

    def make_basis(self, indices):
        q, _ = np.linalg.qr(self.rng.normal(size=(len(indices), len(indices))))
        self.state.update(basis=q.T.tolist(), indices=indices.tolist(), cursor=0,
                          generation=self.state['generation'] + 1,
                          orthogonality_error=float(np.max(abs(q.T @ q - np.eye(len(indices))))))

    def poll(self, directions=None):
        before = self.vector(self.current)
        blocks = live_blocks(self.native, self.x)
        indices = np.flatnonzero(np.any(blocks, axis=0))
        if not len(indices):
            raise ValueError('no live native parameters')
        if self.state['indices'] != indices.tolist():
            self.make_basis(indices)
        start = self.x.copy()
        best_x, best = self.x, self.current
        trials, changed, invalid, supports = [], 0, 0, []
        count = self.state['batch_directions'] if directions is None else directions
        step = self.radius
        for _ in range(count):
            if self.state['cursor'] == len(indices):
                self.make_basis(indices)
            cursor = self.state['cursor']
            generation = self.state['generation']
            direction = np.zeros_like(start)
            direction[indices] = self.state['basis'][cursor]
            self.state['cursor'] += 1
            supports.append([float(np.linalg.norm(direction[mask])) for mask in blocks])
            for sign in (1., -1.):
                point = start + sign * step * direction
                outcome = self.native.eval(point)
                self.state['trial_evaluations'] += 1
                values = None if outcome is None else self.vector(outcome)
                invalid += int(outcome is None)
                changed += int(values is not None and not np.array_equal(values, before))
                trials.append({'generation': generation, 'direction': cursor, 'sign': sign,
                               'measure': None if values is None else measure(values)})
                if outcome is not None and improves(self.vector(best), values):
                    best_x, best = point, outcome
                if outcome is not None and measure(values)[0] <= 1e-8:
                    break
            if measure(self.vector(best))[0] <= 1e-8:
                break
        accepted = improves(before, self.vector(best))
        if accepted:
            self.x, self.current = best_x, best
            self.retain_eligible()
            self.radius = min(.8, self.radius * 1.25)
        elif changed == 0 and invalid == 0:
            self.radius = min(.8, self.radius * 2)
        else:
            self.radius = max(1e-6, self.radius * .5)
        self.round += 1
        row = {'round': self.round, 'evaluations': self.native.count,
               'poll_trial_evaluations': self.state['trial_evaluations'],
               'step_used': step, 'next_step': self.radius, 'live_dimensions': len(indices),
               'basis_generation': self.state['generation'], 'basis_cursor': self.state['cursor'],
               'maximum': measure(self.vector(self.current))[0],
               'sum_squared': measure(self.vector(self.current))[1],
               'violations': int((self.vector(self.current) > 1e-8).sum()),
               'accepted_transactions': ['dense_joint_poll'] if accepted else [],
               'strict_commit': compare(self.initial[0], self.current[0])['accepted'],
               'changed_raster_residual_trials': changed, 'invalid_trials': invalid,
               'direction_norm_by_identity': supports, 'trials': trials}
        self.history.append(row)
        self.native.assign(self.x)
        self.save()
        return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'native_poll')
    parser.add_argument('--import-state', type=Path, default=Path(__file__).parent / 'native/native_checkpoint.npz')
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--budget', type=int, default=192)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--step', type=float, default=.1)
    parser.add_argument('--seed', type=int, default=105)
    parser.add_argument('--progress', action='store_true')
    args = parser.parse_args()
    if args.budget < 0 or args.budget % 2:
        raise ValueError('budget must be a nonnegative even number')
    T.set_num_threads(1)
    solver = NativePoll(args.output, seed=args.seed, step=args.step, batch=args.batch)
    if args.resume:
        solver.resume(args.resume)
    else:
        solver.initialize(args.import_state)
    used = 0
    while used < args.budget and measure(solver.vector(solver.current))[0] > 1e-8:
        count = solver.native.count
        row = solver.poll(min(solver.state['batch_directions'], (args.budget - used) // 2))
        used += solver.native.count - count
        if args.progress:
            print(json.dumps({k: v for k, v in row.items() if k not in ('trials', 'direction_norm_by_identity')}), flush=True)
    solver.save()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('native poll: ' + (str(error) or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
