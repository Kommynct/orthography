"""Independent provenance and family-witness fixtures, never production glyphs."""
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import binary_fill_holes, gaussian_filter, label
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'phase102'), str(ROOT / 'phase100')]
import path_witness as W
import family


def fixtures():
    y, x = np.mgrid[:80, :80]
    result = {}
    a = np.zeros((80, 80))
    a[30:34, 15:65] = 1.
    a[35:39, 15:65] = 1.
    result['parallel_merge'] = a
    a = np.zeros((80, 80))
    a[35:42, 10:38] = 1.
    a[35:42, 40:68] = 1.
    result['collinear_bridge'] = a
    for name, radius, spacing in [('dots_8', 3.2, 8), ('dots_6', 4.2, 10)]:
        a = np.zeros((80, 80), bool)
        for center in range(12, 69, spacing):
            a |= (x - center) ** 2 + (y - 40) ** 2 <= radius ** 2
        result[name] = a.astype(float)
    a = ((x - 40) ** 2 + (y - 40) ** 2 <= 14 ** 2).astype(float)
    result['solid_disk'] = a
    a = np.zeros((80, 80))
    a[35:42, 10:70] = 1.
    result['stable_bar'] = a
    a = np.zeros((80, 80))
    a[20:27, 20:65] = 1.
    a[20:65, 58:65] = 1.
    result['stable_bend'] = a
    radius = np.hypot(x - 40, y - 40)
    a = (radius >= 13) & (radius <= 19)
    a &= ~((x >= 40) & (y == 40))
    result['connected_shortcut'] = a.astype(float)
    a = result['parallel_merge'].copy()
    a[30:39, 15:19] = 1.
    result['within_component_merge'] = a
    return result


def observation(a):
    a = np.pad(a, 12)
    original, original_graph, _ = W.latent.graph(a > .5)
    records = []
    for sigma in W.SCALES:
        mask = gaussian_filter(a, 2 * sigma) > .5
        points, graph, _ = W.latent.graph(mask)
        features, mass = W.latent.path_features(mask)
        records.append({
            'sigma': sigma,
            'components': int(label(mask, np.ones((3, 3)))[1]),
            'holes': int(label(binary_fill_holes(mask) & ~mask)[1]),
            'medial_nodes': len(points),
            'medial_length': float(graph.sum() / 2),
            'path_features': len(features),
            'maximum_surviving_path_mass': float(mass.max()) if len(mass) else 0.,
            'original_medial_nodes_still_in_ink': float(mask[original[:, 0], original[:, 1]].mean()) if len(original) else None,
        })
    return {'original_length': float(original_graph.sum() / 2), 'views': records}


def signature(polyline):
    p = np.asarray(polyline, float)
    distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    sampled = np.stack([np.interp(np.linspace(0, distance[-1], 11), distance, p[:, k])
                        for k in range(2)], axis=1)
    return (cdist(sampled, sampled) / distance[-1])[np.triu_indices(11, 1)].astype(np.float32)


def incompatible_family():
    features = np.array([
        signature([(0, 0), (1, 0)]),
        signature([(0, 0), (.5, 0), (.5, .5)]),
        signature([(0, 0), (1 / 3, 0), (1 / 3, 1 / 3), (0, 1 / 3)]),
    ])
    memberships = [(0, 1), (0, 2), (1, 2)]
    empty = (np.empty((0, 55), np.float32), np.empty(0), np.empty(0), 0., 0.)
    descriptors = []
    for ids in memberships:
        weights = np.full(2, .5, dtype=np.float32)
        descriptors.append([(features[list(ids)], weights, weights, 2., 1.), empty, empty, empty])
    scores = np.zeros((3, 3))
    witnesses = {}
    for i, j in itertools.combinations(range(3), 2):
        score, witness = W.pair(descriptors[i], descriptors[j])
        scores[i, j] = scores[j, i] = score[1]
        p, q = witness[0]['path_indices']
        witnesses[f'{i}/{j}'] = {'local_indices': [p, q],
                                 'geometric_path_types': [memberships[i][p], memberships[j][q]]}
    kernel = np.exp(-.5 * (cdist(features, features) / np.sqrt(55) / .055) ** 2)
    alternatives = []
    for chosen in itertools.product(*memberships):
        values = [kernel[chosen[i], chosen[j]] * np.sqrt(np.float32(.5))
                  for i, j in itertools.combinations(range(3), 2)]
        alternatives.append((float(np.mean(values)), float(min(values)), chosen))
    best_mean = max(alternatives)
    best_minimum = max(value[1] for value in alternatives)
    value, ids = family.scan(scores, (3,))[3]
    assert np.allclose(scores[np.triu_indices(3, 1)], np.sqrt(.5))
    assert len({tuple(w['geometric_path_types']) for w in witnesses.values()}) == 3
    assert value > best_mean[0] > best_minimum
    return {
        'scope': 'constructive geometric-descriptor fixture, not a historical alphabet finding',
        'geometric_path_types': ['straight', 'right_angle', 'three_sided_return'],
        'memberships': memberships,
        'pair_scores': scores.tolist(),
        'pair_witnesses': witnesses,
        'pair_kernel': kernel.tolist(),
        'mean_of_independent_pair_maxima': value,
        'best_mean_with_one_path_per_identity': best_mean[0],
        'best_minimum_with_one_path_per_identity': best_minimum,
        'meaning': 'Dense pair-confusability is present; one shared path for the whole group is not established. Existing family constraints remain unchanged.',
    }


def run():
    cases = fixtures()
    observed = {name: observation(a) for name, a in cases.items()}
    p = observed['parallel_merge']['views']
    assert p[0]['components'] == 2 and p[1]['components'] == 1
    assert p[1]['original_medial_nodes_still_in_ink'] == 1.
    c = observed['collinear_bridge']['views']
    assert c[0]['components'] == 2 and c[2]['components'] == 1
    assert c[2]['original_medial_nodes_still_in_ink'] == 1.
    a, b = W.describe(cases['dots_8']), W.describe(cases['dots_6'])
    scores, witnesses = W.pair(a, b)
    assert a[0][3] == b[0][3] == 0.
    assert not len(a[0][0]) and not len(b[0][0])
    assert scores[1] > .999999
    assert observed['connected_shortcut']['views'][0]['holes'] == 0
    assert any(v['holes'] > 0 for v in observed['connected_shortcut']['views'][1:])
    result = {
        'fixtures': observed,
        'zero_original_length_pair': {'scores': scores.tolist(), 'witnesses': witnesses,
                                      'original_lengths': [a[0][3], b[0][3]],
                                      'meaning': 'Blur-born path risk is real optical evidence, but original-path support is zero; scalar length anchoring incorrectly calls its mass original.'},
        'family_witness_incompatibility': incompatible_family(),
        'release_qualified': False,
    }
    destination = Path(__file__).parent
    (destination / 'path_counterexamples.json').write_text(json.dumps(result, indent=2) + '\n')
    np.savez_compressed(destination / 'path_counterexample_rasters.npz', **cases)
    print(json.dumps({'cases': len(cases), 'zero_original_mass_anchored_score': scores[1],
                      'family_independent': result['family_witness_incompatibility']['mean_of_independent_pair_maxima'],
                      'family_joint_one_path': result['family_witness_incompatibility']['best_mean_with_one_path_per_identity']}))
    return result


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'path counterexample audit failed: {exc}', file=sys.stderr)
        raise SystemExit(2)
