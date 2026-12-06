"""Separate coverage integration error from raster-phase observer sensitivity."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from shapely import contains_xy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase104'))
from fast_native import FastNative, T
from gate import geometry_raster


def coverage(shapes, cell, samples, offset=(0., 0.)):
    w, h = (round(v * 2) for v in cell)
    y, x = np.meshgrid((np.arange(h * samples) + .5) / (2 * samples) + offset[1],
                       (np.arange(w * samples) + .5) / (2 * samples) + offset[0],
                       indexing='ij')
    return np.stack([contains_xy(shape, x, y).reshape(h, samples, w, samples).mean((1, 3))
                     for shape in shapes])


def run(checkpoint, output):
    native = FastNative(102)
    with np.load(checkpoint, allow_pickle=False) as stored:
        x = stored['parameters'].copy()
    native.assign(x)
    shapes, _ = native.m.native()
    baseline = coverage(shapes, native.m.cell, 4)
    assert np.array_equal(baseline, geometry_raster(shapes, native.m.cell))
    original = native.assess_raster(baseline)[0]
    keys = tuple(original)
    reference = np.array([original[k] for k in keys])
    cases = [(4, (0., 0.)), (8, (0., 0.)), (16, (0., 0.))]
    cases += [(16, offset) for offset in ((.125, 0.), (0., .125), (.125, .125),
                                        (-.125, -.125), (.25, 0.), (0., .25))]
    rows, rasters, residual_vectors = [], [], []
    for samples, offset in cases:
        raster = coverage(shapes, native.m.cell, samples, offset)
        outcome = native.assess_raster(raster)[0]
        values = np.array([outcome[k] for k in keys])
        differences = abs(values - reference)
        top = np.argsort(differences)[::-1][:5]
        row = {'samples_per_axis': samples, 'offset_physical': offset,
               'maximum_positive_residual': float(np.maximum(values, 0).max()),
               'violations': {k: v for k, v in outcome.items() if v > 1e-8},
               'changed_feasibility': [k for k, a, b in zip(keys, reference, values)
                                       if (a > 1e-8) != (b > 1e-8)],
               'largest_changes': [{'constraint': keys[i], 'before': float(reference[i]),
                                    'after': float(values[i]), 'absolute_change': float(differences[i])}
                                   for i in top],
               'mean_coverage_change': np.mean(abs(raster - baseline), axis=(1, 2)).tolist()}
        rows.append(row)
        rasters.append(raster)
        residual_vectors.append(values)
    matrix = np.stack(residual_vectors)
    envelope = matrix.max(axis=0)
    worst = matrix.argmax(axis=0)
    result = {'scope': 'four-identity fixture, numerical and sampling-phase stress',
              'checkpoint': str(checkpoint.resolve().relative_to(ROOT)),
              'checkpoint_sha256': sha256(checkpoint.read_bytes()).hexdigest(),
              'policy': {key: repr(value) for key, value in vars(native.p).items()},
              'observer_source_sha256': {name: sha256((ROOT / name).read_bytes()).hexdigest()
                  for name in ('phase104/fast_native.py', 'phase100/observer.py',
                               'phase100/context.py', 'phase100/family.py',
                               'phase100/gate.py', 'phase97/latent.py',
                               'phase102/path_witness.py')},
              'physical_cell': native.m.cell,
              'raster_samples_per_physical_unit': 2, 'cases': rows,
              'finite_condition_envelope': {key: float(value) for key, value in zip(keys, envelope)},
              'envelope_violations': {key: {'residual': float(envelope[i]), 'case': int(worst[i])}
                                      for i, key in enumerate(keys) if envelope[i] > 1e-8},
              'all_tested_conditions_feasible': bool((envelope <= 1e-8).all()),
              'grid_phase_is_not_shape_deformation': True,
              'production_qualified': False}
    output.mkdir(parents=True, exist_ok=True)
    (output / 'raster_stability.json').write_text(json.dumps(result, indent=2) + '\n')
    np.savez_compressed(output / 'raster_stability.npz', rasters=np.stack(rasters),
                        samples=np.array([x[0] for x in cases]),
                        offsets=np.array([x[1] for x in cases]),
                        keys=np.array(keys), residuals=matrix)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkpoint', type=Path, default=ROOT / 'phase104/restored/native_checkpoint.npz')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'sampling')
    args = parser.parse_args()
    T.set_num_threads(1)
    try:
        result = run(args.checkpoint, args.output)
        print(json.dumps([{'samples': x['samples_per_axis'], 'offset': x['offset_physical'],
                           'maximum': x['maximum_positive_residual'],
                           'feasibility_changes': x['changed_feasibility']}
                          for x in result['cases']], indent=2))
    except Exception as error:
        print('raster stability: ' + str(error or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
