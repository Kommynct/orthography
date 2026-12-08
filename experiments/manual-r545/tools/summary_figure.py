"""Render the four accepted base edits against frozen R545 at fixed scale."""
import sys
import json
import gzip
from PIL import Image, ImageDraw
from svg_inventory import ROOT, SVGInventory, label, paste_line
from compare_controls import roster, specimen_figure


def main():
    canvas = Image.new("RGB", (1320, 950), "white")
    draw = ImageDraw.Draw(canvas)
    label(draw, (20, 15), "R545 above / R550 below | accepted geometry, native 24 px body", 24)
    label(draw, (20, 52), "Same 600-unit reference, baseline and raster phase (.375,.25). No outline fitting.", 16)
    rows = [("s: local waist reinforcement", "ssss s8s8 hshs 3s3s"),
            ("i: foot shorter by 48 units", "iiii ilil zizi itit i1i1"),
            ("g: lower counter wider, +36 units", "gggg g3g5g8 gbgb gkgk"),
            ("t: top bar shorter by 24 units each side", "tttt t1t1 titi trtr tpt6tz")]
    for col, mode in enumerate(("equal", "natural")):
        x = 20 + 650 * col
        old = SVGInventory(ROOT / "baseline/R545.svg", mode)
        new = SVGInventory(ROOT / "accepted/R550.svg", mode)
        label(draw, (x, 88), "Equal 400-unit control" if mode == "equal" else "Natural widths, explicit 26-unit side bearings", 18)
        for row, (title, text) in enumerate(rows):
            y = 132 + 185 * row
            label(draw, (x, y), title, 16)
            label(draw, (x, y + 25), text, 12)
            paste_line(canvas, old, text, x, y + 95, body=24)
            paste_line(canvas, new, text, x, y + 145, body=24)
    label(draw, (20, 900), "g becomes crowded in inherited equal400 cells; equal440 control and width cost retained separately.", 15)
    label(draw, (20, 924), "Unchanged mapping. These are vector/rendering differences, not measured human-reading improvements.", 15)
    canvas.save(ROOT / "figures/accepted_changes.png")
    selected = {"current_natural", "R545_natural", "nimbus", "roboto", "liberation_sans", "source_serif_20"}
    faces = [item for item in roster(ROOT / "accepted/R550.svg") if item[0] in selected]
    expanded = ROOT / "evidence/comparators/metrics.json"
    data = expanded.read_bytes() if expanded.exists() else gzip.decompress(expanded.with_suffix(".json.gz").read_bytes())
    records = [item for item in json.loads(data) if item["key"] in selected]
    checks = []
    for normalization in ("median26", "median36"):
        checks.extend(specimen_figure(faces, records, normalization, 18,
                      ROOT / f"figures/strong_controls_{normalization}.png"))
    (ROOT / "figures/summary_receipts.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("summary-figure: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
