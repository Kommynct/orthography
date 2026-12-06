"""Coordinate-bearing original medial support; similarities remain diagnostics."""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import shortest_path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase97'))
import latent

SCALES = (0., .6, 1.2, 2.5)
TRI = np.triu_indices(11, 1)


def _graph(mask):
    points, weights, degree = latent.graph(mask)
    labels, count = label(mask, np.ones((3, 3), int))
    u, v = np.where(np.triu(weights, 1) > 0)
    edges = np.stack([u, v], 1)
    lengths = weights[u, v]
    distances, predecessors = shortest_path(weights, directed=False, return_predecessors=True)
    radii = distance_transform_edt(mask)
    return {'points': points, 'weights': weights, 'degree': degree,
            'labels': labels, 'components': count, 'edges': edges, 'lengths': lengths,
            'total': float(lengths.sum()), 'distances': distances, 'predecessors': predecessors,
            'node_components': labels[tuple(points.T)] if len(points) else np.empty(0, int),
            'radii': radii[tuple(points.T)] if len(points) else np.empty(0),
            'edge_index': {tuple(e): i for i, e in enumerate(edges)}}


def _route(graph, start, end):
    if not np.isfinite(graph['distances'][start, end]):
        return None
    result = [int(end)]
    while result[-1] != start:
        k = int(graph['predecessors'][start, result[-1]])
        if k < 0 or len(result) > len(graph['points']):
            return None
        result.append(k)
    return result[::-1]


def _segment_distance(points, left, right):
    delta = right - left
    fraction = np.clip((points - left) @ delta / (delta @ delta), 0., 1.)
    return np.linalg.norm(points - left - fraction[:, None] * delta, axis=1)


def _registration(base, current):
    b, c = base['labels'], current['labels']
    overlap = np.zeros((base['components'] + 1, current['components'] + 1), int)
    np.add.at(overlap, (b.ravel(), c.ravel()), 1)
    relation = overlap[1:, 1:] > 0
    mapping = np.full(len(current['points']), -1, int)
    separation = np.full(len(mapping), np.inf)
    components = []
    for j in range(current['components']):
        parents = np.flatnonzero(relation[:, j])
        state = 'born' if not len(parents) else 'merged' if len(parents) > 1 else 'one_to_one'
        if len(parents) == 1 and relation[parents[0]].sum() != 1:
            state = 'split_ambiguous'
        item = {'current_component': j + 1, 'original_components': (parents + 1).tolist(), 'state': state}
        components.append(item)
        if state != 'one_to_one':
            continue
        source = np.flatnonzero(base['node_components'] == parents[0] + 1)
        observed = np.flatnonzero(current['node_components'] == j + 1)
        if not len(source) or not len(observed):
            item['state'] = 'no_medial_support'
            continue
        distance = cdist(current['points'][observed], base['points'][source])
        eligible = distance <= base['radii'][source][None, :]
        largest = float(distance[eligible].max(initial=0.))
        # Unmatched dummies prevent forced distant matches. Their cost makes
        # assignment maximize eligible cardinality before geometric fit.
        unmatched = (len(observed) + 1) * (largest + 1.)
        cost = np.c_[np.where(eligible, distance, 2 * unmatched),
                     np.full((len(observed), len(observed)), unmatched)]
        rows, columns = linear_sum_assignment(cost)
        for row, column in zip(rows, columns):
            if column < len(source) and eligible[row, column]:
                mapping[observed[row]] = source[column]
                separation[observed[row]] = distance[row, column]
        item['assigned_nodes'] = int((mapping[observed] >= 0).sum())
        item['unmatched_nodes'] = int((mapping[observed] < 0).sum())
    edges = []
    usage = np.zeros(len(base['edges']), int)
    for u, v in current['edges']:
        source = [int(mapping[u]), int(mapping[v])]
        record = {'current_edge': [int(u), int(v)], 'original_nodes': source,
                  'state': 'unregistered', 'reason': 'unmatched_node', 'original_edges': []}
        if min(source) >= 0:
            route = _route(base, *source)
            if route is None:
                record['reason'] = 'disconnected_source'
            else:
                deviation = _segment_distance(base['points'][route], current['points'][u], current['points'][v])
                radii = base['radii'][route]
                record['route_deviation_pixels'] = float(deviation.max(initial=0.))
                record['node_displacement_pixels'] = [float(separation[u]), float(separation[v])]
                if np.any(deviation > radii + 1e-12):
                    record['reason'] = 'unsupported_shortcut'
                else:
                    ids = [base['edge_index'][tuple(sorted((a, b)))] for a, b in zip(route[:-1], route[1:])]
                    record.update(state='registered', reason=None, original_route=route, original_edges=ids)
                    usage[ids] += 1
        edges.append(record)
    for record in edges:
        if record['state'] == 'registered' and np.any(usage[record['original_edges']] > 1):
            record.update(state='unregistered', reason='source_edge_reused')
    retained = {i for edge in edges if edge['state'] == 'registered' for i in edge['original_edges']}
    return {'node_mapping': mapping, 'components': components, 'edges': edges,
            'unregistered_original_edges': sorted(set(range(len(base['edges']))) - retained),
            'lost_original_components': (np.flatnonzero(~relation.any(1)) + 1).tolist()}


def _signature(points, length):
    differences = np.diff(points, axis=0)
    vector = points[-1] - points[0]
    if (vector != 0).any() and np.all(differences[:, 0] * vector[1] == differences[:, 1] * vector[0]):
        samples = np.linspace(0., 1., 11)
        signature = abs(samples[:, None] - samples[None, :])[TRI]
        return np.stack([signature, signature])
    distance = np.r_[0., np.cumsum(np.linalg.norm(differences, axis=1))]
    samples = np.stack([np.interp(np.linspace(0., length, 11), distance, points[:, k]) for k in range(2)], 1)
    matrix = cdist(samples, samples) / length
    return np.stack([matrix[TRI], matrix[::-1, ::-1][TRI]])


