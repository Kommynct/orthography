"""Independent conservation, witness and provenance checks for registered paths."""
import json
from pathlib import Path
import sys

import numpy as np

from path_counterexamples import fixtures
import registered_paths as P


def validate_description(description):
    original = description['original_points']
    edges = description['original_edges']
    lengths = np.linalg.norm(original[edges[:, 0]] - original[edges[:, 1]], axis=1) / 2
    total = description['original_total_length']
    assert abs(lengths.sum() - total) < 1e-10
    checked = 0
    views = []
    for view in description['views']:
        mapping = view['registration']['node_mapping']
        assigned = mapping[mapping >= 0]
        assert len(assigned) == len(np.unique(assigned)), 'many-to-one node assignment'
        established_edges = []
        reasons = {}
        for record in view['registration']['edges']:
            if record['state'] == 'registered':
                established_edges.extend(record['original_edges'])
            else:
                reasons[record['reason']] = reasons.get(record['reason'], 0) + 1
        assert len(established_edges) == len(set(established_edges)), 'source support counted twice'
        for path in view['paths']:
            if path['original_mass'] is None:
                assert path['state'] == 'unregistered_observation'
                continue
            checked += 1
            assert path['state'] == 'retained_original_fragment'
            assert 0 < path['original_mass'] <= 1 + 1e-12
            source = path['original_edges']
            assert len(source) == len(set(source))
            walk = path['original_nodes']
            assert len(walk) == len(set(walk)), 'source path is not simple'
            expected_edges = {tuple(sorted(pair)) for pair in zip(walk[:-1], walk[1:])}
            actual_edges = {tuple(edges[i]) for i in source}
            assert expected_edges == actual_edges, 'source walk and edge support disagree'
            assert abs(lengths[source].sum() - path['matched_original_length']) < 1e-10
            supported = path['supported_length']
            assert supported <= path['current_length'] + 1e-10
            assert supported <= path['matched_original_length'] + 1e-10
            assert abs(path['original_mass'] * total - supported) < 1e-10
            assert all(view['registration']['edges'][i]['state'] == 'registered'
                       for i in path['current_edges']), 'unsupported edge hidden inside retained path'
        views.append({
            'scale': view['scale'],
            'current_total_length': view['current_total_length'],
            'paths': len(view['paths']),
            'retained_frontier': len(view['retained']),
            'observed_frontier': len(view['observed']),
            'maximum_original_mass': max((p['original_mass'] for p in view['retained']), default=None),
            'component_states': [c['state'] for c in view['registration']['components']],
            'unregistered_edge_reasons': reasons,
        })
    return {'original_total_length': total, 'retained_paths_checked': checked, 'views': views}


def run():
    descriptions = {}
    summaries = {}
    for name, raster in fixtures().items():
        description = P.describe(raster)
        descriptions[name] = description
        summaries[name] = validate_description(description)
    for name in ('dots_8', 'dots_6', 'solid_disk'):
        assert descriptions[name]['original_total_length'] == 0.
        assert all(not view['retained'] for view in descriptions[name]['views'])
    for name, index in [('parallel_merge', 1), ('collinear_bridge', 2)]:
        view = descriptions[name]['views'][index]
        assert all(c['state'] == 'merged' for c in view['registration']['components'])
        assert not view['retained'] and view['observed']
    for name in ('stable_bar', 'stable_bend'):
        assert all(view['retained'] for view in descriptions[name]['views'][:3])
    closing = descriptions['connected_shortcut']['views'][1]
    bridge_edges = []
    for i, edge in enumerate(closing['edges']):
        points = closing['points'][edge]
        if points[:, 1].min() > 64 and points[:, 0].min() <= 52 <= points[:, 0].max():
            bridge_edges.append(i)
    assert bridge_edges, 'C-closure fixture did not contain closing bridge'
    assert all(closing['registration']['edges'][i]['state'] == 'unregistered'
               for i in bridge_edges), 'new closing bridge received original support'
    comparisons = [('dots_8', 'dots_6'), ('stable_bar', 'stable_bend'),
                   ('parallel_merge', 'stable_bar'), ('within_component_merge', 'stable_bar')]
    pairs = {}
    maximum_symmetry_error = 0.
    for left, right in comparisons:
        forward = P.pair(descriptions[left], descriptions[right])
        backward = P.pair(descriptions[right], descriptions[left])
        for kind in ('retained', 'observed'):
            a, b = forward[kind], backward[kind]
            assert a['available'] == b['available']
            if a['available']:
                error = abs(a['score'] - b['score'])
                maximum_symmetry_error = max(maximum_symmetry_error, error)
                assert error < 1e-12
                witness = a['witness']
                field = 'original_mass' if kind == 'retained' else 'observed_mass'
                reconstructed = witness['kernel'] * np.sqrt(min(witness['left'][field], witness['right'][field]))
                assert abs(reconstructed - a['score']) < 1e-12
        pairs[f'{left}/{right}'] = forward
    born = pairs['dots_8/dots_6']
    assert not born['retained']['available'] and born['retained']['score'] is None
    assert born['observed']['available'] and born['observed']['score'] > .999999
    result = {'fixtures': summaries, 'pair_results': pairs,
              'retained_paths_checked': sum(x['retained_paths_checked'] for x in summaries.values()),
              'maximum_pair_symmetry_error': maximum_symmetry_error,
              'closing_bridge_edges': bridge_edges,
              'closing_bridge_original_support_rejected': True,
              'merged_born_observations_retained_separately': True,
              'source_edges_and_nodes_unique_per_registered_mapping': True,
              'source_and_current_length_bounds_hold': True,
              'partial_unsupported_paths_never_labeled_retained': True,
              'release_qualified': False}
    destination = Path(__file__).with_name('path_registration_review.json')
    destination.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'fixtures': len(summaries), 'retained_paths_checked': result['retained_paths_checked'],
                      'maximum_pair_symmetry_error': maximum_symmetry_error,
                      'dots_retained': born['retained']['score'], 'dots_observed': born['observed']['score']}))
    return result


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'path registration review failed: {exc}', file=sys.stderr)
        raise SystemExit(2)
