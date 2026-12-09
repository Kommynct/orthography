from pathlib import Path
import hashlib
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, SVGInventory, chart, label, paste_line, tag, write_svg
from vector_fixture import FontInventory, rectangle
from evaluate import compare

PARENT = OUT / 'R550_source.svg'
TRIAL = OUT / 'T005_7_upper_cap.svg'
FROZEN = ROOT / 'baseline/R545.svg'
EXPECTED = 'c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831'
ORIGINAL = 'M189.78611 -38 262.21059 319.9032H36.58259L109.93421 685.9167H196.28638L137.78941 399.9997H363.41741L276.13819 -38H189.78611Z'
TEXTS = [
    'n7n7 nn77 7n7n nnnn 7777',
    'j7j7 y7y7 z7z7 7j7y7z7',
    't7t7 r7r7 f7f7 5757 6767 9797',
    '7 77 777 77777 77777777',
    'nN7N jJ7J yY7Y zZ7Z',
    '7G7I7S7T G7I7S7T7',
]


def area(points):
    return abs(sum(x * points[(i + 1) % len(points)][1]
                   - points[(i + 1) % len(points)][0] * y
                   for i, (x, y) in enumerate(points))) / 2


def edit_measure():
    source = ROOT / 'accepted/R550.svg'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == EXPECTED
    shutil.copyfile(source, PARENT)
    tree = ET.parse(PARENT)
    root = tree.getroot()
    root.set('data-revision', 'T005 7 upper terminal cap')
    root.find(tag('title')).text = 'T005 neutral inventory: integrated upper terminal trial'
    group = next(g for g in root.find(tag('defs')).findall(tag('g'))
                 if g.attrib.get('data-label') == '7')
    path = group.find(tag('path'))
    assert path.attrib['d'] == ORIGINAL
    right_x, top_y = 196.28638, 685.9167
    lower_y = top_y - 80
    join_x = right_x + (137.78941 - right_x) * 80 / (top_y - 399.9997)
    replacement = f'H276.28638V{lower_y:.10f}H{join_x:.12f}L137.78941 399.9997'
    path.set('d', ORIGINAL.replace('H196.28638L137.78941 399.9997', replacement))
    write_svg(tree, TRIAL)
    old, new = SVGInventory(PARENT, 'natural'), SVGInventory(TRIAL, 'natural')
    assert [c for c in BASE if old.path_hashes[c] != new.path_hashes[c]] == ['7']
    assert old.mapping == new.mapping and old.bars == new.bars
    assert old.advances == new.advances and old.origins == new.origins
    assert old.bounds == new.bounds
    before_points = [(189.78611, -38), (262.21059, 319.9032),
                     (36.58259, 319.9032), (109.93421, top_y),
                     (right_x, top_y), (137.78941, 399.9997),
                     (363.41741, 399.9997), (276.13819, -38)]
    after_points = before_points[:4] + [(276.28638, top_y),
                   (276.28638, lower_y), (join_x, lower_y)] + before_points[5:]
    a, b = area(before_points), area(after_points)
    data = {
        'protocol_sha256': hashlib.sha256((OUT / 'PROTOCOL.md').read_bytes()).hexdigest(),
        'parent_sha256': old.sha256, 'trial_sha256': new.sha256,
        'frozen_sha256': SVGInventory(FROZEN).sha256,
        'changed_base_labels': ['7'], 'mapping_identical': True,
        'bars_identical': True, 'advances_identical': True,
        'origins_identical': True, 'all_bounds_identical': True,
        'original_path': ORIGINAL, 'trial_path': path.attrib['d'],
        'cap_projection_units': 80, 'cap_depth_units': 80,
        'existing_right_edge_join': [join_x, lower_y],
        'base7_before_polygon': before_points, 'base7_after_polygon': after_points,
        'ink_area_before': a, 'ink_area_after': b, 'ink_area_increase': b-a,
        'ink_area_increase_percent': 100*(b/a-1),
        'base7_bounds': new.bounds['7'], 'base7_natural_advance': new.advances['7'],
        'base7_natural_origin': new.origins['7'],
        'mean36_natural_advance': sum(new.advances[c] for c in BASE)/36,
        'mean36_natural_advance_change': 0,
        'full62_vertical_extent': [min(v[1] for v in new.bounds.values()),
                                   max(v[3] for v in new.bounds.values())],
        'repeat_horizontal_projection_gap_natural': new.advances['7'] - (new.bounds['7'][2]-new.bounds['7'][0]),
        'repeat_horizontal_projection_gap_equal400': 400 - (new.bounds['7'][2]-new.bounds['7'][0]),
        'targeted_sequences': TEXTS,
        'interpretation': 'Geometry only. Added ink/complexity, no dimension or spacing savings. No recognition observer.'
    }
    (OUT / 'geometry.json').write_text(json.dumps(data, indent=2)+'\n')
    print(json.dumps({k:data[k] for k in ['trial_sha256','ink_area_before','ink_area_after','ink_area_increase_percent']}))