def _paths(base, current, registration):
    records = []
    for i in range(len(current['points'])):
        for j in range(i + 1, len(current['points'])):
            length = current['distances'][i, j]
            if not np.isfinite(length) or length <= 0:
                continue
            nodes = _route(current, i, j)
            edge_ids = [current['edge_index'][tuple(sorted((u, v)))] for u, v in zip(nodes[:-1], nodes[1:])]
            mapped = [registration['edges'][k] for k in edge_ids]
            registered = all(e['state'] == 'registered' for e in mapped)
            original_edges, walk = set(), []
            if registered:
                for u, v, e in zip(nodes[:-1], nodes[1:], mapped):
                    route = e['original_route']
                    if u > v:
                        route = route[::-1]
                    walk.extend(route if not walk else route[1:])
                    original_edges.update(e['original_edges'])
                registered = len(walk) == len(set(walk))
            source_length = float(base['lengths'][sorted(original_edges)].sum()) if registered else None
            support = min(source_length, length) if registered else None
            state = 'retained_original_fragment' if registered else 'unregistered_observation'
            records.append({'id': len(records), 'state': state, 'nodes': nodes,
                            'current_edges': edge_ids, 'original_nodes': walk if registered else [],
                            'original_edges': sorted(original_edges) if registered else [],
                            'current_length': float(length / 2),
                            'matched_original_length': None if source_length is None else source_length / 2,
                            'supported_length': None if support is None else support / 2,
                            'original_mass': None if support is None or base['total'] <= 0 else support / base['total'],
                            'observed_mass': float(length / current['total']),
                            'signature': _signature(current['points'][nodes], length),
                            'original_component': int(base['node_components'][walk[0]]) if registered else None,
                            'current_component': int(current['node_components'][i])})
    return records


def _frontier(paths, field):
    best = {}
    for path in paths:
        mass = path[field]
        if mass is None:
            continue
        signatures = path['signature']
        key = min(signatures[0].tobytes(), signatures[1].tobytes())
        if key not in best or mass > best[key][field]:
            best[key] = path
    return list(best.values())


def describe(a):
    a = np.asarray(a, dtype=float)
    if a.ndim != 2 or not np.isfinite(a).all() or a.min() < 0 or a.max() > 1.000001:
        raise ValueError('invalid coverage raster')
    a = np.pad(a, 12)
    base, views = None, []
    for sigma in SCALES:
        coverage = gaussian_filter(a, 2 * sigma)
        current = _graph(coverage > .5)
        if base is None:
            base = current
        registration = _registration(base, current)
        paths = _paths(base, current, registration)
        retained = _frontier(paths, 'original_mass')
        state = ('retained_fragments' if retained else 'born_path_observation' if paths and base['total'] == 0
                 else 'unregistered_paths' if paths else 'lost_path_observation' if base['total'] > 0 else 'absent_path')
        views.append({'scale': sigma, 'points': current['points'], 'edges': current['edges'],
                      'current_total_length': current['total'] / 2, 'registration': registration,
                      'paths': paths, 'retained': retained,
                      'observed': _frontier(paths, 'observed_mass'),
                      'state': state,
                      'peak': float(coverage.max())})
    return {'original_total_length': base['total'] / 2, 'original_points': base['points'],
            'original_edges': base['edges'], 'views': views,
            'coordinate_system': {'order': 'y,x', 'samples_per_cell_unit': 2, 'padding_pixels': 12},
            'state': 'original_paths' if base['total'] > 0 else 'no_original_path'}


def _witness(a, b, scale, kernel, score):
    fields = ('id', 'state', 'current_length', 'matched_original_length', 'supported_length',
              'original_mass', 'observed_mass', 'original_component', 'current_component',
              'nodes', 'original_nodes', 'original_edges')
    return {'scale': scale, 'kernel': float(kernel), 'score': float(score),
            'left': {key: a[key] for key in fields}, 'right': {key: b[key] for key in fields}}


def pair(a, b):
    result = {}
    for kind, field in [('retained', 'original_mass'), ('observed', 'observed_mass')]:
        best, witness = None, None
        for x, y in zip(a['views'], b['views']):
            left = sorted(x[kind], key=lambda p: -p[field])
            right = sorted(y[kind], key=lambda p: -p[field])
            if not left or not right:
                continue
            q = np.array([v['signature'] for v in right])
            mass = np.array([v[field] for v in right])
            for path in left:
                upper = np.sqrt(np.minimum(path[field], mass))
                if best is not None and upper.max() <= best:
                    break
                indices = np.arange(len(right)) if best is None else np.flatnonzero(upper > best)
                distances = cdist(path['signature'][:1], q[indices].reshape(-1, 55)).reshape(-1, 2).min(1) / np.sqrt(55)
                kernels = np.exp(-.5 * (distances / .055) ** 2)
                scores = kernels * upper[indices]
                k = int(scores.argmax())
                if best is None or scores[k] > best:
                    best = float(scores[k])
                    other = right[indices[k]]
                    witness = _witness(path, other, x['scale'], kernels[k], best)
                    for side, description, view, item in [('left', a, x, path), ('right', b, y, other)]:
                        witness[side]['current_coordinates'] = ((view['points'][item['nodes']] - 12) / 2).tolist()
                        witness[side]['original_coordinates'] = ((description['original_points'][item['original_nodes']] - 12) / 2).tolist()
                    witness['coordinate_units'] = 'physical cell units, y,x'
        result[kind] = {'score': best, 'available': best is not None, 'witness': witness}
    return result
