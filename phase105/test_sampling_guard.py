"""Complete-protocol and full-artifact regressions for the sampling fixture guard."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

import sampling_guard as G


def require_rejection(function):
    try:
        function()
    except (ValueError, KeyError, TypeError) as error:
        return str(error)
    raise AssertionError('malformed sampling evidence was accepted')


def run():
    directory = Path(__file__).parent
    before_path = directory / 'sampling/raster_stability.json'
    after_path = directory / 'poll_sampling/raster_stability.json'
    protected = [before_path, before_path.with_suffix('.npz'), after_path, after_path.with_suffix('.npz')]
    input_hashes = {str(p.relative_to(G.ROOT)): sha256(p.read_bytes()).hexdigest() for p in protected}
    before, after = G.load_report(before_path), G.load_report(after_path)
    decision = G.assess(before, after)
    rejected_keys = ['cluster/whole_ink/3', 'pair/shared_path/1/2', 'cluster/shared_path/3']
    assert decision['transaction']['regressed'] == rejected_keys
    assert not decision['candidate_may_replace_baseline']
    assert not decision['candidate_feasible_across_tested_conditions']
    reverse = G.assess(after, before)
    assert reverse['candidate_may_replace_baseline'] and not reverse['transaction']['regressed']
    identical = G.assess(before, before)
    assert not identical['candidate_may_replace_baseline']
    failures = {}

    a, b = deepcopy(before), deepcopy(after)
    for report in (a, b):
        for key in rejected_keys:
            del report['finite_condition_envelope'][key]
    failures['same_missing_regressed_constraints'] = require_rejection(lambda: G.assess(a, b))
    for name, change in [
            ('same_empty_case_lists', lambda r: r.update(cases=[])),
            ('same_missing_condition', lambda r: r['cases'].pop()),
            ('same_duplicate_condition', lambda r: r['cases'].__setitem__(-1, deepcopy(r['cases'][0]))),
            ('same_empty_source_maps', lambda r: r.update(observer_source_sha256={})),
            ('same_missing_policy_field', lambda r: r['policy'].pop('area_floor'))]:
        a, b = deepcopy(after), deepcopy(before)
        change(a)
        change(b)
        failures[name] = require_rejection(lambda: G.assess(a, b))
    for name, change in [
            ('different_policy', lambda r: r['policy'].__setitem__('area_floor', '5.0')),
            ('different_observer_source', lambda r: r['observer_source_sha256'].__setitem__('phase100/observer.py', '0' * 64)),
            ('nonfinite_envelope', lambda r: r['finite_condition_envelope'].__setitem__('area/0', float('nan'))),
            ('concealed_positive_envelope', lambda r: r['finite_condition_envelope'].__setitem__(rejected_keys[0], -1.)),
            ('wrong_envelope_witness', lambda r: r['envelope_violations'][rejected_keys[0]].__setitem__('case', 0)),
            ('false_feasibility_summary', lambda r: r.update(all_tested_conditions_feasible=True))]:
        b = deepcopy(after)
        change(b)
        failures[name] = require_rejection(lambda: G.assess(before, b))

    with np.load(after_path.with_suffix('.npz'), allow_pickle=False) as stored:
        arrays = {key: stored[key].copy() for key in ('keys', 'residuals', 'samples', 'offsets')}
    with TemporaryDirectory(prefix='sampling_guard_test_', dir=directory) as temporary:
        temporary = Path(temporary)
        report_path = temporary / 'audit.json'

        def materialize(report, data):
            report_path.write_text(json.dumps(report) + '\n')
            np.savez_compressed(report_path.with_suffix('.npz'), **data)

        materialize(after, arrays)
        assert G.load_report(report_path) == after
        b = deepcopy(after)
        b['checkpoint'] = before['checkpoint']
        materialize(b, arrays)
        failures['copied_checkpoint_identity'] = require_rejection(lambda: G.load_report(report_path))
        b = deepcopy(after)
        b['observer_source_sha256']['phase100/observer.py'] = '0' * 64
        materialize(b, arrays)
        failures['copied_current_source_fingerprint'] = require_rejection(lambda: G.load_report(report_path))
        b = deepcopy(after)
        b['finite_condition_envelope']['area/0'] -= .001
        materialize(b, arrays)
        failures['negative_envelope_tamper'] = require_rejection(lambda: G.load_report(report_path))
        for name, change in [
                ('missing_matrix_condition', lambda x: x.update(residuals=x['residuals'][:-1])),
                ('matrix_condition_mismatch', lambda x: x['offsets'].__setitem__((0, 0), .125)),
                ('matrix_key_mismatch', lambda x: x['keys'].__setitem__(0, 'area/0'))]:
            changed = {key: value.copy() for key, value in arrays.items()}
            change(changed)
            materialize(after, changed)
            failures[name] = require_rejection(lambda: G.load_report(report_path))
        checkpoint = temporary / 'invalid_checkpoint.npz'
        parameters = np.zeros(220)
        parameters[0] = np.nan
        np.savez_compressed(checkpoint, parameters=parameters)
        b = deepcopy(after)
        b['checkpoint'] = str(checkpoint.relative_to(G.ROOT))
        b['checkpoint_sha256'] = sha256(checkpoint.read_bytes()).hexdigest()
        materialize(b, arrays)
        failures['hashed_nonfinite_checkpoint_parameters'] = require_rejection(lambda: G.load_report(report_path))

    assert input_hashes == {str(p.relative_to(G.ROOT)): sha256(p.read_bytes()).hexdigest() for p in protected}
    output = {'scope': 'four identities, nine declared finite sampling conditions; no continuous certificate',
              'condition_count': decision['condition_count'], 'constraint_count': decision['constraint_count'],
              'regressions': {key: {'baseline': before['finite_condition_envelope'][key],
                                   'candidate': after['finite_condition_envelope'][key],
                                   'increase': after['finite_condition_envelope'][key] - before['finite_condition_envelope'][key]}
                              for key in rejected_keys},
              'candidate_replacement_rejected': True,
              'reverse_improvement_accepted': True, 'identical_state_not_accepted_as_progress': True,
              'malformed_protocol_and_artifact_cases_rejected': failures,
              'input_artifacts_unchanged': True, 'input_sha256': input_hashes,
              'full_residual_matrices_and_checkpoint_bytes_verified': True,
              'release_qualified': False}
    (directory / 'sampling_guard_tests.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({'conditions': decision['condition_count'], 'constraints': decision['constraint_count'],
                      'regressed': rejected_keys, 'malformed_cases_rejected': len(failures)}))
    return output


if __name__ == '__main__':
    try:
        run()
    except Exception as error:
        print('sampling guard tests: ' + str(error or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
