"""T007 isolated arm-span edit and native-vector comparison evidence."""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, SPECIMEN, SVGInventory, chart, label, paste_line, tag, write_svg
from vector_fixture import FontInventory, label_font_path
from evaluate import compare, sequences

PARENT = ROOT / 'accepted/R550.svg'
FROZEN = ROOT / 'baseline/R545.svg'
TRIAL = OUT / 'T007_z_arms.svg'
VERSIONS = [('R545', FROZEN), ('R550', PARENT), ('T007', TRIAL)]
PHASES = [(0, 0), (.375, .25), (.5, .5), (.75, .75)]
OLD = 'M353.19674 -38V560.7H46.80326V494.4568H284.08559V282.3125H61.39307V216.0703H284.08559V-38H353.19674Z'
NEW = 'M353.19674 -38V560.7H76.80326V494.4568H284.08559V282.3125H91.39307V216.0703H284.08559V-38H353.19674Z'
RECEIPTS = []


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def edit():
    assert digest(PARENT) == 'c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831'
    tree = ET.parse(PARENT)
    root = tree.getroot()
    root.set('data-revision', 'T007 z arms minus30 units')
    defs = root.find(tag('defs'))
    group = next(g for g in defs if g.attrib.get('data-label') == 'z')
    path = group.find(tag('path'))
    assert path.attrib['d'] == OLD
    path.set('d', NEW)
    group.set('data-natural-origin-x', repr(26 - 76.80326))
    group.set('data-natural-advance', repr(353.19674 - 76.80326 + 52))
    upper = next(g for g in defs if g.attrib.get('data-upper-label') == 'Z')
    bar = upper.find(tag('rect'))
    bar.set('x', repr(76.80326 + 7.32631578947368))
    bar.set('width', repr(353.19674 - 76.80326 - 14.65263157894736))
    write_svg(tree, TRIAL)


def put(im, inv, text, x, y, body, phase, available, sigma=0):
    native_width = inv.shape(text)[1] * body / inv.median36 + 20
    if native_width > available:
        raise ValueError(f'Panel overflow {inv.name} {text}: {native_width}>{available}')
    info = paste_line(im, inv, text, x, y, body, phase, sigma)
    RECEIPTS.append({'revision': inv.name, 'mode': getattr(inv, 'mode', 'native-font'),
                     'text': text, 'body_px': body, 'phase': phase, 'sigma': sigma,
                     'available_width_px': available, **info})


def save(im, name):
    im.save(OUT / name)


def rivals(mode, body, phase):
    im = Image.new('RGB', (1440, 1140), 'white')
    d = ImageDraw.Draw(im)
    label(d, (20, 14), f'T007 | z and all36 | {mode}, {body}px, phase{phase}', 23)
    label(d, (20, 48), 'Each cell: R545, R550, T007. Original physical scale and declared origins.', 16)
    invs = [SVGInventory(p, mode) for _, p in VERSIONS]
    for n, c in enumerate(BASE):
        row, col = divmod(n, 8)
        x, y = 20 + 178 * col, 85 + 205 * row
        label(d, (x, y), 'z / ' + c, 15)
        text = 'z' + c + 'z ' + c + 'z' + c
        for k, inv in enumerate(invs):
            put(im, inv, text, x, y + 65 + 58 * k, body, phase, 174)
    save(im, f'rivals_{mode}_{body}_p{phase[0]}_{phase[1]}.png')


