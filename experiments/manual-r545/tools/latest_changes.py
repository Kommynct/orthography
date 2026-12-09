"""Native before/after specimens for the h enclosure and r serif trials."""
import argparse
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from svg_inventory import ROOT, SVGInventory, label, paste_line


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--svg', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    current = SVGInventory(args.svg)
    image = Image.new('RGB', (1440, 1130), 'white')
    draw = ImageDraw.Draw(image)
    label(draw, (24, 15), current.name + ' | two bounded geometric changes', 24)
    label(draw, (24, 51), 'Actual vectors, native 24/18px per frozen600 body, phase(.375,.25). No individual fitting.', 16)
    probes = [
        ('h | wider lower enclosure; unchanged full dimensions', 'accepted/R554.svg', 'hoho hqhq h6h8 hhhh hHhH'),
        ('r | two left serifs shortened30; natural advance400→370', 'accepted/R555.svg', 'rtrt riri rprp rrrr rRrR'),
    ]
    receipts = []
    for column, mode in enumerate(('equal', 'natural')):
        x = 24 + 715 * column
        label(draw, (x, 90), mode + ' | declared origins, advances and baseline', 17)
        for section, (title, parent, text) in enumerate(probes):
            y = 139 + 480 * section
            label(draw, (x, y), title, 16)
            inventories = [('R545', ROOT / 'baseline/R545.svg'),
                           (Path(parent).stem, ROOT / parent), (current.name, args.svg)]
            for size_index, body in enumerate((24, 18)):
                top = y + 52 + 202 * size_index
                label(draw, (x, top - 10), str(body) + 'px', 13)
                for role_index, (role, source) in enumerate(inventories):
                    baseline = top + 30 + 50 * role_index
                    inventory = SVGInventory(source, mode)
                    label(draw, (x, baseline - 16), role, 13)
                    receipt = paste_line(image, inventory, text, x + 78, baseline, body=body)
                    receipts.append({'section': title, 'mode': mode, 'role': role,
                                     'source_sha256': inventory.sha256, 'body': body, **receipt})
    label(draw, (24, 1090), 'More h counter/ink; less r serif/marker signal. Engineering tradeoffs, not measured human reading gains.', 16)
    image.save(args.output)
    args.output.with_suffix('.json').write_text(json.dumps({'current_sha256': current.sha256, 'rows': receipts}, indent=2) + '\n')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('latest-changes: ' + str(error).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
