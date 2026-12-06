"""Exact evaluation reuse for joint native restoration fixtures.

All constraints are recomputed over the full current batch. Cached geometry
descriptors and ordered pair evidence depend only on exact coverage bytes.
"""
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase102'))
from native_solver import Native, T, W
from gate import geometry_raster
import observer as O
import family as F
import context as C


def raster_key(a):
    a = np.asarray(a, dtype=np.float64, order='C')
    return a.shape, a.tobytes()


def raster_value(key):
    shape, data = key
    return np.frombuffer(data, dtype=np.float64).reshape(shape).copy()


def describe_both(a):
    if a.ndim != 2 or not np.isfinite(a).all() or a.min() < 0 or a.max() > 1.000001:
        raise ValueError('invalid coverage raster')
    views, anchored_views, base = [], [], None
    for scale in O.SCALES:
        z = O.gaussian_filter(np.pad(a, 12), 2 * scale)
        mask = z > .5
        points = O.sample_points(mask)
        skeleton = O.sample_points(O.skeletonize(mask)) if mask.any() else None
        paths = O.latent.path_features(mask)
        legacy_paths = paths if mask.any() else (np.empty((0, 55)), np.empty(0))
        levels = [O.loop_records(z > threshold) for threshold in O.LEVELS]
        views.append({'ink': float(z.max()), 'points': points,
                      'variants': O.variants(points), 'sk': skeleton,
                      'skvar': O.variants(skeleton), 'paths': legacy_paths,
                      'loops': levels})
        _, graph, _ = O.latent.graph(mask)
        total = graph.sum() / 2
        if base is None:
            base = total
        features, weights = paths
        anchored = weights * min(1., total / max(base, 1e-12))
        anchored_views.append((features, weights, anchored, float(total), float(z.max())))
    legacy = {'views': views,
              'counts': np.array([[len(x) for x in view['loops']] for view in views]),
              'peak': np.array([view['ink'] for view in views])}
    return legacy, anchored_views


def audit_bases(b):
    n = b[0].shape[1]
    center = []
    for z in b:
        c = b[0].copy()
        c[1] = z[1]
        center.append(c)
    result = {}
    for mode, states in [('global', b), ('center', center)]:
        out = np.full((n, n), np.inf)
        wit = np.full((n, n, 4), -1, int)
        self_grams = [C.gram(z, z) for z in states]
        for i in range(len(states)):
            for j in range(i, len(states)):
                d, w = C.distances(states[i], states[j], grams=(C.gram(states[i], states[j]), self_grams[i], self_grams[j]))
                m = d < out
                wit[m] = np.concatenate([w, np.broadcast_to([i, j], (n, n, 2))], axis=-1)[m]
                out = np.minimum(out, d)
                m = d.T < out
                wit[m] = np.concatenate([w.transpose(1, 0, 2), np.broadcast_to([j, i], (n, n, 2))], axis=-1)[m]
                out = np.minimum(out, d.T)
        np.fill_diagonal(out, np.inf)
        result[mode] = (out, wit)
    return result


