"""Compare complete four-identity envelopes under the nine-condition fixture."""
from ast import literal_eval
from dataclasses import fields
from hashlib import sha256
from itertools import combinations
import json
from math import isfinite
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase100'))
from gate import Policy, O, compare

CONDITIONS = ((4, (0., 0.)), (8, (0., 0.)), (16, (0., 0.)),
              (16, (.125, 0.)), (16, (0., .125)), (16, (.125, .125)),
              (16, (-.125, -.125)), (16, (.25, 0.)), (16, (0., .25)))
SOURCES = {'phase104/fast_native.py', 'phase100/observer.py',
           'phase100/context.py', 'phase100/family.py', 'phase100/gate.py',
           'phase97/latent.py', 'phase102/path_witness.py'}
TOLERANCE = 1e-8


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError('sampling report contains a nonfinite or nonnumeric value')
    return value


def digest(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def constraint_keys(policy):
    keys = set()
    pairs = list(combinations(range(4), 2))
    for channel, clusters in zip(O.CHANNELS, policy.cluster_caps):
        if any(type(size) is not int or not 2 <= size <= 4 for size in clusters):
            raise ValueError('unsupported four-identity family size')
        keys.update(f'pair/{channel}/{i}/{j}' for i, j in pairs)
        keys.update(f'load/{channel}/{i}' for i in range(4))
        keys.update(f'cluster/{channel}/{size}' for size in clusters)
    keys.update(f'visibility/{i}/{j}' for i in range(4) for j in range(len(O.SCALES)))
    keys.update(f'area/{i}' for i in range(4))
    for sigma, mode in policy.optical_floors:
        keys.update(f'optical/{sigma}/{mode}/{i}/{j}' for i, j in pairs)
        keys.update(f'blank/{sigma}/{mode}/{i}' for i in range(4))
    return keys


def protocol(report):
    if set(report['policy']) != {field.name for field in fields(Policy)}:
        raise ValueError('incomplete sampling policy')
    policy = Policy(**{key: literal_eval(value) for key, value in report['policy'].items()})
    sources = report['observer_source_sha256']
    if set(sources) != SOURCES or not all(digest(value) for value in sources.values()):
        raise ValueError('incomplete or invalid observer source fingerprints')
    if report['physical_cell'] != [15., 29.] or report['raster_samples_per_physical_unit'] != 2:
        raise ValueError('unsupported four-identity raster geometry')
    if not isinstance(report['checkpoint'], str) or not report['checkpoint'] or not digest(report['checkpoint_sha256']):
        raise ValueError('invalid checkpoint identity')
    cases = tuple((case['samples_per_axis'], tuple(number(x) for x in case['offset_physical']))
                  for case in report['cases'])
    if cases != CONDITIONS:
        raise ValueError('incomplete or different nine-condition sampling protocol')
    envelope = report['finite_condition_envelope']
    if set(envelope) != constraint_keys(policy):
        raise ValueError('incomplete sampling constraint set')
    for value in envelope.values():
        number(value)
    observed = {}
    for case in report['cases']:
        violations = case['violations']
        if not set(violations) <= set(envelope):
            raise ValueError('unknown sampled constraint')
        for key, value in violations.items():
            if number(value) <= TOLERANCE:
                raise ValueError('nonpositive sampled violation')
            observed[key] = max(observed.get(key, value), value)
        maximum = number(case['maximum_positive_residual'])
        expected = max(violations.values(), default=0.)
        if maximum < 0 or (maximum != expected and not (expected == 0 and maximum <= TOLERANCE)):
            raise ValueError('sample maximum disagrees with violations')
    positive = {key: value for key, value in envelope.items() if value > TOLERANCE}
    if observed != positive:
        raise ValueError('positive envelope disagrees with sampled violations')
    if set(report['envelope_violations']) != set(positive):
        raise ValueError('incomplete envelope witnesses')
    for key, witness in report['envelope_violations'].items():
        index = witness['case']
        if (type(index) is not int or not 0 <= index < len(cases)
                or number(witness['residual']) != positive[key]
                or report['cases'][index]['violations'].get(key) != positive[key]):
            raise ValueError('invalid envelope witness')
    feasible = report['all_tested_conditions_feasible']
    if type(feasible) is not bool or feasible != (not positive):
        raise ValueError('feasibility summary disagrees with envelope')
    return (report['policy'], sources, report['physical_cell'],
            report['raster_samples_per_physical_unit'], cases)


def load_report(path):
    path = Path(path)
    report = json.loads(path.read_text())
    protocol(report)
    checkpoint = (ROOT / report['checkpoint']).resolve()
    if not checkpoint.is_relative_to(ROOT) or sha256(checkpoint.read_bytes()).hexdigest() != report['checkpoint_sha256']:
        raise ValueError('checkpoint bytes differ from sampling report')
    with np.load(checkpoint, allow_pickle=False) as stored:
        parameters = stored['parameters']
        if parameters.shape != (220,) or parameters.dtype.kind not in 'fi' or not np.isfinite(parameters).all():
            raise ValueError('invalid four-identity checkpoint parameters')
    for name, expected in report['observer_source_sha256'].items():
        if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('current observer source differs from sampling report')
    with np.load(path.with_suffix('.npz'), allow_pickle=False) as stored:
        keys = tuple(stored['keys'].tolist())
        residuals = stored['residuals']
        samples, offsets = stored['samples'], stored['offsets']
        if (keys != tuple(report['finite_condition_envelope']) or residuals.shape != (9, len(keys))
                or residuals.dtype.kind not in 'fi' or not np.isfinite(residuals).all()
                or not np.array_equal(samples, [case[0] for case in CONDITIONS])
                or not np.array_equal(offsets, [case[1] for case in CONDITIONS])):
            raise ValueError('incomplete or mismatched residual matrix protocol')
        if not np.array_equal(residuals.max(axis=0), list(report['finite_condition_envelope'].values())):
            raise ValueError('reported envelope differs from full residual matrix')
        for row, case in zip(residuals, report['cases']):
            violations = {key: float(value) for key, value in zip(keys, row) if value > TOLERANCE}
            if violations != case['violations'] or float(np.maximum(row, 0).max()) != case['maximum_positive_residual']:
                raise ValueError('sample report differs from residual matrix')
    return report


def assess(before, after):
    if protocol(before) != protocol(after):
        raise ValueError('sampling protocols, observer, or policies differ')
    decision = compare(before['finite_condition_envelope'], after['finite_condition_envelope'])
    return {'protocol': 'identical finite coverage-integration and raster-phase conditions',
            'transaction': decision,
            'candidate_feasible_across_tested_conditions': decision['feasible'],
            'baseline_checkpoint': before['checkpoint'], 'candidate_checkpoint': after['checkpoint'],
            'baseline_sha256': before['checkpoint_sha256'], 'candidate_sha256': after['checkpoint_sha256'],
            'candidate_may_replace_baseline': decision['accepted'],
            'condition_count': len(CONDITIONS),
            'constraint_count': len(after['finite_condition_envelope']),
            'scope': 'four-identity fixture under nine specified finite conditions',
            'continuous_nuisance_certified': False, 'release_qualified': False}


if __name__ == '__main__':
    try:
        root = Path(__file__).parent
        before = load_report(root / 'sampling/raster_stability.json')
        after = load_report(root / 'poll_sampling/raster_stability.json')
        result = assess(before, after)
        result['checkpoint_bytes_and_residual_matrices_verified'] = True
        (root / 'sampling_guard_validation.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))
    except Exception as error:
        print('sampling guard: ' + str(error or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