def rival_sheet(mode, body):
    versions = [SVGInventory(p, mode) for p in (FROZEN, PARENT, TRIAL)]
    im = Image.new('RGB', (1500, 1460), 'white'); d = ImageDraw.Draw(im)
    label(d, (20, 14), f'T005 | all36 7 contexts | {mode} | {body}px, phase(.375,.25)', 23)
    label(d, (20, 50), 'Each cell: frozen R545, current R550, terminal-cap trial. Fixed scale; no fitting.', 17)
    for index, c in enumerate(BASE):
        row, col = divmod(index, 6); x, y = 18+247*col, 92+225*row
        label(d, (x, y), '7 / '+c, 16)
        for v, (name, inv) in enumerate(zip(['545', '550', 'cap'], versions)):
            baseline = y+65+63*v
            label(d, (x, baseline-19), name, 12)
            paste_line(im, inv, '7'+c+'7 '+c+'7'+c, x+37, baseline,
                       body=body, phase=(.375,.25))
    im.save(OUT / f'rivals_{mode}_{body}.png')


def focus(body, phase, sigma=0):
    im = Image.new('RGB', (1500, 1510), 'white'); d = ImageDraw.Draw(im)
    label(d, (20, 14), f'T005 | n/7 relatives and grouping | {body}px phase{phase} sigma{sigma}', 23)
    label(d, (20, 49), 'Rows: frozen R545, R550, cap trial. Added terminal is attached; layout metrics unchanged.', 16)
    for col, mode in enumerate(['equal', 'natural']):
        x = 20+745*col; label(d, (x, 86), mode, 19)
        versions = [SVGInventory(p, mode) for p in (FROZEN, PARENT, TRIAL)]
        for row, text in enumerate(TEXTS):
            y = 119+226*row
            label(d, (x, y), text, 15)
            for v, (name, inv) in enumerate(zip(['545','550','cap'], versions)):
                baseline = y+65+62*v
                label(d, (x, baseline-18), name, 12)
                paste_line(im, inv, text, x+38, baseline, body=body, phase=phase, sigma=sigma)
    im.save(OUT / f'focus_{body}_phase{phase[0]}_{phase[1]}_sigma{sigma}.png')


def controls():
    im = Image.new('RGB', (1500, 900), 'white'); d = ImageDraw.Draw(im)
    label(d, (20, 14), 'T005 | strong typography controls | conditional arbitrary-label texture', 23)
    label(d, (20, 49), '18px per fixed R545 body / median36 Latin. Equal body normalization is not equal reading performance.', 16)
    seq = 'n7n7 j7j7 y7y7 z7z7 77777'
    rows = [('R550 natural', SVGInventory(PARENT, 'natural')),
            ('T005 natural', SVGInventory(TRIAL, 'natural'))]
    for name, filename in [('Nimbus Sans Narrow','NimbusSansNarrow-Regular.otf'),
                           ('Roboto Condensed','RobotoCondensed.ttf'),
                           ('Source Serif4, opsz20','SourceSerif4.ttf')]:
        rows.append((name, FontInventory(name, ROOT / 'inputs/fonts' / filename)))
    for row, (name, inv) in enumerate(rows):
        y = 95+154*row; label(d, (20,y), name, 18)
        paste_line(im, inv, seq, 20, y+64, body=18)
        paste_line(im, inv, BASE, 700, y+64, body=18)
        label(d, (700,y), 'Balanced identity order, not English-weighted', 15)
    im.save(OUT / 'strong_controls.png')


def case_probe():
    def fixture(path, mode, marked):
        inv = SVGInventory(path, mode)
        if marked:
            b = inv.bounds['7']
            mark = {'x':b[0]+7.32631578947368, 'y':b[3]+75,
                    'width':b[2]-b[0]-14.65263157894736, 'height':100}
            inv.paths['7'] = inv.paths['7'] + [rectangle(**mark)]
            inv.bounds['7'] = (b[0], b[1], b[2], mark['y']+100)
        return inv
    sets = [('primary', [(18,(.375,.25)), (24,(.375,.25))]),
            ('phases14', [(14,p) for p in [(0,0),(.375,.25),(.5,.5),(.75,.75)]])]
    for name, conditions in sets:
        im = Image.new('RGB', (1500, 110+len(conditions)*312), 'white'); d=ImageDraw.Draw(im)
        label(d,(20,14),'T005 | synthetic generic capitalization of neutral7 | not digit case or reassignment',22)
        label(d,(20,49),'Rows: unmarked R550, unmarked trial, marked R550, marked trial. Existing generic rule.',16)
        for col,mode in enumerate(['equal','natural']):
            x=20+745*col;label(d,(x,80),mode,17)
            versions=[fixture(p,mode,m) for p,m in [(PARENT,False),(TRIAL,False),(PARENT,True),(TRIAL,True)]]
            for row,(body,phase) in enumerate(conditions):
                y=116+312*row;label(d,(x,y),f'{body}px phase{phase}',15)
                for v,(note,inv) in enumerate(zip(['550','cap','550+','cap+'],versions)):
                    baseline=y+65+62*v;label(d,(x,baseline-19),note,12)
                    paste_line(im,inv,'n7n 7j7 y7z nN7N 7777',x+40,baseline,body=body,phase=phase)
        im.save(OUT/f'case_eligibility_{name}.png')


def main():
    edit_measure()
    compare(PARENT, TRIAL, '7', OUT / 'evaluation')
    chart(FROZEN, OUT / 'frozen_R545_alphabet.png')
    chart(PARENT, OUT / 'parent_R550_alphabet.png')
    for mode in ['equal', 'natural']:
        for body in [18,24]: rival_sheet(mode, body)
    for body in [18,24]: focus(body, (.375,.25))
    for phase in [(0,0),(.375,.25),(.5,.5),(.75,.75)]: focus(14, phase)
    focus(14, (.375,.25), .65)
    controls()
    case_probe()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('T005: '+str(e).replace('\n',' '), file=sys.stderr)
        raise SystemExit(2)
