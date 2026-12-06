"""Independent uncached replay and sampling-resolution check for the fixture."""
import json
from pathlib import Path
import sys

import numpy as np

from fast_native import ROOT, Native, T
from gate import assess, compare, geometry_raster
from policy_guard import require_effective_load_constraints


def run(path):
    native = Native(102)
    initial = native.eval(native.pack())
    with np.load(path, allow_pickle=False) as checkpoint:
        metadata = json.loads(str(checkpoint['metadata']))
        for value in (metadata['radius'], metadata['config']['initial_radius']):
            if not np.isfinite(value) or value <= 0:
                raise ValueError('invalid checkpoint trust radius')
        for field in ('round', 'evaluation_count', 'verification_evaluations'):
            if type(metadata[field]) is not int or metadata[field] < 0:
                raise ValueError('invalid checkpoint counter')
        parameters = checkpoint['parameters'].copy()
        if parameters.shape != native.pack().shape or not np.isfinite(parameters).all():
            raise ValueError('invalid checkpoint parameter array')
        current = native.eval(parameters)
        keys = tuple(checkpoint['keys'])
        assert current is not None and tuple(current[0]) == keys
        values = np.array([current[0][k] for k in keys])
        anchored = np.array([current[1][k] for k in keys])
        assert np.array_equal(values, checkpoint['current'])
        assert np.array_equal(anchored, checkpoint['current_anchored'])
        assert np.array_equal([initial[0][k] for k in keys], checkpoint['initial'])
        if metadata['has_committed']:
            committed = native.eval(checkpoint['committed_parameters'])
            assert committed is not None and compare(initial[0], committed[0])['accepted']
            assert np.array_equal([committed[0][k] for k in keys], checkpoint['committed'])
            assert np.array_equal([committed[1][k] for k in keys], checkpoint['committed_anchored'])
    native.assign(parameters)
    regular, programs = native.m.native(65)
    fine, _ = native.m.native(129)
    a = geometry_raster(regular, native.m.cell)
    b = geometry_raster(fine, native.m.cell)
    fine_residuals, _ = assess(b, native.p)
    coverage = np.mean(abs(a - b), axis=(1, 2))
    channels = ('whole_ink', 'whole_skeleton', 'shared_path', 'enclosing_core',
                'shared_enclosure_mass')
    load_bounds = []
    for name, cap, load_cap in zip(channels, native.p.pair_caps, native.p.load_caps):
        pair_bound = min(1., cap) ** 4
        load_bounds.append({'channel': name, 'maximum_given_pair_caps_four': 3 * pair_bound,
                            'fixture_load_cap_four': load_cap,
                            'maximum_given_pair_caps_36': 35 * pair_bound,
                            'fixture_load_cap_36': 36 * .9,
                            'redundant_given_pair_caps': 3 * pair_bound < load_cap})
    policy_error = None
    try:
        require_effective_load_constraints(native.p, native.m.n)
    except ValueError as error:
        policy_error = str(error)
    out = {
        'scope': 'four synthetic native identities; no alphabet or human validation',
        'uncached_legacy_and_anchored_replay_exact': True,
        'current_constraints': len(values), 'strict_commit': compare(initial[0], current[0]),
        'positive_residuals': {k: v for k, v in current[0].items() if v > 1e-8},
        'maximum_pair_residual': max(v for k, v in current[0].items() if k.startswith('pair/')),
        'maximum_optical_residual': max(v for k, v in current[0].items() if k.startswith('optical/')),
        'coordinate_change_from_empty_activation': np.linalg.norm(
            (parameters - Native(102).pack())[:native.sizes[0]].reshape(4, -1), axis=1).tolist(),
        'curve_sampling': {'regular_samples': 65, 'fine_samples': 129,
                           'mean_coverage_error_per_identity': coverage.tolist(),
                           'within_fixture_export_tolerance': bool((coverage <= native.p.export_tolerance).all()),
                           'fine_positive_residuals': {k: v for k, v in fine_residuals.items() if v > 1e-8},
                           'certified_cubic_export': False},
        'load_policy_audit': load_bounds,
        'load_policy_nonredundant': policy_error is None,
        'load_policy_error': policy_error,
        'production_policy_qualified': False,
        'release_qualified': False,
    }
    dest = Path(__file__).parent
    (dest / 'native_recheck.json').write_text(json.dumps(out, indent=2) + '\n')
    (dest / 'native_fixture_programs.json').write_text(json.dumps({
        'scope': 'four unlabeled regression identities, never production seeds',
        'cell': native.m.cell, 'programs': programs}, indent=2) + '\n')
    return out


if __name__ == '__main__':
    T.set_num_threads(1)
    try:
        result = run(Path(sys.argv[1]) if len(sys.argv) > 1 else
                     Path(__file__).parent / 'restored/native_checkpoint.npz')
        print(json.dumps(result, indent=2))
    except Exception as error:
        print('native validation: ' + str(error or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
