"""Replay four-identity solver failures without changing policy or geometry."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase102'))


def plateau():
    residual = np.array([.1, .09])
    jacobian = np.array([[0.], [-1.]])
    constraints = np.vstack((np.c_[jacobian, -jacobian, -np.ones(2)], [1., 1., 0.]))
    limits = np.r_[-residual, .2]
    first = linprog([0., 0., 1.], A_ub=constraints, b_ub=limits,
                    bounds=[(0, None)] * 3, method='highs')
    assert first.success
    # Positive-residual slack preserves the minimax optimum while resolving ties.
    a = np.array([[0., 0., -1., 0., 0.],
                  [-1., 1., -1., 0., 0.],
                  [1., 1., 0., 0., 0.],
                  [0., 0., 1., 0., 0.],
                  [0., 0., 0., -1., 0.],
                  [-1., 1., 0., 0., -1.]])
    b = np.array([-.1, -.09, .2, first.fun + 1e-12, -.1, -.09])
    second = linprog([0., 0., 0., 1., 1.], A_ub=a, b_ub=b,
                     bounds=[(0, None)] * 5, method='highs')
    assert second.success
    d1, d2 = first.x[0] - first.x[1], second.x[0] - second.x[1]
    before = np.maximum(residual, 0.)
    after = np.maximum(residual + jacobian[:, 0] * d2, 0.)
    assert d1 == 0. and after.max() <= before.max() + 1e-10
    assert after.sum() < before.sum() - 1e-10
    return {'first_step': float(d1), 'second_step': float(d2),
            'maximum_before': float(before.max()), 'maximum_after': float(after.max()),
            'positive_sum_before': float(before.sum()), 'positive_sum_after': float(after.sum()),
            'scope': 'Demonstrated LP tie defect, not proof of a plateau in the saved native trajectory.'}


def live_dimensions(n):
    active = n.m.edge.detach().numpy() >= 0
    pairs = n.m.ij.detach().numpy()
    degree = np.zeros((n.m.n, n.m.k), int)
    for j, (a, b) in enumerate(pairs):
        degree[:, a] += active[:, j]
        degree[:, b] += active[:, j]
    assert (n.m.smooth.detach().numpy() < 0).all()
    masks = [np.repeat((degree > 0)[..., None], 2, axis=2), degree > 0,
             np.repeat(active[..., None], 2, axis=2),
             np.zeros_like(degree, bool), np.zeros_like(degree, bool),
             np.zeros_like(active)]
    return np.concatenate([m.ravel() for m in masks]), degree


def native_audit():
    from native_solver import Native, T
    T.set_num_threads(1)
    n = Native(102)
    initial = n.pack()
    baseline = n.eval(initial)
    assert baseline is not None
    source = np.load(ROOT / 'phase103/native_checkpoint.npz')
    keys = tuple(source['keys'].tolist())
    assert tuple(baseline[0]) == keys
    init_error = float(np.max(np.abs(np.array([baseline[0][k] for k in keys]) - source['initial'])))
    assert init_error == 0.
    mask, degree = live_dimensions(n)
    continuous = int(n.offset[-2])
    inactive = ~mask
    inactive[continuous:] = False
    perturbed = initial.copy()
    perturbed[inactive] += .25
    unchanged = n.eval(perturbed)
    assert unchanged is not None and unchanged == baseline
    n.assign(initial)
    current = n.eval(source['parameters'])
    assert current is not None and tuple(current[0]) == keys
    checkpoint_error = float(np.max(np.abs(np.array([current[0][k] for k in keys]) - source['current'])))
    assert checkpoint_error == 0.
    changed = {}
    for name, lo, hi in zip(('xy', 'width', 'bend', 'angle', 'smooth', 'edge'), n.offset[:-1], n.offset[1:]):
        changed[name] = np.linalg.norm((source['parameters'] - initial)[lo:hi].reshape(4, -1), axis=1).tolist()
    remaining = [{'key': k, 'initial': float(a), 'current': float(b)}
                 for k, a, b in sorted(zip(keys, source['initial'], source['current']), key=lambda row: -row[2]) if b > 1e-8]
    return {'initial_residual_maximum_error': init_error,
            'checkpoint_residual_maximum_error': checkpoint_error,
            'constraints_per_state': len(keys),
            'initial_live_continuous_dimensions_per_identity': mask[:continuous].reshape(-1).sum().item() // 4,
            'initial_probed_dimensions_per_identity': continuous // 4,
            'initial_degree': degree.tolist(),
            'perturbed_native_noop_parameters': int(inactive.sum()),
            'noop_parameter_perturbation': .25,
            'noop_exact_legacy_and_anchored_residual_parity': unchanged == baseline,
            'parameter_changes_by_identity': changed,
            'remaining_positive_constraints': remaining,
            'checkpoint_fields': sorted(source.files),
            'missing_resume_state': ['random_generator_state', 'next_radius', 'initial_parameters',
                                     'evaluation_count', 'history', 'policy_fingerprint', 'source_fingerprint'],
            'load_cap': {'identities': 4, 'maximum_possible_sum': 3., 'configured_cap': 3.6,
                         'maximum_possible_residual': 3 / 3.6 - 1,
                         'constraint_cannot_bind_in_this_fixture': True,
                         'redundant_given_pair_caps_for_every_positive_identity_count': True,
                         'proof': 'Each feasible pair score is <=0.9, so sum_j(score_ij**4) <= (n-1)*0.9**4 < n*0.9.',
                         '36_identity_feasible_pair_upper_bound': 35 * .9**4,
                         '36_identity_load_cap': 36 * .9}}


def main():
    paths = ('phase100/gate.py', 'phase100/joint_graph.py', 'phase101/continuation.py',
             'phase101/restoration.py', 'phase102/native_solver.py', 'phase103/restore_native.py',
             'phase103/native_checkpoint.npz')
    result = {'scope': 'four synthetic identities, no alphabet generation',
              'plateau': plateau(), 'native': native_audit(),
              'source_sha256': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
              'release_qualified': False}
    path = Path(__file__).with_suffix('.json')
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, ValueError, ImportError) as error:
        print(f'constraint audit failed: {error or type(error).__name__}', file=sys.stderr)
        raise SystemExit(2)
