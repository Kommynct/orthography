"""Expose fixed-origin and actual natural-origin native samples side by side."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import SVGInventory, label
from vector_fixture import as_image
from evaluate import CONDITIONS, probe

OUT = Path(__file__).resolve().parent


def main():
    rows = [('R555 equal, origin0', ROOT / 'accepted/R555.svg', 'equal'),
            ('T011 equal, origin0', OUT / 'T011_r_serifs.svg', 'equal'),
            ('R555 natural, origin0', ROOT / 'accepted/R555.svg', 'natural'),
            ('T011 natural, origin-30', OUT / 'T011_r_serifs.svg', 'natural')]
    receipts = []
    for glyph in ['r', 'R']:
        im = Image.new('RGB', (1280, 1270), 'white')
        d = ImageDraw.Draw(im)
        label(d, (15, 12), f'T011 {glyph} | native phase and declared origin | same fixed crop, no fitted registration', 20)
        for col, (name, body, phase, sigma) in enumerate(CONDITIONS):
            x = 15 + 157 * col
            label(d, (x, 50), name, 14)
            for row, (name, path, mode) in enumerate(rows):
                inv = SVGInventory(path, mode)
                cov = probe(inv, glyph, body, phase, sigma)
                edge = float(cov[0, :].sum() + cov[-1, :].sum() + cov[:, 0].sum() + cov[:, -1].sum())
                if edge:
                    raise ValueError('Boundary ink')
                receipts.append({'glyph': glyph, 'row': name, 'body': body, 'phase': phase,
                                 'sigma': sigma, 'origin_units': inv.origins[glyph],
                                 'raster_sha256': hashlib.sha256(cov.tobytes()).hexdigest(),
                                 'boundary_ink': edge})
                crop = as_image(cov[42:86, 12:40])
                tile = crop.resize((140, 220), Image.Resampling.NEAREST)
                im.paste(tile.convert('RGB'), (x, 105 + 285 * row))
                label(d, (x, 80 + 285 * row), name, 10)
        label(d, (15, 1220), 'Actual natural origin shift: -0.7px at14, -0.9px at18, -1.2px at24. Stems may sample differently.', 15)
        label(d, (15, 1243), 'Equal400 isolates endpoint geometry. Natural placement remains mandatory for contextual review.', 15)
        im.save(OUT / f'sampling_{glyph}_layouts.png')
    (OUT / 'sampling_layouts.json').write_text(json.dumps(receipts, indent=2) + '\n')
    print(json.dumps({'frames': len(receipts), 'all_boundary_ink_zero': True}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('T011-sampling: ' + str(error).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
