"""Verify trial scope and summarize preserved diagnostics without new rendering."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, FULL, SVGInventory, tag


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parent = SVGInventory(OUT / 'source_R555.svg')
    trial = SVGInventory(OUT / 'T011_r_serifs.svg')
    baseline = SVGInventory(ROOT / 'baseline/R545.svg')
    pn = SVGInventory(OUT / 'source_R555.svg', 'natural')
    tn = SVGInventory(OUT / 'T011_r_serifs.svg', 'natural')
    bn = SVGInventory(ROOT / 'baseline/R545.svg', 'natural')
    expected_parent = 'c5987fc74cbefd313c1115fbda6474118a5da4d86327dcfd000225e590d147d8'
    expected_trial = 'cee6460de0ca764ab04073e8f45aa4ccea6bafde3ba7a81dbd0ffbc4295a40ad'
    expected_baseline = '2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3'
    expected_json = '8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943'
    assert parent.sha256 == expected_parent == sha(ROOT / 'accepted/R555.svg')
    assert trial.sha256 == expected_trial
    assert baseline.sha256 == expected_baseline
    assert sha(ROOT / 'baseline/active/R545_geometry.json') == expected_json
    assert parent.mapping == trial.mapping == baseline.mapping
    changed = [c for c in BASE if parent.path_hashes[c] != trial.path_hashes[c]]
    assert changed == ['r']
    expected = parent.groups['r'].find(tag('path')).attrib['d']
    for old, new in [('M26 -37.999', 'M56 -37.999'), ('H26Z', 'H56Z'),
                     ('L36.91777 453.424', 'L66.91777 453.424')]:
        assert expected.count(old) == 1
        expected = expected.replace(old, new)
    assert expected == trial.groups['r'].find(tag('path')).attrib['d']
    assert parent.advances == trial.advances and parent.origins == trial.origins
    assert [c for c in FULL if pn.advances[c] != tn.advances[c]] == ['r', 'R']
    assert [c for c in FULL if pn.origins[c] != tn.origins[c]] == ['r', 'R']
    assert [c for c in parent.bars if parent.bars[c] != trial.bars[c]] == ['R']
    assert all((parent.bounds[c][1], parent.bounds[c][3]) ==
               (trial.bounds[c][1], trial.bounds[c][3]) for c in FULL)
    assert all(parent.bounds[c] == trial.bounds[c] for c in BASE if c != 'r')
    assert parent.pitch == trial.pitch == 1120
    assert parent.median36 == trial.median36 == 600
    assert trial.bars['R']['y'] == parent.bars['R']['y'] == 603
    assert trial.bars['R']['height'] == parent.bars['R']['height'] == 100

    geometry = json.loads((OUT / 'geometry.json').read_text())
    measurements = json.loads((OUT / 'evaluation/measurements.json').read_text())
    receipts = json.loads((OUT / 'render_receipts.json').read_text())
    sampling = json.loads((OUT / 'sampling_layouts.json').read_text())
    evaluation = json.loads((OUT / 'evaluation/receipt.json').read_text())
    assert all(x['boundary_ink'] == 0 for x in receipts + sampling)
    native = {(x['role'], x['mode'], x['condition']): x for x in measurements['native']}
    native_changes = []
    for mode in ('equal', 'natural'):
        for condition in ('clear24', 'clear18', 'clear14p0', 'clear14p375',
                          'clear14p5', 'clear14p75', 'blur14', 'stress10'):
            a, b = (native[(role, mode, condition)] for role in ('parent', 'trial'))
            native_changes.append({
                'mode': mode, 'condition': condition,
                'before_coverage_px2': a['coverage_area_px2'],
                'after_coverage_px2': b['coverage_area_px2'],
                'coverage_percent_change': 100 * (b['coverage_area_px2'] / a['coverage_area_px2'] - 1),
                'before_threshold_diagnostics': a['threshold_diagnostics'],
                'after_threshold_diagnostics': b['threshold_diagnostics'],
            })
    with gzip.open(OUT / 'evaluation/all_pairs.csv.gz', 'rt') as f:
        rows = list(csv.DictReader(f))
    index = {(x['role'], x['mode'], x['condition'], frozenset((x['a'], x['b']))): x for x in rows}
    clear18 = []
    for mode in ('equal', 'natural'):
        for c in BASE:
            if c == 'r':
                continue
            a, b = (index[(role, mode, 'clear18', frozenset(('r', c)))] for role in ('parent', 'trial'))
            av, bv = (float(x['absolute_coverage_difference_px2']) for x in (a, b))
            clear18.append({'mode': mode, 'pair': ['r', c], 'before': av, 'after': bv,
                            'delta': bv - av, 'decreased': bv < av})

    viewed = []
    for size in (18, 24):
        viewed += [f'focus_{size}_p0.375_0.25_s0_{page}.png' for page in (1, 2)]
        viewed += [f'rivals_{mode}_{size}_p0.375_0.25.png' for mode in ('equal', 'natural')]
    for phase in ('0_0', '0.375_0.25', '0.5_0.5', '0.75_0.75'):
        viewed += [f'focus_14_p{phase}_s0_{page}.png' for page in (1, 2)]
    viewed += ['sampling_r_layouts.png', 'sampling_R_layouts.png',
               'mixed_equal.png', 'mixed_natural.png', 'controls_18.png', 'controls_24.png',
               'evaluation/complete_alphabet.png', 'focus_14_p0.375_0.25_s0.65_1.png']
    assert len(viewed) == 24 and len(set(viewed)) == 24
    allnatural = {role: inv for role, inv in [('R545', bn), ('R555', pn), ('T011', tn)]}
    means = {role: sum(inv.advances[c] for c in BASE) / len(BASE) for role, inv in allnatural.items()}
    inkmeans = {role: sum(inv.bounds[c][2] - inv.bounds[c][0] for c in BASE) / len(BASE)
                for role, inv in allnatural.items()}
    report = {
        'recommendation': 'provisional_accept',
        'decision_owner': 'root; trial author recommendation only',
        'source_sha256': parent.sha256, 'trial_sha256': trial.sha256,
        'protocol_sha256': sha(OUT / 'PROTOCOL.md'),
        'immutable_R545_svg_sha256': baseline.sha256,
        'immutable_R545_json_sha256': expected_json,
        'mapping_unchanged': True, 'changed_bases_vs_parent': changed,
        'changed_bases_vs_R545': [c for c in BASE if baseline.path_hashes[c] != trial.path_hashes[c]],
        'changed_case_bars_vs_parent': ['R'],
        'changed_case_bars_vs_R545': [c for c in baseline.bars if baseline.bars[c] != trial.bars[c]],
        'exact_three_fragment_edit_verified': True,
        'equal_advances_origins_unchanged': True,
        'natural_changes_only_r_R': True,
        'all_full62_y_bounds_unchanged': True,
        'line_pitch': trial.pitch, 'reference_body_units': trial.median36,
        'r_filled_area_percent_change': 100 * (geometry['after_area'] / geometry['before_area'] - 1),
        'r_width_percent_change': 100 * (318 / 348 - 1),
        'r_natural_advance_percent_change': 100 * (370 / 400 - 1),
        'balanced_mean_advances': means,
        'balanced_mean_ink_widths': inkmeans,
        'balanced_advance_percent_vs_parent': 100 * (means['T011'] / means['R555'] - 1),
        'balanced_advance_percent_vs_R545': 100 * (means['T011'] / means['R545'] - 1),
        'balanced_ink_width_percent_vs_parent': 100 * (inkmeans['T011'] / inkmeans['R555'] - 1),
        'balanced_ink_width_percent_vs_R545': 100 * (inkmeans['T011'] / inkmeans['R545'] - 1),
        'r_repeat_projected_gap': {'equal_before': 52, 'equal_after': 82,
                                   'natural_before': 52, 'natural_after': 52},
        'R_marker_repeat_gap': {
            'equal_before': parent.advances['R'] - parent.bars['R']['width'],
            'equal_after': trial.advances['R'] - trial.bars['R']['width'],
            'natural_before': pn.advances['R'] - pn.bars['R']['width'],
            'natural_after': tn.advances['R'] - tn.bars['R']['width']},
        'natural_origin_shift_px': geometry['natural_origin_shift_px'],
        'generated_contextual_frames': len(receipts), 'generated_sampling_frames': len(sampling),
        'all_frame_boundary_ink_zero': True,
        'pair_rows': evaluation['pair_rows'], 'exact_duplicate_pairs': evaluation['duplicates'],
        'viewed_pngs': [{'path': name, 'sha256': sha(OUT / name)} for name in viewed],
        'visual_scope': '24 actual PNG pages opened; complete all36 primary context sheets reviewed. Generated all pairs and triplets are not an exhaustive human visual inspection.',
        'native_changes_unvalidated': native_changes,
        'all_r_pairs_clear18_unvalidated': clear18,
        'adverse_case': 'Natural blur14, threshold.75: foreground components2→3; equal remains2. Component count is neither counter visibility nor human recognition.',
        'model_limit': 'No validated R545 human-confusion observer. Coverage differences, threshold connectivity and geometric ratios do not establish human noninferiority.',
        'visual_conclusion': 'Width reduced while hooked shoulder, upright and both serif cues remain visible in reviewed ordinary-size contexts; no material new collision or marker-ownership failure observed. Bottom bar becomes right-biased; case and base ink are reduced; natural phase changes alter apparent stem weight.',
        'controls': 'Nimbus Sans Narrow, Roboto Condensed and Source Serif4 opsz20 at equal median-base36 height. No equal-reading-performance normalization or superiority claim.',
        'remaining_uncertainty': 'Peripheral recognition, case recognition under real reading, sustained comfort, dyslexic-reader variation and trained reading speed/error/comprehension are not measured.'
    }
    (OUT / 'REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['recommendation', 'trial_sha256', 'r_filled_area_percent_change',
                                            'balanced_advance_percent_vs_parent', 'balanced_advance_percent_vs_R545',
                                            'balanced_ink_width_percent_vs_parent', 'balanced_ink_width_percent_vs_R545',
                                            'generated_contextual_frames', 'generated_sampling_frames']}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('T011-audit: ' + str(error).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
