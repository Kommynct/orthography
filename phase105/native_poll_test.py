"""Native direct-poll checkpoint and dense-basis regressions."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

from native_poll import NativePoll, ROOT, T, live_blocks


def run():
    T.set_num_threads(1)
    with tempfile.TemporaryDirectory(prefix='native-poll-test-', dir=Path(__file__).parent) as directory:
        root = Path(directory)
        whole = NativePoll(root / 'whole', seed=505, step=.05, batch=1)
        whole.initialize(ROOT / 'phase105/native/native_checkpoint.npz')
        whole.poll()
        midpoint = root / 'midpoint.npz'
        shutil.copyfile(whole.dest / 'native_checkpoint.npz', midpoint)
        whole.poll()
        resumed = NativePoll(root / 'resumed', seed=999, step=.3, batch=2)
        resumed.resume(midpoint)
        resumed.poll()
        assert np.array_equal(whole.x, resumed.x), 'resumed parameters differ'
        assert whole.current == resumed.current, 'resumed residuals differ'
        assert whole.committed == resumed.committed, 'retained states differ'
        assert whole.config == resumed.config, 'basis/cursor/configuration differs'
        assert whole.rng.bit_generator.state == resumed.rng.bit_generator.state, 'RNG state differs'
        assert whole.radius == resumed.radius, 'adaptive step differs'
        assert whole.native.count == resumed.native.count, 'algorithm evaluation counts differ'
        assert json.dumps(whole.history, sort_keys=True) == json.dumps(resumed.history, sort_keys=True), 'trial history differs'
        assert np.array_equal(resumed.native.pack(), resumed.x), 'model holds rejected trial'
        basis = np.array(resumed.state['basis'])
        indices = np.array(resumed.state['indices'])
        assert np.allclose(basis @ basis.T, np.eye(len(basis)), atol=1e-10, rtol=0), 'basis is not orthogonal'
        blocks = live_blocks(resumed.native, resumed.x)
        assert set(indices) == set(np.flatnonzero(np.any(blocks, axis=0))), 'basis includes inactive coordinates'
        dense = np.zeros((len(basis), len(resumed.x)))
        dense[:, indices] = basis
        support = np.stack([np.linalg.norm(dense[:, block], axis=1) for block in blocks], axis=1)
        assert (support > 0).all(), 'basis omitted an active identity'
        old = resumed.x.copy()
        resumed.radius = 1e-10
        null = resumed.poll(1)
        assert null['changed_raster_residual_trials'] == 0 and null['invalid_trials'] == 0, 'null-response fixture moved measured evidence'
        assert not null['accepted_transactions'] and np.array_equal(resumed.x, old), 'unobserved motion accepted'
        assert resumed.radius == 2e-10, 'null-response step did not expand'
        return {'native_split_resume_exact': True, 'identical_parameters_residuals_rng_basis_cursor_radius_history': True,
                'basis_dimension': len(basis), 'minimum_identity_direction_norm': float(support.min()),
                'orthogonality_error': float(np.max(abs(basis @ basis.T - np.eye(len(basis))))),
                'adaptive_step_below_old_floor': True, 'unobserved_motion_rejected': True,
                'null_response_step_expands': True, 'algorithm_evaluations_at_comparison': whole.native.count,
                'scope': 'two native poll batches plus a no-response check, not convergence or human qualification'}


if __name__ == '__main__':
    try:
        result = run()
        Path(__file__).with_suffix('.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))
    except Exception as error:
        print('native poll test: ' + (str(error) or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