def focus(body, phase, sigma=0):
    texts = ['zizi zizizi z1z1 ztzt', 'zlzl zpzp zrzr z9z9',
             'azaz czcz dzdz 4z4z', 'zz zzz zzzzz zzzzzzzz',
             'zZzZ ZzZz ZZZZZZZZ', 'iZiZ lZlZ rZrZ tZtZ',
             'ZzZi1zZ z0Z5Z8z9', 'ZAZ ZPZ ZTZ ZRZ Z3Z']
    for page in range(2):
        im = Image.new('RGB', (1440, 940), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T007 | contexts | {body}px, phase{phase}, sigma{sigma} | page{page+1}', 23)
        label(d, (20, 48), 'Each string: R545, R550, T007. C001 case changes only for shortened Z.', 16)
        for col, mode in enumerate(('equal', 'natural')):
            x = 20 + 714 * col
            label(d, (x, 81), mode, 18)
            invs = [SVGInventory(p, mode) for _, p in VERSIONS]
            for n, text in enumerate(texts[page*4:(page+1)*4]):
                y = 118 + 202 * n
                label(d, (x, y), text, 15)
                for k, inv in enumerate(invs):
                    put(im, inv, text, x, y + 63 + 53 * k, body, phase, 690, sigma)
        save(im, f'focus_{body}_p{phase[0]}_{phase[1]}_s{sigma}_{page+1}.png')


def balanced():
    pairs, chunks = sequences()
    (OUT / 'sequences.json').write_text(json.dumps({'ordered_pair_sequence': pairs,
                                                 'mixed_chunks': chunks}, indent=2) + '\n')
    lines = [pairs[i:i+33] for i in range(0, len(pairs)-1, 32)]
    for mode in ('equal', 'natural'):
        invs = [SVGInventory(p, mode) for _, p in VERSIONS]
        for page in range(3):
            im = Image.new('RGB', (1440, 1120), 'white')
            d = ImageDraw.Draw(im)
            label(d, (20, 14), f'T007 | all1296 ordered pairs | {mode},18px | page{page+1}', 23)
            for col, (name, _) in enumerate(VERSIONS):
                label(d, (20+478*col, 52), name, 18)
                for row, text in enumerate(lines[page*14:(page+1)*14]):
                    put(im, invs[col], text, 20+478*col, 121+row*70, 18, (.375,.25), 460)
            save(im, f'pairs_{mode}_{page+1}.png')
        im = Image.new('RGB', (1440, 1250), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T007 | balanced variable-length chunks | {mode},18px', 23)
        for col, (name, _) in enumerate(VERSIONS):
            label(d, (20+478*col, 52), name, 18)
            for row, i in enumerate(range(0, len(chunks), 3)):
                put(im, invs[col], ' '.join(chunks[i:i+3]), 20+478*col,
                    120+row*70, 18, (.375,.25), 460)
        save(im, f'mixed_{mode}.png')


def controls():
    controls = [('Nimbus Sans Narrow', 'NimbusSansNarrow-Regular.otf'),
                ('Roboto Condensed', 'RobotoCondensed.ttf'),
                ('Source Serif 4 default opsz20', 'SourceSerif4.ttf')]
    inventories = [(n, SVGInventory(p, 'natural')) for n, p in VERSIONS]
    inventories += [(n, FontInventory(n, ROOT / 'inputs/fonts' / f)) for n, f in controls]
    for body in (18, 24):
        im = Image.new('RGB', (1440, 1300), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T007 | natural and strong Latin controls | {body}px median base36', 23)
        label(d, (20, 49), 'Same physical normalization, native advances. This does not establish equal reading performance.', 16)
        for row, (name, inv) in enumerate(inventories):
            y = 90 + row * 194
            label(d, (20, y), name, 18)
            put(im, inv, 'zizi ztzt zlzl zrzr zz zZzZ ZZZZZZ', 20, y+66, body, (.375,.25), 680)
            put(im, inv, SPECIMEN[0], 740, y+66, body, (.375,.25), 690)
            put(im, inv, SPECIMEN[1], 740, y+121, body, (.375,.25), 690)
            put(im, inv, SPECIMEN[2], 20, y+121, body, (.375,.25), 680)
        save(im, f'controls_{body}.png')


def measurements():
    old, new = [SVGInventory(p, 'natural') for p in (PARENT, TRIAL)]
    assert old.mapping == new.mapping
    assert [c for c in BASE if old.path_hashes[c] != new.path_hashes[c]] == ['z']
    assert [c for c in old.bars if old.bars[c] != new.bars[c]] == ['Z']
    assert [c for c in BASE if old.advances[c] != new.advances[c]] == ['z']
    assert [c for c in BASE if old.origins[c] != new.origins[c]] == ['z']
    def area(inv):
        points = inv.paths['z'][0].vertices
        return float(abs(np.dot(points[:,0], np.roll(points[:,1], 1)) -
                         np.dot(points[:,1], np.roll(points[:,0], 1))) / 2)
    data = {'parent_sha256': old.sha256, 'trial_sha256': new.sha256,
            'protocol_sha256': digest(OUT / 'PROTOCOL.md'), 'mapping_unchanged': True,
            'changed_base_labels': ['z'], 'changed_case_labels': ['Z'],
            'z_bounds_before_after': [old.bounds['z'], new.bounds['z']],
            'z_area_before_after': [area(old), area(new)],
            'z_natural_origin_before_after': [old.origins['z'], new.origins['z']],
            'z_natural_advance_before_after': [old.advances['z'], new.advances['z']],
            'balanced_mean36_before_after': [sum(inv.advances[c] for c in BASE)/36 for inv in (old,new)],
            'stem_width_unchanged': 353.19674-284.08559,
            'arm_thicknesses_unchanged': [560.7-494.4568, 282.3125-216.0703],
            'top_arm_before_after': [284.08559-46.80326, 284.08559-76.80326],
            'middle_arm_before_after': [284.08559-61.39307, 284.08559-91.39307],
            'bar_before_after': [old.bars['Z'], new.bars['Z']],
            'natural_repeat_marker_gap_before_after': [inv.advances['Z']-inv.bars['Z']['width'] for inv in (old,new)],
            'base_vertical_extent_before_after': [[min(inv.bounds[c][1] for c in BASE),max(inv.bounds[c][3] for c in BASE)] for inv in (old,new)],
            'rendered_label_font': label_font_path(),
            'interpretation': 'Verified dimensions; no human reading outcome or validated confusion model.'}
    (OUT / 'geometry.json').write_text(json.dumps(data, indent=2)+'\n')
    print(json.dumps(data))


def main():
    edit()
    measurements()
    compare(PARENT, TRIAL, 'z', OUT / 'evaluation')
    for name, path in VERSIONS:
        chart(path, OUT / f'complete_{name}.png')
    for mode in ('equal', 'natural'):
        for body in (18, 24):
            rivals(mode, body, (.375,.25))
        for phase in PHASES:
            rivals(mode, 14, phase)
    for body in (18, 24):
        focus(body, (.375,.25))
    for phase in PHASES:
        focus(14, phase)
    focus(14, (.375,.25), .65)
    balanced()
    controls()
    (OUT / 'render_receipts.json').write_text(json.dumps(RECEIPTS, indent=2)+'\n')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('T007: '+str(error).replace('\n',' '), file=sys.stderr)
        raise SystemExit(2)