class FastNative(Native):
    def __init__(self, seed, descriptor_capacity=256, pair_capacity=2048,
                 context_capacity=4, basis_capacity=64):
        super().__init__(seed)

        @lru_cache(maxsize=descriptor_capacity)
        def descriptors(key):
            return describe_both(raster_value(key))

        @lru_cache(maxsize=pair_capacity)
        def legacy_pair(left, right):
            return O.pair(descriptors(left)[0], descriptors(right)[0])

        @lru_cache(maxsize=pair_capacity)
        def anchored_pair(left, right):
            return float(W.pair(descriptors(left)[1], descriptors(right)[1])[0][1])

        @lru_cache(maxsize=basis_capacity)
        def basis(key, sigma):
            return [z[:, :1].copy() for z in C.basis(raster_value(key)[None], sigma)]

        @lru_cache(maxsize=context_capacity)
        def context(key, sigma):
            parts = [basis(raster_key(z), sigma) for z in raster_value(key)]
            blank = np.zeros_like(parts[0][0])
            assembled = [np.concatenate([part[j] for part in parts] + [blank], axis=1)
                         for j in range(len(parts[0]))]
            return audit_bases(assembled)

        self._descriptors = descriptors
        self._legacy_pair = legacy_pair
        self._anchored_pair = anchored_pair
        self._basis = basis
        self._context = context
        self.last_witnesses = None
        self.last_raster = None

    def cache_info(self):
        return {name: getattr(self, '_' + name).cache_info()._asdict()
                for name in ('descriptors', 'legacy_pair', 'anchored_pair', 'basis', 'context')}

    def clear_cache(self):
        for name in ('descriptors', 'legacy_pair', 'anchored_pair', 'basis', 'context'):
            getattr(self, '_' + name).cache_clear()

    def assess_raster(self, a):
        a = np.asarray(a, dtype=float)
        n = len(a)
        I, J = np.triu_indices(n, 1)
        keys = [raster_key(z) for z in a]
        if len(set(keys)) < n or not np.isfinite(a).all():
            raise ValueError('exact copy or invalid raster')
        features = [self._descriptors(key)[0] for key in keys]
        scores = np.zeros((len(O.CHANNELS), n, n))
        available = np.zeros_like(scores, dtype=bool)
        for i in range(n):
            for j in range(i):
                v, ok = self._legacy_pair(keys[i], keys[j])
                scores[:, i, j] = scores[:, j, i] = v
                available[:, i, j] = available[:, j, i] = ok
        if not available[0, I, J].all():
            raise ValueError('missing whole-shape evidence')
        residuals, witnesses = {}, {}
        for c, name in enumerate(O.CHANNELS):
            for i, j in zip(I, J):
                residuals[f'pair/{name}/{i}/{j}'] = float(scores[c, i, j] / self.p.pair_caps[c] - 1)
            for i in range(n):
                residuals[f'load/{name}/{i}'] = float((scores[c, i] ** 4).sum() / self.p.load_caps[c] - 1)
            for k, (v, ids) in F.scan(scores[c], tuple(self.p.cluster_caps[c])).items():
                key = f'cluster/{name}/{k}'
                residuals[key] = v / self.p.cluster_caps[c][k] - 1
                witnesses[key] = ids
        for i, feature in enumerate(features):
            for j, (peak, floor) in enumerate(zip(feature['peak'], self.p.peak_floors)):
                residuals[f'visibility/{i}/{j}'] = float(1 - peak / floor)
            residuals[f'area/{i}'] = float(1 - a[i].sum() / 4 / self.p.area_floor)
        raw = a.reshape(n, a.shape[1] // 2, 2, a.shape[2] // 2, 2).mean((2, 4))
        key = raster_key(raw)
        for sigma in (1.2, 2.5):
            for mode, (distances, witness) in self._context(key, sigma).items():
                pair_floor, blank_floor = self.p.optical_floors[sigma, mode]
                for i, j in zip(I, J):
                    name = f'optical/{sigma}/{mode}/{i}/{j}'
                    residuals[name] = float(1 - distances[i, j] / pair_floor)
                    witnesses[name] = witness[i, j].tolist()
                for i in range(n):
                    name = f'blank/{sigma}/{mode}/{i}'
                    residuals[name] = float(1 - distances[i, n] / blank_floor)
                    witnesses[name] = witness[i, n].tolist()
        anchored = residuals.copy()
        c = 2
        s = np.zeros((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                s[i, j] = s[j, i] = self._anchored_pair(keys[i], keys[j])
                anchored[f'pair/shared_path/{i}/{j}'] = s[i, j] / self.p.pair_caps[c] - 1
        for i in range(n):
            anchored[f'load/shared_path/{i}'] = (s[i] ** 4).sum() / self.p.load_caps[c] - 1
        for k, (v, ids) in F.scan(s, tuple(self.p.cluster_caps[c])).items():
            anchored[f'cluster/shared_path/{k}'] = v / self.p.cluster_caps[c][k] - 1
        self.last_witnesses = witnesses
        self.last_raster = a
        return residuals, anchored

    def eval(self, x):
        self.assign(x)
        self.count += 1
        self.last_witnesses = None
        self.last_raster = None
        try:
            shapes, _ = self.m.native()
            raster = geometry_raster(shapes, self.m.cell)
        except ValueError:
            return None
        return self.assess_raster(raster)
