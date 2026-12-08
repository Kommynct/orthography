from pathlib import Path
import csv
import gzip
import json

OUT = Path(__file__).resolve().parent
geometry = json.loads((OUT / 'geometry.json').read_text())
measures = json.loads((OUT / 'evaluation/measurements.json').read_text())
rows = list(csv.DictReader(gzip.open(OUT / 'evaluation/all_pairs.csv.gz', 'rt')))
index = {(r['role'], r['mode'], r['condition'], r['a'], r['b']): r for r in rows}
pairs = []
for mode in ('equal', 'natural'):
    for condition in ('clear18', 'clear24'):
        for other in ('i', '1', 't', 'l', 'r', '4', '6', '9'):
            key = next(k for k in index if k[:3] == ('parent', mode, condition)
                       and set(k[3:]) == {'z', other})
            a, b = index[key], index[('trial',) + key[1:]]
            pairs.append({'mode': mode, 'condition': condition, 'pair': other + '/z',
                          'parent': float(a['absolute_coverage_difference_px2']),
                          'trial': float(b['absolute_coverage_difference_px2'])})

def percent(values):
    return 100 * (values[1] / values[0] - 1)

summary = {
    'width_change_percent': percent([b[2]-b[0] for b in geometry['z_bounds_before_after']]),
    'advance_change_percent': percent(geometry['z_natural_advance_before_after']),
    'area_change_percent': percent(geometry['z_area_before_after']),
    'balanced_mean_change_percent': percent(geometry['balanced_mean36_before_after']),
    'case_area_change_percent': percent([b['width'] for b in geometry['bar_before_after']]),
    'diagnostic_pairs': pairs,
    'native_target': [x for x in measures['native'] if x['role'] in ('parent', 'trial')],
    'actual_specimens': [{'role': x['role'], 'mode': x['mode'],
                         'advances': x['required_specimen_advances']} for x in measures['geometry']]
}
(OUT / 'diagnostic_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
