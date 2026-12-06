"""Reconstruct first Phase104 LP step and audit its native model discrepancy."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from fast_native import FastNative, T, ROOT, O, raster_key
from restore_joint import live_blocks, linear_step, measure


def path_details(native, raster, i, j):
    features = [native._descriptors(raster_key(raster[k]))[0] for k in (i, j)]
    scales = []
    for sigma, x, y in zip(O.SCALES, features[0]['views'], features[1]['views']):
        p, w = x['paths']
        q, v = y['paths']
        item = {'scale': sigma, 'path_counts': [len(p), len(q)]}
        if len(p) and len(q):
            distance = cdist(p, q) / np.sqrt(p.shape[1])
            score = np.exp(-.5 * (distance / .055) ** 2) * np.sqrt(np.minimum(w[:, None], v[None, :]))
            u, z = np.unravel_index(score.argmax(), score.shape)
            item.update(score=float(score[u, z]), indices=[int(u), int(z)],
                        path_mass=[float(w[u]), float(v[z])], distance=float(distance[u, z]))
        scales.append(item)
    return scales


def structure(raster):
    result = []
    for a in raster:
        views = []
        for sigma in O.SCALES:
            m = O.gaussian_filter(np.pad(a, 12), 2 * sigma) > .5
            _, g, d = O.latent.graph(m)
            views.append({'scale': sigma, 'pixels': int(m.sum()), 'nodes': len(g),
                          'edges': int((g > 0).sum() // 2), 'endpoints': int((d == 1).sum()),
                          'junctions': int((d > 2).sum()), 'medial_length': float(g.sum() / 2)})
        result.append(views)
    return result


def run():
    T.set_num_threads(1)
    native = FastNative(102)
    checkpoint = np.load(ROOT / 'phase103/native_checkpoint.npz')
    x = checkpoint['parameters'].copy()
    current = native.eval(x)
    keys = tuple(current[0])
    vector = lambda outcome: np.array([outcome[0][k] for k in keys])
    before = vector(current)
    base_raster = native.last_raster.copy()
    base_witness = dict(native.last_witnesses)
    rng = np.random.default_rng(104)
    basis, derivatives, owners, probes = [], [], [], []
    probe_vectors, best_by_owner = [], {}
    for i, mask in enumerate(live_blocks(native, x)):
        indices = np.flatnonzero(mask)
        if not len(indices):
            continue
        for local in range(4):
            d = np.zeros_like(x)
            d[indices] = rng.choice([-1., 1.], size=len(indices)) / np.sqrt(len(indices))
            left = native.eval(x - .5 * d)
            left_raster = None if native.last_raster is None else native.last_raster.copy()
            right = native.eval(x + .5 * d)
            right_raster = None if native.last_raster is None else native.last_raster.copy()
            if left is None or right is None:
                continue
            gradient = vector(right) - vector(left)
            if np.max(abs(gradient)) < 1e-12:
                continue
            basis.append(d)
            derivatives.append(gradient)
            owners.append(i)
            lvec, rvec = vector(left), vector(right)
            probe_vectors.append([lvec, rvec])
            probes.append({'identity': i, 'local': local, 'left_measure': measure(lvec),
                           'right_measure': measure(rvec),
                           'left_worst': keys[int(lvec.argmax())],
                           'right_worst': keys[int(rvec.argmax())],
                           'left_cluster_path': left[0]['cluster/shared_path/3'],
                           'right_cluster_path': right[0]['cluster/shared_path/3'],
                           'left_changed_raster_pixels': [int(np.count_nonzero(a != b)) for a, b in zip(base_raster, left_raster)],
                           'right_changed_raster_pixels': [int(np.count_nonzero(a != b)) for a, b in zip(base_raster, right_raster)]})
            for sign, value in [(-1., lvec), (1., rvec)]:
                rank = measure(value)
                if i not in best_by_owner or rank < best_by_owner[i][0]:
                    best_by_owner[i] = (rank, sign * .5 * d, local, sign)
    basis = np.stack(basis)
    jacobian = np.stack(derivatives, 1)
    coefficients, detail = linear_step(before, jacobian, owners, 1.)
    step = coefficients @ basis
    trials = []
    states = {'baseline': base_raster}
    for fraction in (1., .5, .25):
        outcome = native.eval(x + fraction * step)
        if outcome is None:
            trials.append({'fraction': fraction, 'invalid': True})
            continue
        actual = vector(outcome)
        predicted = before + fraction * jacobian @ coefficients
        raster = native.last_raster.copy()
        difference = actual - predicted
        worst = int(actual.argmax())
        affected = np.argsort(-abs(difference))[:12]
        top_keys = np.argsort(-actual)[:10]
        entry = {'fraction': fraction, 'actual_measure': measure(actual),
                 'predicted_measure': measure(predicted), 'worst_constraint': keys[worst],
                 'worst_actual': float(actual[worst]), 'worst_predicted': float(predicted[worst]),
                 'largest_model_errors': [{'key': keys[k], 'baseline': float(before[k]),
                                          'predicted': float(predicted[k]), 'actual': float(actual[k]),
                                          'error': float(difference[k])} for k in affected],
                 'top_residuals': {keys[k]: float(actual[k]) for k in top_keys},
                 'changed_raster_pixels': [int(np.count_nonzero(a != b)) for a, b in zip(base_raster, raster)],
                 'structure': structure(raster), 'path_witnesses': {}}
        relevant = [k for k in range(len(keys)) if max(before[k], actual[k], predicted[k]) > 0]
        relevant.sort(key=lambda k: -abs(difference[k]))
        entry['violated_model_errors'] = [{'key': keys[k], 'baseline': float(before[k]),
                                          'predicted': float(predicted[k]), 'actual': float(actual[k]),
                                          'error': float(difference[k])} for k in relevant]
        entry['changed_threshold_masks'] = [[int(np.count_nonzero(
            (O.gaussian_filter(np.pad(base_raster[i], 12), 2 * scale) > .5)
            != (O.gaussian_filter(np.pad(raster[i], 12), 2 * scale) > .5)))
            for scale in O.SCALES] for i in range(4)]
        for i in range(4):
            for j in range(i + 1, 4):
                entry['path_witnesses'][f'{i}/{j}'] = path_details(native, raster, i, j)
        for key in [keys[k] for k in top_keys if keys[k].startswith(('cluster/', 'optical/'))]:
            entry.setdefault('active_witnesses', {})[key] = {'baseline': base_witness.get(key),
                                                           'trial': native.last_witnesses.get(key)}
        trials.append(entry)
        states[str(fraction)] = raster
    combined = sum(row[1] for row in best_by_owner.values())
    joint_trials = []
    for fraction in (1., .5, .25):
        outcome = native.eval(x + fraction * combined)
        joint_trials.append({'fraction': fraction, 'actual_measure': None if outcome is None else measure(vector(outcome)),
                             'worst_constraint': None if outcome is None else keys[int(vector(outcome).argmax())]})
    output = {'scope': 'exact first-round audit, no state committed',
              'configuration': {'seed': 104, 'directions_per_identity': 4, 'radius': 1., 'epsilon': .5},
              'baseline_measure': measure(before), 'linear_model': detail,
              'coefficients': coefficients.tolist(), 'direction_owners': owners, 'probes': probes,
              'best_probes_per_identity': {str(i): {'measure': row[0], 'local': row[2], 'sign': row[3]}
                                          for i, row in best_by_owner.items()},
              'coupled_probe_trials': joint_trials,
              'baseline_structure': structure(base_raster), 'trials': trials,
              'baseline_path_witnesses': {f'{i}/{j}': path_details(native, base_raster, i, j)
                                          for i in range(4) for j in range(i + 1, 4)}}
    dest = Path(__file__).parent
    (dest / 'model_audit.json').write_text(json.dumps(output, indent=2))
    np.savez_compressed(dest / 'model_audit_states.npz', parameters=x, step=step, keys=np.array(keys),
                        before=before, jacobian=jacobian, coefficients=coefficients, basis=basis,
                        probe_vectors=np.array(probe_vectors), combined_probe_step=combined, **states)
    print(json.dumps({'baseline': output['baseline_measure'], 'model': detail,
                      'trials': [{k: v for k, v in t.items() if k in
                                  ('fraction', 'actual_measure', 'predicted_measure', 'worst_constraint',
                                   'worst_actual', 'worst_predicted', 'top_residuals')}
                                 for t in trials]}, indent=2))


def supplement():
    T.set_num_threads(1)
    dest = Path(__file__).parent
    output = json.loads((dest / 'model_audit.json').read_text())
    states = np.load(dest / 'model_audit_states.npz')
    x, step = states['parameters'], states['step']
    native = FastNative(102)
    baseline = native.eval(x)
    keys = tuple(baseline[0])
    vec = lambda outcome: np.array([outcome[0][k] for k in keys])
    np.testing.assert_array_equal(vec(baseline), states['before'])
    best = output['best_probes_per_identity']
    subset = np.zeros_like(x)
    chosen = []
    for owner, record in best.items():
        if tuple(record['measure']) < measure(states['before']):
            index = next(i for i, p in enumerate(output['probes'])
                         if p['identity'] == int(owner) and p['local'] == record['local'])
            subset += record['sign'] * .5 * states['basis'][index]
            chosen.append(int(owner))
    trials = []
    for kind, direction, fractions in [('smaller_lp', step, (.125, .0625, .03125)),
                                       ('useful_blocks_together', subset, (1., .5, .25))]:
        for fraction in fractions:
            trial = native.eval(x + fraction * direction)
            trials.append({'kind': kind, 'fraction': fraction,
                           'actual_measure': None if trial is None else measure(vec(trial)),
                           'worst_constraint': None if trial is None else keys[int(vec(trial).argmax())],
                           'active_identities': chosen if kind == 'useful_blocks_together' else None})
    output['supplemental_trials'] = trials
    output['joint_update_note'] = ('Useful-block trials combine measured directions in one proposal. '
                                   'Every pair, family, visibility and context constraint is rescanned. '
                                   'Other identities may have zero updates; joint evaluation does not require '
                                   'every identity to move. No diagnostic state is accepted or committed.')
    (dest / 'model_audit.json').write_text(json.dumps(output, indent=2))
    print(json.dumps(trials, indent=2))


if __name__ == '__main__':
    if '--extend-only' not in sys.argv:
        run()
    supplement()
