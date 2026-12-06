"""Causal provenance, retained-bank, and fixed-geometry sampling diagnostics."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

import registered_paths as R

ROOT = R.ROOT
sys.path.insert(0, str(ROOT / 'phase104'))
from observer_regression import CASES, load, physical85


def matrices(rasters):
    start = time.perf_counter()
    features = [R.describe(a) for a in rasters]
    extraction = time.perf_counter() - start
    n = len(features)
    scores = np.full((2, n, n), np.nan)
    available = np.zeros((2, n, n), bool)
    pair_start = time.perf_counter()
    for i, j in itertools.combinations(range(n), 2):
        result = R.pair(features[i], features[j])
        for k, name in enumerate(('retained', 'observed')):
            value = result[name]
            if value['available']:
                scores[k, i, j] = scores[k, j, i] = value['score']
                available[k, i, j] = available[k, j, i] = True
    details = {
        'extraction_seconds': extraction, 'pair_seconds': time.perf_counter() - pair_start,
        'original_lengths': [f['original_total_length'] for f in features],
        'states_per_scale': [[f['views'][i]['state'] for f in features] for i in range(4)],
        'retained_frontier_counts': [[len(f['views'][i]['retained']) for f in features] for i in range(4)],
        'observed_frontier_counts': [[len(f['views'][i]['observed']) for f in features] for i in range(4)],
        'all_path_counts': [[len(f['views'][i]['paths']) for f in features] for i in range(4)],
        'available_pairs': [int(a[np.triu_indices(n, 1)].sum()) for a in available],
    }
    return scores, available, details


def causal():
    stored = np.load(ROOT / 'phase104/model_audit_states.npz')
    output = {}
    for key in ('baseline', '0.25'):
        raster = stored[key]
        left, right = R.describe(raster[0]), R.describe(raster[3])
        view = right['views'][-1]
        result = R.pair(left, right)
        single_left, single_right = dict(left, views=[left['views'][-1]]), dict(right, views=[view])
        at_scale = R.pair(single_left, single_right)
        assert view['retained']
        assert max(p['original_mass'] for p in view['retained']) < 1
        for path in view['retained']:
            assert path['supported_length'] <= path['current_length'] + 1e-12
            assert path['supported_length'] <= path['matched_original_length'] + 1e-12
        output[key] = {'original_total_length': right['original_total_length'],
                       'current_total_length_sigma2_5': view['current_total_length'],
                       'state_sigma2_5': view['state'], 'path_count_sigma2_5': len(view['paths']),
                       'max_original_mass_sigma2_5': max(p['original_mass'] for p in view['retained']),
                       'pair03': result, 'pair03_sigma2_5': at_scale}
    output['note'] = ('Both the three-raster-pixel and five-raster-pixel surviving paths are observed; '
                      'their support remains a fraction of the original physical graph. '
                      'No five-pixel or 20%-of-survivor eligibility threshold is used.')
    return output


def sampling():
    path = ROOT / 'phase105/sampling/raster_stability.npz'
    if not path.exists():
        return {'unavailable': str(path)}
    source = np.load(path)
    observations = []
    values = []
    indices = np.triu_indices(4, 1)
    for raster, samples, offset in zip(source['rasters'], source['samples'], source['offsets']):
        score, available, details = matrices(raster)
        values.append(score[:, indices[0], indices[1]])
        observations.append({'samples': int(samples), 'offset': offset.tolist(),
                             'retained': values[-1][0].tolist(), 'observed': values[-1][1].tolist(),
                             'available': available[:, indices[0], indices[1]].tolist()})
    array = np.array(values)
    return {'pairs': [[int(i), int(j)] for i, j in zip(*indices)], 'observations': observations,
            'retained_pair_ranges': (np.nanmax(array[:, 0], axis=0) - np.nanmin(array[:, 0], axis=0)).tolist(),
            'observed_pair_ranges': (np.nanmax(array[:, 1], axis=0) - np.nanmin(array[:, 1], axis=0)).tolist(),
            'note': 'Fixed native geometry, numerical raster integration and sampling offsets only. Not perceptual calibration.'}


def characterize(output, saved):
    old = np.load(ROOT / 'phase102/path_matrices.npz')
    i, j = np.triu_indices(36, 1)
    totals = {'pairs': 0, 'legacy_exact_one': 0, 'retained_exact_one': 0,
              'observed_exact_one': 0, 'retained_missing': 0, 'observed_missing': 0}
    for name, detail in output['banks'].items():
        score = saved[name][:, i, j]
        legacy = old[name][0, i, j]
        detail['characterization_not_human_validation'] = True
        detail['observed_quantiles'] = np.nanquantile(score[1], [0, .1, .5, .9, 1]).tolist()
        detail['retained_minus_legacy_quantiles'] = np.nanquantile(score[0] - legacy, [0, .1, .5, .9, 1]).tolist()
        detail['observed_minus_legacy_quantiles'] = np.nanquantile(score[1] - legacy, [0, .1, .5, .9, 1]).tolist()
        detail['observed_vs_legacy_decreased'] = int((score[1] < legacy - 1e-10).sum())
        detail['observed_vs_legacy_increased'] = int((score[1] > legacy + 1e-10).sum())
        detail['observed_exact_one_count'] = int((score[1] == 1).sum())
        detail['missing_pairs'] = [int((~np.isfinite(v)).sum()) for v in score]
        detail['retained_glyphs_per_scale'] = [sum(n > 0 for n in row) for row in detail['retained_frontier_counts']]
        detail['observed_glyphs_per_scale'] = [sum(n > 0 for n in row) for row in detail['observed_frontier_counts']]
        detail['retained_available_pairs_per_scale'] = [n * (n - 1) // 2 for n in detail['retained_glyphs_per_scale']]
        detail['observed_available_pairs_per_scale'] = [n * (n - 1) // 2 for n in detail['observed_glyphs_per_scale']]
        totals['pairs'] += len(i)
        totals['legacy_exact_one'] += int((legacy == 1).sum())
        totals['retained_exact_one'] += int((score[0] == 1).sum())
        totals['observed_exact_one'] += int((score[1] == 1).sum())
        totals['retained_missing'] += detail['missing_pairs'][0]
        totals['observed_missing'] += detail['missing_pairs'][1]
    output['characterization_totals'] = totals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cases', nargs='*')
    parser.add_argument('--stress-only', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    dest = Path(__file__).parent
    report = dest / 'registered_paths_validation.json'
    archive = dest / 'registered_paths_matrices.npz'
    digest = hashlib.sha256((dest / 'registered_paths.py').read_bytes()).hexdigest()
    output = {'source_sha256': digest, 'banks': {}, 'skipped_controls': {}, 'release_qualified': False,
              'policy_changed': False, 'score_is_probability': False}
    saved = {}
    if args.resume and report.exists():
        previous = json.loads(report.read_text())
        if previous['source_sha256'] != digest:
            raise ValueError('observer changed since saved audit')
        output = previous
        if archive.exists():
            with np.load(archive) as cache:
                saved = {k: cache[k] for k in cache.files}
    if not args.stress_only:
        names = args.cases or [*CASES, *physical85.NAMES]
        for name in names:
            if name in output['banks']:
                continue
            if name in CASES:
                raster = load(ROOT / CASES[name])
            else:
                family = subprocess.check_output(['fc-match', '-f', '%{family}', name], text=True)
                if name not in family:
                    output['skipped_controls'][name] = family
                    continue
                raster = physical85.control(name, 58)
            score, available, detail = matrices(raster)
            i, j = np.triu_indices(36, 1)
            old = np.load(ROOT / 'phase102/path_matrices.npz')[name]
            raw = old[0, i, j]
            anchored = old[1, i, j]
            registered = score[0, i, j]
            detail.update(pairs=630,
                          retained_quantiles=np.nanquantile(registered, [0, .1, .5, .9, 1]).tolist(),
                          legacy_quantiles=np.quantile(raw, [0, .1, .5, .9, 1]).tolist(),
                          anchored_quantiles=np.quantile(anchored, [0, .1, .5, .9, 1]).tolist(),
                          retained_vs_legacy_decreased=int((registered < raw - 1e-10).sum()),
                          retained_vs_legacy_increased=int((registered > raw + 1e-10).sum()),
                          legacy_exact_one_count=int((raw == 1).sum()),
                          retained_exact_one_count=int((registered == 1).sum()))
            output['banks'][name] = detail
            saved[name] = score
            saved[name + '_available'] = available
            report.write_text(json.dumps(output, indent=2))
            np.savez_compressed(archive, **saved)
            print(json.dumps({'bank': name, 'extraction_seconds': detail['extraction_seconds'],
                              'pair_seconds': detail['pair_seconds'], 'available_pairs': detail['available_pairs'],
                              'retained_quantiles': detail['retained_quantiles']}), flush=True)
    output['causal_phase104'] = causal()
    output['sampling'] = sampling()
    output['scope_note'] = ('Comparison changes correspondence, short-path extraction, and polyline signatures; '
                            'counts are diagnostic, not calibrated sensitivity or false-positive rates. '
                            'Unavailable provenance is not evidence of dissimilarity. No old gate changed.')
    characterize(output, saved)
    report.write_text(json.dumps(output, indent=2))
    print(json.dumps({'banks_complete': len(output['banks']), 'causal_fixture_passed': True,
                      'sampling_retained_ranges': output['sampling'].get('retained_pair_ranges')}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, AssertionError) as error:
        message = str(error).replace('\n', ' ') or 'validation invariant failed'
        print('registered-path audit: ' + message, file=sys.stderr)
        raise SystemExit(4)
