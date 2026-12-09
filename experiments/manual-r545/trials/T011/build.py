"""Shorten both left r serifs and apply declared natural placement."""
from pathlib import Path
import hashlib
import json
import sys
from fontTools.pens.areaPen import AreaPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, FULL, SVGInventory, tag, svg_bounds, write_svg
from derive_case import apply as derive_case

OUT = Path(__file__).resolve().parent
PARENT = ROOT / 'accepted/R555.svg'
TRIAL = OUT / 'T011_r_serifs.svg'
EXPECTED = 'c5987fc74cbefd313c1115fbda6474118a5da4d86327dcfd000225e590d147d8'


def area(d):
    pen = AreaPen()
    parse_path(d, pen)
    return abs(pen.value)


def main():
    protocol = OUT / 'PROTOCOL.md'
    if not protocol.is_file():
        raise ValueError('Missing prespecified protocol')
    before = SVGInventory(PARENT)
    old_natural = SVGInventory(PARENT, 'natural')
    if before.sha256 != EXPECTED:
        raise ValueError('Parent differs')
    working = SVGInventory(PARENT)
    path = working.groups['r'].find(tag('path'))
    old = path.attrib['d']
    new = old
    changes = [('M26 -37.999', 'M56 -37.999'),
               ('H26Z', 'H56Z'),
               ('L36.91777 453.424', 'L66.91777 453.424')]
    for source, replacement in changes:
        if new.count(source) != 1:
            raise ValueError('Unexpected source fragment ' + source)
        new = new.replace(source, replacement)
    path.set('d', new)
    bounds = svg_bounds(new)
    working.bounds['r'] = bounds
    working.groups['r'].set('data-natural-origin-x', repr(26 - bounds[0]))
    working.groups['r'].set('data-natural-advance', repr(bounds[2] - bounds[0] + 52))
    case_changes = derive_case(working)
    working.root.set('data-revision', 'T011 r serif trial')
    working.root.find(tag('title')).text = 'T011 shorter left r serifs; unaccepted'
    (OUT / 'source_R555.svg').write_bytes(PARENT.read_bytes())
    write_svg(working.tree, TRIAL)
    after = SVGInventory(TRIAL)
    natural = SVGInventory(TRIAL, 'natural')
    changed = [c for c in BASE if before.path_hashes[c] != after.path_hashes[c]]
    changed_advances = [c for c in FULL if old_natural.advances[c] != natural.advances[c]]
    changed_origins = [c for c in FULL if old_natural.origins[c] != natural.origins[c]]
    if changed != ['r'] or before.mapping != after.mapping:
        raise ValueError('Unexpected base or mapping scope')
    if before.advances != after.advances or before.origins != after.origins:
        raise ValueError('Equal layout changed')
    if changed_advances != ['r', 'R'] or changed_origins != ['r', 'R']:
        raise ValueError('Unexpected natural layout scope')
    if natural.origins['r'] != -30 or natural.advances['r'] != 370:
        raise ValueError('Natural placement differs')
    if [x['label'] for x in case_changes] != ['R']:
        raise ValueError('Unexpected case scope')
    if any((before.bounds[c][1], before.bounds[c][3]) != (after.bounds[c][1], after.bounds[c][3]) for c in BASE):
        raise ValueError('Vertical geometry changed')
    if any(before.bounds[c] != after.bounds[c] for c in BASE if c != 'r'):
        raise ValueError('Unchanged identity bounds differ')
    if any(before.bars[c][k] != after.bars[c][k] for c in before.bars for k in ('y', 'height')):
        raise ValueError('Case vertical geometry changed')
    b0, b1 = before.bars['R'], after.bars['R']
    receipt = {
        'parent_sha256': before.sha256, 'trial_sha256': after.sha256,
        'protocol_sha256': hashlib.sha256(protocol.read_bytes()).hexdigest(),
        'changed_base_labels': changed, 'mapping_equal': True, 'fragments': changes,
        'before_bounds': before.bounds['r'], 'after_bounds': after.bounds['r'],
        'before_area': area(old), 'after_area': area(new),
        'lower_left_projection_before': 137.22318 - 26,
        'lower_left_projection_after': 137.22318 - 56,
        'upper_left_projection_before': 137.22318 - 36.91777,
        'upper_left_projection_after': 137.22318 - 66.91777,
        'lower_right_projection_unchanged': 305.76489 - 199.3181,
        'upright_thickness_unchanged': 199.3181 - 137.22318,
        'bottom_left_endpoint_height_unchanged': 24.206 + 37.999,
        'upper_left_endpoint_height_unchanged': 517.703 - 453.424,
        'slanted_edge_note': 'All y values stay fixed; shortened slanted serif boundaries become steeper, so normal thickness is not assumed constant.',
        'natural_advance_before': old_natural.advances['r'],
        'natural_advance_after': natural.advances['r'],
        'natural_origin_before': old_natural.origins['r'],
        'natural_origin_after': natural.origins['r'],
        'natural_origin_shift_px': {str(b): -30 * b / 600 for b in (14, 18, 24)},
        'changed_natural_advance_labels': changed_advances,
        'changed_natural_origin_labels': changed_origins,
        'balanced_mean_advance_before': sum(old_natural.advances[c] for c in BASE) / 36,
        'balanced_mean_advance_after': sum(natural.advances[c] for c in BASE) / 36,
        'case_updates': case_changes,
        'R_marker_area_change_percent': 100 * (b1['width'] * b1['height'] / (b0['width'] * b0['height']) - 1),
        'R_natural_marker_left_before': b0['x'] + old_natural.origins['R'],
        'R_natural_marker_left_after': b1['x'] + natural.origins['R'],
        'full_vertical_envelope': [min(after.bounds[c][1] for c in FULL), max(after.bounds[c][3] for c in FULL)],
        'case_y_thickness_unchanged': True, 'equal_layout_unchanged': True,
        'all_base_y_bounds_unchanged': True, 'pitch_unchanged': before.pitch == after.pitch,
        'reference_body_unchanged': before.median36 == after.median36,
    }
    (OUT / 'geometry.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'trial_sha256': after.sha256, 'changed': changed, 'natural_advance': natural.advances['r']}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('T011-build: ' + str(error).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
