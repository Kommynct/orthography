"""Independent native-family witness audit for four-identity checkpoints."""
import argparse
from hashlib import sha256
from io import BytesIO
import itertools
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase102'))
from native_solver import Native, T
from gate import assess, compare, geometry_raster
import observer as O


def audit(checkpoint, dense=False):
    data = checkpoint.read_bytes()
    with np.load(BytesIO(data), allow_pickle=False) as saved:
        parameters = saved['parameters'].copy()
        keys = tuple(saved['keys'])
        expected = saved['current'].copy()
        initial = dict(zip(keys, saved['initial']))
        metadata = json.loads(str(saved['metadata']))
    native = Native(102)
    native.assign(parameters)
    results, rasters, geometries = {}, {}, {}
    for steps in ([65, 129] if dense else [65]):
        shapes, programs = native.m.native(steps=steps)
        raster = geometry_raster(shapes, native.m.cell)
        residuals, witnesses = assess(raster, native.p)
        assert tuple(residuals) == keys
        descriptors = [O.describe(glyph) for glyph in raster]
        scores, _ = O.matrices(descriptors)
        coherent_maxima = {}
        for index, scale in enumerate(O.SCALES):
            same_scale, observed = O.matrices([{'views': [d['views'][index]]} for d in descriptors])
            for c, channel in enumerate(O.CHANNELS):
                for size, cap in native.p.cluster_caps[c].items():
                    key = f'cluster/{channel}/{size}'
                    for identities in itertools.combinations(range(len(raster)), size):
                        pairs = tuple(itertools.combinations(identities, 2))
                        if not all(observed[c, i, j] for i, j in pairs):
                            continue
                        value = float(np.mean([same_scale[c, i, j] for i, j in pairs]))
                        if key not in coherent_maxima or value > coherent_maxima[key]['cohesion']:
                            coherent_maxima[key] = {'cohesion': value, 'scale': scale,
                                                   'identities': list(identities),
                                                   'cap': cap, 'residual': value / cap - 1}
        families = []
        for key, value in residuals.items():
            if not key.startswith('cluster/') or value <= 1e-8:
                continue
            _, channel, size = key.split('/')
            c = O.CHANNELS.index(channel)
            identities = tuple(witnesses[key])
            pairs = []
            for i, j in itertools.combinations(sorted(identities), 2):
                scale_scores = []
                for scale, left, right in zip(O.SCALES, descriptors[j]['views'], descriptors[i]['views']):
                    values, observed = O.pair({'views': [left]}, {'views': [right]})
                    scale_scores.append({'scale': scale, 'score': float(values[c]),
                                         'observed': bool(observed[c])})
                pairs.append({'identities': [int(i), int(j)],
                              'score': float(scores[c, i, j]),
                              'pair_residual': residuals[f'pair/{channel}/{i}/{j}'],
                              'by_scale': scale_scores})
            coherent = [{'scale': scale,
                         'cohesion': float(np.mean([pair['by_scale'][index]['score'] for pair in pairs])),
                         'all_pairs_observed': all(pair['by_scale'][index]['observed'] for pair in pairs)}
                        for index, scale in enumerate(O.SCALES)]
            observed = [row['cohesion'] for row in coherent if row['all_pairs_observed']]
            families.append({'constraint': key, 'residual': value,
                             'identities': list(map(int, identities)),
                             'cohesion': float(np.mean([pair['score'] for pair in pairs])),
                             'cap': native.p.cluster_caps[c][int(size)], 'pairs': pairs,
                             'single_scale_cohesion': coherent,
                             'maximum_observed_single_scale_cohesion': max(observed) if observed else None})
        values = np.array([residuals[key] for key in keys])
        results[str(steps)] = {'maximum_positive_residual': float(np.maximum(values, 0).max()),
                               'positive_constraints': {k: v for k, v in residuals.items() if v > 1e-8},
                               'feasible': bool((values <= 1e-8).all()),
                               'strict_commit': compare(initial, residuals),
                               'checkpoint_residual_max_error': float(np.max(np.abs(values - expected))),
                               'active_edges': [len(p['edges']) for p in programs],
                               'family_witnesses': families,
                               'exhaustive_observed_single_scale_families': coherent_maxima,
                               'residuals': residuals}
        rasters[steps], geometries[steps] = raster, shapes
    out = {'scope': 'four synthetic identities, unchanged experimental policy',
           'checkpoint': str(checkpoint), 'sha256': sha256(data).hexdigest(),
           'saved_round': metadata['round'], 'evaluations': results,
           'uncached': True, 'release_qualified': False}
    if dense:
        error = abs(rasters[65] - rasters[129])
        out['sampling_comparison'] = {
            'maximum_coverage_error': float(error.max()),
            'mean_coverage_error_per_identity': error.mean((1, 2)).tolist(),
            'changed_pixels_per_identity': (error > 0).sum((1, 2)).tolist(),
            'symmetric_difference_area': [a.symmetric_difference(b).area
                                          for a, b in zip(geometries[65], geometries[129])],
            'both_sample_counts_feasible': all(r['feasible'] for r in results.values())}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkpoint', type=Path, default=Path(__file__).parent / 'native/native_checkpoint.npz')
    parser.add_argument('--output', type=Path, default=Path(__file__).with_suffix('.json'))
    parser.add_argument('--dense', action='store_true')
    args = parser.parse_args()
    T.set_num_threads(1)
    result = audit(args.checkpoint, args.dense)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: {'maximum': v['maximum_positive_residual'], 'feasible': v['feasible'],
                         'families': v['family_witnesses']} for k, v in result['evaluations'].items()}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('native audit: ' + (str(error) or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
