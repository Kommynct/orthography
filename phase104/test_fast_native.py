"""Exact cached/uncached parity over local, joint, topology and invalid states."""
import json
from pathlib import Path
import time

import numpy as np

from fast_native import FastNative, Native, T
from gate import assess


def fixtures(n):
    x = n.pack()
    rng = np.random.default_rng(104)
    states = [('baseline', x)]
    for identity in range(4):
        direction = np.zeros_like(x)
        for k, parameter in enumerate(n.params[:3]):
            block = direction[n.offset[k]:n.offset[k + 1]].reshape(parameter.shape)
            block[identity] = rng.choice([-1., 1.], size=block[identity].shape)
        direction /= np.linalg.norm(direction)
        states.append((f'local_{identity}', x + .45 * direction))
    direction = rng.choice([-1., 1.], size=x.shape)
    direction[n.offset[-2]:] = 0.
    direction /= np.linalg.norm(direction)
    states.append(('joint', x + .65 * direction))
    topology = x.copy()
    gates = topology[n.offset[-2]:].reshape(4, -1)
    for identity in range(4):
        gates[identity, np.flatnonzero(gates[identity] < 0)[0]] = 1.
    states.extend([('topology', topology), ('repeat_baseline', x.copy())])
    empty = x.copy()
    empty[n.offset[-2]:] = -1.
    states.append(('empty_native', empty))
    return states


def compare_results(expected, actual):
    assert (expected is None) == (actual is None), 'invalid-state mismatch'
    if expected is None:
        return 0
    count = 0
    for left, right in zip(expected, actual):
        assert tuple(left) == tuple(right), 'constraint ordering mismatch'
        assert left == right, 'residual value mismatch'
        assert np.array(list(left.values()), dtype=np.float64).tobytes() == np.array(list(right.values()), dtype=np.float64).tobytes(), 'residual bit mismatch'
        count += len(left)
    return count


def run():
    T.set_num_threads(1)
    baseline = Native(102)
    states = fixtures(baseline)
    start = time.perf_counter()
    expected = [baseline.eval(x) for _, x in states]
    baseline_seconds = time.perf_counter() - start
    fast = FastNative(102)
    start = time.perf_counter()
    actual = [fast.eval(x) for _, x in states]
    cached_seconds = time.perf_counter() - start
    count = sum(compare_results(a, b) for a, b in zip(expected, actual))
    assert all(expected[i] is not None for i in range(len(states) - 1))
    assert expected[-1] is None
    cache = fast.cache_info()
    tiny = FastNative(102, descriptor_capacity=4, pair_capacity=3,
                      context_capacity=1)
    eviction_cases = [0, 1, 5, 6, 0]
    for i in eviction_cases:
        count += compare_results(expected[i], tiny.eval(states[i][1]))
    assert tiny.cache_info()['descriptors']['misses'] > 4
    valid = fast.eval(states[0][1])
    exact, witnesses = assess(fast.last_raster, fast.p)
    assert valid[0] == exact and fast.last_witnesses == witnesses
    copy = fast.last_raster.copy()
    copy[1] = copy[0]
    rejected = []
    for evaluate in (lambda: assess(copy, fast.p), lambda: fast.assess_raster(copy)):
        try:
            evaluate()
        except ValueError:
            rejected.append(True)
        else:
            rejected.append(False)
    assert all(rejected), 'exact-copy rejection changed'
    class ObserverErrorProbe(FastNative):
        def assess_raster(self, a):
            raise ValueError('observer sentinel')
    try:
        ObserverErrorProbe(102).eval(states[0][1])
    except ValueError as exc:
        assert str(exc) == 'observer sentinel'
    else:
        raise AssertionError('observer failure was hidden as invalid geometry')
    output = {
        'scope': 'four synthetic identities; identical legacy and anchored policies',
        'cases': [name for name, _ in states],
        'eviction_cases': [states[i][0] for i in eviction_cases],
        'exact_residual_comparisons': count,
        'maximum_residual_error': 0.,
        'constraint_order_exact': True,
        'witnesses_exact': True,
        'invalid_empty_and_exact_copy_rejected': True,
        'observer_errors_propagate': True,
        'baseline_seconds': baseline_seconds,
        'cached_seconds': cached_seconds,
        'speedup': baseline_seconds / cached_seconds,
        'cache': cache,
        'eviction_cache': tiny.cache_info(),
        'release_qualified': False,
    }
    path = Path(__file__).with_name('fast_native_validation.json')
    path.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))
    return output


if __name__ == '__main__':
    import sys
    try:
        run()
    except Exception as exc:
        print(f'fast native validation failed: {exc}', file=sys.stderr)
        raise SystemExit(2)
