"""Original-length provenance is not a complete visible-similarity criterion."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

import registered_paths as P


def run():
    bar = np.zeros((80, 80))
    bar[50:57, 10:70] = 1.
    decorated = bar.copy()
    for row in (10, 14, 18, 22, 26, 30):
        decorated[row, 10:70] = 1.
    a, b = P.describe(bar), P.describe(decorated)
    pair = P.pair(a, b)
    scales = []
    for sigma in P.SCALES:
        left = gaussian_filter(np.pad(bar, 12), 2 * sigma)
        right = gaussian_filter(np.pad(decorated, 12), 2 * sigma)
        scales.append({'scale': sigma,
                       'thresholded_masks_identical': bool(np.array_equal(left > .5, right > .5)),
                       'maximum_grayscale_difference': float(abs(left - right).max()),
                       'grayscale_squared_difference': float(((left - right) ** 2).sum()),
                       'left_original_length': a['original_total_length'],
                       'right_original_length': b['original_total_length']})
    assert all(row['thresholded_masks_identical'] for row in scales[1:])
    assert pair['retained']['score'] < pair['observed']['score']
    assert pair['observed']['score'] > .999999
    result = {'scope': 'synthetic feature-dilution diagnostic, not a human confusion finding',
              'pair': pair, 'scales': scales,
              'conclusion': 'Additional original medial length dilutes retained mass even when blurred threshold masks coincide. Observed-path and full grayscale optical evidence must remain separate. The retained channel alone is not a complete similarity gate.',
              'release_qualified': False}
    destination = Path(__file__).parent
    (destination / 'path_dilution_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    np.savez_compressed(destination / 'path_dilution_rasters.npz', plain=bar, decorated=decorated)
    print(json.dumps({'retained_score': pair['retained']['score'],
                      'observed_score': pair['observed']['score'],
                      'original_lengths': [a['original_total_length'], b['original_total_length']]}))
    return result


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'path dilution audit failed: {exc}', file=sys.stderr)
        raise SystemExit(2)
