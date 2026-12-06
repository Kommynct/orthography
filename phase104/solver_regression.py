"""Focused regressions for native restoration masks, LP ties, and resume."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

from restore_joint import Restoration, ROOT, T, linear_step, live_blocks, measure
from fast_native import FastNative
from gate import compare, geometry_raster


def lp_checks():
    a = np.array([.1, .09])
    jacobian = np.array([[0.], [-1.]])
    step, detail = linear_step(a, jacobian, [0], .2)
    after = a + jacobian @ step
    assert detail['secondary_solved']
    assert measure(after)[0] <= .1 + 1e-8
    assert np.maximum(after, 0).sum() < .19 - 1e-8
    # Both blocks must contribute to reduce the worst of these independent rows.
    coupled, _ = linear_step(np.array([.3, .3]), -np.eye(2), [0, 1], .2)
    assert np.allclose(coupled, [.2, .2], atol=1e-8, rtol=0)
    assert linear_step(a, np.empty((2, 0)), [], .2) is None
    return {'plateau_step': step.tolist(), 'maximum': measure(after)[0],
            'positive_sum': float(np.maximum(after, 0).sum()),
            'two_block_step': coupled.tolist()}


def mask_checks():
    native = FastNative(102)
    x = native.pack()
    blocks = live_blocks(native, x)
    assert [int(mask.sum()) for mask in blocks] == [18] * 4
    def parity(point):
        masks = live_blocks(native, point)
        native.assign(point)
        original = geometry_raster(native.m.native()[0], native.m.cell)
        changed = point.copy()
        inactive = ~np.any(masks, axis=0)
        inactive[native.offset[-2]:] = False
        changed[inactive] += .001
        native.assign(changed)
        altered = geometry_raster(native.m.native()[0], native.m.cell)
        assert np.array_equal(original, altered)
        return masks
    parity(x)
    # Seed102 identity0 node2 has degree2. Exercise valid and projected axes.
    model = native.m
    native.assign(x)
    ij = model.ij.numpy()
    active = model.edge.detach().numpy()[0] >= 0
    node = 2
    xy = model.xy.detach().numpy()[0]
    pos = 2.9 + (np.array(model.cell) - 5.8) / (1 + np.exp(-xy))
    neighbors = [b if a == node else a for a, b in ij[active] if node in (a, b)]
    assert len(neighbors) == 2
    rays = pos[neighbors] - pos[node]
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    output = {'initial_live_dimensions': [int(mask.sum()) for mask in blocks]}
    for label, axis, expected in [('valid', rays[0] - rays[1], True),
                                  ('fallback', rays[0] + rays[1], False)]:
        q = x.copy()
        q[native.offset[4] + node] = 1.
        q[native.offset[3] + node] = np.arctan2(axis[1], axis[0])
        masks = parity(q)
        assert bool(masks[0][native.offset[3] + node]) is expected
        for e, (a, b) in enumerate(ij):
            if active[e] and node in (a, b):
                endpoint = int(b == node)
                assert not masks[0][native.offset[2] + 2 * e + endpoint]
        output[label + '_live_angle'] = expected
        output[label + '_excluded_parameter_raster_parity'] = True
    return output


def resume_checks():
    with tempfile.TemporaryDirectory(prefix='solver-regression-', dir=Path(__file__).parent) as temp:
        root = Path(temp)
        config = {'seed': 404, 'directions': 1, 'radius': .7}
        whole = Restoration(root / 'whole', **config)
        whole.initialize(ROOT / 'phase103/native_checkpoint.npz')
        whole.iterate()
        assert np.array_equal(whole.native.pack(), whole.x)
        first = whole.x.copy()
        whole.iterate()
        assert np.array_equal(whole.native.pack(), whole.x)
        split = Restoration(root / 'split', **config)
        split.initialize(ROOT / 'phase103/native_checkpoint.npz')
        split.iterate()
        assert np.array_equal(split.native.pack(), split.x)
        assert np.array_equal(first, split.x)
        resumed = Restoration(root / 'resumed', seed=999, directions=2, radius=1.9)
        resumed.resume(split.dest / 'native_checkpoint.npz')
        resumed.iterate()
        assert np.array_equal(resumed.native.pack(), resumed.x)
        shutil.copyfile(resumed.dest / 'native_checkpoint.npz',
                        Path(__file__).with_name('solver_regression_resume_checkpoint.npz'))
        assert np.array_equal(whole.x, resumed.x), 'parameters differ after resume'
        assert whole.current == resumed.current, 'residual dictionaries differ after resume'
        assert whole.rng.bit_generator.state == resumed.rng.bit_generator.state, 'RNG differs after resume'
        assert whole.radius == resumed.radius and whole.config == resumed.config, 'radius/config differs after resume'
        assert json.dumps(whole.history, sort_keys=True) == json.dumps(resumed.history, sort_keys=True), 'numeric history differs after resume'
        assert whole.native.count == resumed.native.count, 'algorithm evaluation count differs after resume'
        assert whole.committed == resumed.committed, 'retained commit differs after resume'
        if whole.committed is not None:
            assert np.array_equal(whole.committed_x, resumed.committed_x)
        expected_verifications = 2 + int(split.committed is not None)
        assert resumed.verification_evaluations == whole.verification_evaluations + expected_verifications
        return {'rounds': 2, 'directions_per_identity': 1,
                'identical_parameters': True, 'identical_legacy_and_anchored_residuals': True,
                'identical_rng_radius_config_history_and_algorithm_evaluation_count': True,
                'identical_retained_commit': True, 'model_parameters_match_accepted_state': True,
                'native_evaluations_per_trajectory': whole.native.count,
                'extra_resume_verification_evaluations': resumed.verification_evaluations,
                'maximum_residual': measure(whole.vector(whole.current))[0]}


def checkpoint_checks():
    with tempfile.TemporaryDirectory(prefix='checkpoint-regression-', dir=Path(__file__).parent) as temp:
        root = Path(temp)
        solver = Restoration(root / 'source')
        solver.initialize(ROOT / 'phase104/native/native_checkpoint.npz')
        assert not compare(solver.initial[0], solver.current[0])['accepted']
        solver.load_eligible(ROOT / 'phase104/native/eligible_checkpoint.npz')
        committed = solver.committed_x.copy()
        retained_maximum = measure(solver.vector(solver.committed))[0]
        working_maximum = measure(solver.vector(solver.current))[0]
        assert working_maximum < retained_maximum
        solver.retain_eligible()
        assert np.array_equal(solver.committed_x, committed)
        solver.save()
        resumed = Restoration(root / 'retained')
        resumed.resume(solver.dest / 'native_checkpoint.npz')
        assert np.array_equal(resumed.committed_x, committed)
        assert resumed.committed == solver.committed
        assert not compare(resumed.initial[0], resumed.current[0])['accepted']
        assert compare(resumed.initial[0], resumed.committed[0])['accepted']
        assert np.array_equal(resumed.native.pack(), resumed.x)
        with np.load(solver.dest / 'native_checkpoint.npz', allow_pickle=False) as source:
            arrays = {key: source[key].copy() for key in source.files}
        metadata = json.loads(str(arrays['metadata']))
        cases = []
        for field in ('parameters', 'start', 'imported', 'committed_parameters'):
            cases.append((field + '_shape', field, np.r_[arrays[field], 0.], None))
            value = arrays[field].copy()
            value[0] = np.nan
            cases.append((field + '_nan', field, value, None))
        for field in ('policy', 'source', 'packages', 'python'):
            modified = json.loads(json.dumps(metadata))
            item = modified['fingerprint'][field]
            if isinstance(item, dict):
                item[next(iter(item))] = 'corrupted'
            else:
                modified['fingerprint'][field] = 'corrupted'
            cases.append(('fingerprint_' + field, 'metadata', np.array(json.dumps(modified)), 0))
        rejected = []
        for name, field, value, expected_count in cases:
            contents = dict(arrays)
            contents[field] = value
            point = root / (name + '.npz')
            np.savez_compressed(point, **contents)
            target = root / name
            reader = Restoration(target)
            try:
                reader.resume(point)
            except ValueError as error:
                assert str(error)
                assert not list(target.iterdir())
                if expected_count is not None:
                    assert reader.native.count == expected_count
                rejected.append({'case': name, 'message': str(error),
                                 'native_evaluations_before_rejection': reader.native.count})
            else:
                raise AssertionError('malformed checkpoint accepted: ' + name)
        return {'retained_eligible_maximum': retained_maximum,
                'ineligible_working_maximum': working_maximum,
                'earlier_eligible_state_preserved_after_lower_maximum_regression_and_resume': True,
                'resume_checks_current_and_committed_native_geometry': resumed.verification_evaluations,
                'model_parameters_match_working_state_after_resume': True,
                'rejected_malformed_checkpoints': rejected,
                'scope': 'Array shapes/finiteness and fingerprints; scalar metadata guards are separate.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--native-resume', action='store_true')
    args = parser.parse_args()
    T.set_num_threads(1)
    result = {'lp': lp_checks(), 'masks': mask_checks()}
    if args.native_resume:
        result['resume'] = resume_checks()
        result['checkpoints'] = checkpoint_checks()
    path = Path(__file__).with_suffix('.json')
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        detail = str(error) or type(error).__name__
        print('solver regression: ' + detail.replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
