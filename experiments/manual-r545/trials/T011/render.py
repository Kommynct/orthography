"""Native full-inventory, serif-ownership and case probes for T011."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, SPECIMEN, SVGInventory, label, paste_line
from vector_fixture import FontInventory, render_text
from evaluate import sequences

OUT = Path(__file__).resolve().parent
VERSIONS = [('R545', ROOT / 'baseline/R545.svg'),
            ('R555', ROOT / 'accepted/R555.svg'),
            ('T011', OUT / 'T011_r_serifs.svg')]
PHASES = [(0, 0), (.375, .25), (.5, .5), (.75, .75)]
RECEIPTS = []


def put(im, inv, text, x, y, body, phase, available, sigma=0):
    advance = inv.shape(text)[1] * body / inv.median36
    if advance + 16 > available:
        raise ValueError('Declared line exceeds frame: ' + text)
    cov, info = render_text(inv, text, body, phase=phase, sigma=sigma)
    boundary = float(cov[0, :].sum() + cov[-1, :].sum() + cov[:, 0].sum() + cov[:, -1].sum())
    if boundary:
        raise ValueError('Boundary ink')
    RECEIPTS.append({'revision': inv.name, 'mode': getattr(inv, 'mode', 'font'),
                     'text': text, 'body': body, 'phase': phase, 'sigma': sigma,
                     'boundary_ink': boundary, 'advance_px': info['advance_px'],
                     'coverage_sha256': hashlib.sha256(cov.tobytes()).hexdigest()})
    paste_line(im, inv, text, x, y, body=body, phase=phase, sigma=sigma)


def rivals(mode, body, phase):
    im = Image.new('RGB', (1440, 1140), 'white')
    d = ImageDraw.Draw(im)
    label(d, (20, 14), f'T011 | r and all36 | {mode}, {body}px, phase{phase}', 23)
    label(d, (20, 48), 'Each cell: R545, R555, T011. Native scale and declared placement; natural r origin shifts -30 units.', 15)
    invs = [SVGInventory(p, mode) for _, p in VERSIONS]
    for n, c in enumerate(BASE):
        row, col = divmod(n, 8)
        x, y = 20 + 178 * col, 85 + 205 * row
        label(d, (x, y), 'r / ' + c, 15)
        for k, inv in enumerate(invs):
            put(im, inv, 'r' + c + 'r ' + c + 'r' + c, x, y + 65 + 58 * k, body, phase, 174)
    im.save(OUT / f'rivals_{mode}_{body}_p{phase[0]}_{phase[1]}.png')


def focus(body, phase, sigma=0):
    texts = ['rtrt riri rprp rbrb', 'rfrf r1r1 r4r4 rlrl',
             'rr rrr rrrrr rrrrrrrr', 'rRrR RrRr RRRRRRRR',
             'iRiR tRtR pRpR bRbR', 'RrRi1rR r0R5R8r9',
             'RAR RZR RTR RPR R4R', 'rhr rgr rnr rjr rzrz']
    for page in range(2):
        im = Image.new('RGB', (1440, 940), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T011 | serif/case contexts | {body}px phase{phase} sigma{sigma} | page{page+1}', 22)
        label(d, (20, 48), 'Each string: R545, R555, T011. Equal origin fixed; actual natural r/R origin is -30 units.', 16)
        for col, mode in enumerate(['equal', 'natural']):
            x = 20 + 714 * col
            label(d, (x, 81), mode, 18)
            invs = [SVGInventory(p, mode) for _, p in VERSIONS]
            for n, text in enumerate(texts[page * 4:(page + 1) * 4]):
                y = 118 + 202 * n
                label(d, (x, y), text, 15)
                for k, inv in enumerate(invs):
                    put(im, inv, text, x, y + 63 + 53 * k, body, phase, 690, sigma)
        im.save(OUT / f'focus_{body}_p{phase[0]}_{phase[1]}_s{sigma}_{page+1}.png')


def mixed():
    _, chunks = sequences()
    for mode in ['equal', 'natural']:
        im = Image.new('RGB', (1440, 1250), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T011 | balanced variable lengths | {mode}18px', 23)
        for col, (name, path) in enumerate(VERSIONS):
            label(d, (20 + 478 * col, 52), name, 18)
            inv = SVGInventory(path, mode)
            for row, i in enumerate(range(0, len(chunks), 3)):
                put(im, inv, ' '.join(chunks[i:i + 3]), 20 + 478 * col, 120 + 70 * row, 18, (.375, .25), 460)
        im.save(OUT / f'mixed_{mode}.png')


def controls():
    invs = [(n, SVGInventory(p, 'natural')) for n, p in VERSIONS]
    for name, filename in [('Nimbus Sans Narrow', 'NimbusSansNarrow-Regular.otf'),
                           ('Roboto Condensed', 'RobotoCondensed.ttf'),
                           ('Source Serif4 opsz20', 'SourceSerif4.ttf')]:
        invs.append((name, FontInventory(name, ROOT / 'inputs/fonts' / filename)))
    for body in [18, 24]:
        im = Image.new('RGB', (1440, 1300), 'white')
        d = ImageDraw.Draw(im)
        label(d, (20, 14), f'T011 | natural and strong Latin controls | {body}px medianbase36', 23)
        label(d, (20, 49), 'Equal body normalization does not establish equal human reading performance.', 16)
        for row, (name, inv) in enumerate(invs):
            y = 90 + 194 * row
            label(d, (20, y), name, 18)
            put(im, inv, 'rtrt riri rprp rbrb rRrR RRRRRR', 20, y + 66, body, (.375, .25), 680)
            put(im, inv, SPECIMEN[0], 740, y + 66, body, (.375, .25), 690)
            put(im, inv, SPECIMEN[1], 740, y + 121, body, (.375, .25), 690)
            put(im, inv, SPECIMEN[2], 20, y + 121, body, (.375, .25), 680)
        im.save(OUT / f'controls_{body}.png')


def main():
    for mode in ['equal', 'natural']:
        for body in [18, 24]:
            rivals(mode, body, (.375, .25))
        for phase in PHASES:
            rivals(mode, 14, phase)
    for body in [18, 24]:
        focus(body, (.375, .25))
    for phase in PHASES:
        focus(14, phase)
    focus(14, (.375, .25), .65)
    mixed()
    controls()
    (OUT / 'render_receipts.json').write_text(json.dumps(RECEIPTS, indent=2) + '\n')
    print(json.dumps({'frames': len(RECEIPTS), 'all_boundary_ink_zero': all(r['boundary_ink'] == 0 for r in RECEIPTS)}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('T011-render: ' + str(error).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
