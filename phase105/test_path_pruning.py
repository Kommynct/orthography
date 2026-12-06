"""Brute-force parity for mass-bound pruning, using geometric and saved fixtures."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.distance import cdist

from path_counterexamples import fixtures
import registered_paths as P


def brute_force(a, b, kind):
    field = 'original_mass' if kind == 'retained' else 'observed_mass'
    best = None
    for left_view, right_view in zip(a['views'], b['views']):
        left, right = left_view[kind], right_view[kind]
        if not left or not right:
            continue
        p = np.array([x['signature'][0] for x in left])
        q = np.array([x['signature'] for x in right])
        distances = cdist(p, q.reshape(-1, 55)).reshape(len(left), len(right), 2).min(2) / np.sqrt(55)
        kernel = np.exp(-.5 * (distances / .055) ** 2)
        weights = np.sqrt(np.minimum(np.array([x[field] for x in left])[:, None],
                                     np.array([x[field] for x in right])[None, :]))
        score = float((kernel * weights).max())
        best = score if best is None else max(best, score)
    return best


def check_witness(result, a, b, kind):
    witness = result['witness']
    if witness is None:
        assert result['score'] is None
        return
    field = 'original_mass' if kind == 'retained' else 'observed_mass'
    shapes = []
    for side, description in [('left', a), ('right', b)]:
        value = witness[side]
        view = next(x for x in description['views'] if x['scale'] == witness['scale'])
        path = view['paths'][value['id']]
        coordinates = (view['points'][path['nodes']] - 12) / 2
        original = (description['original_points'][path['original_nodes']] - 12) / 2
        assert np.array_equal(coordinates, np.array(value['current_coordinates']))
        assert np.array_equal(original.reshape(-1, 2), np.array(value['original_coordinates']).reshape(-1, 2))
        assert path[field] == value[field]
        shapes.append(path)
    distances = cdist(shapes[0]['signature'][:1], shapes[1]['signature']).min() / np.sqrt(55)
    kernel = float(np.exp(-.5 * (distances / .055) ** 2))
    expected = kernel * np.sqrt(min(shapes[0][field], shapes[1][field]))
    assert kernel == witness['kernel'] and expected == result['score']


def run():
    raw = fixtures()
    names = ('stable_bar', 'stable_bend', 'within_component_merge', 'dots_8', 'dots_6')
    descriptions = {name: P.describe(raw[name]) for name in names}
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / 'phase92'))
    from regress import CH, load
    historical = load(root / 'phase95/95005/alphabet94.json')
    for character in 'jx47':
        descriptions['phase95_' + character] = P.describe(historical[CH.index(character)])
    historical = load(root / 'phase97/99001/alphabet94.json')
    for character in 'ao':
        descriptions['phase99_' + character] = P.describe(historical[CH.index(character)])
    cases = [('stable_bar', 'stable_bar'), ('stable_bar', 'stable_bend'),
             ('stable_bar', 'within_component_merge'), ('dots_8', 'dots_6'),
             ('phase95_j', 'phase95_x'), ('phase95_4', 'phase95_7'), ('phase99_a', 'phase99_o')]
    results, comparisons = {}, 0
    maximum_error = 0.
    for left, right in cases:
        a, b = descriptions[left], descriptions[right]
        forward = P.pair(a, b)
        backward = P.pair(b, a)
        record = {}
        for kind in ('retained', 'observed'):
            brute = brute_force(a, b, kind)
            reverse = brute_force(b, a, kind)
            for optimized, expected, x, y in [(forward[kind], brute, a, b), (backward[kind], reverse, b, a)]:
                comparisons += 1
                assert optimized['available'] == (expected is not None)
                if expected is not None:
                    error = abs(optimized['score'] - expected)
                    maximum_error = max(maximum_error, error)
                    assert optimized['score'] == expected, 'pruning changed exact pair maximum'
                check_witness(optimized, x, y, kind)
            assert (brute is None) == (reverse is None)
            if brute is not None:
                assert abs(brute - reverse) < 1e-12
            record[kind] = {'optimized': forward[kind]['score'], 'brute_force': brute,
                            'reverse_optimized': backward[kind]['score'], 'reverse_brute_force': reverse}
        results[left + '/' + right] = record
    output = {'cases': results, 'maximum_pruning_error': maximum_error,
              'comparisons': comparisons, 'winning_witnesses_reconstructed': True,
              'current_and_original_coordinates_verified': True,
              'equal_score_and_reversed_cases_included': True,
              'scope': 'exact pruning parity only; no perceptual or release qualification'}
    Path(__file__).with_name('path_pruning_validation.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({'comparisons': comparisons, 'maximum_pruning_error': maximum_error}))
    return output


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'path pruning validation failed: {exc}', file=sys.stderr)
        raise SystemExit(2)
