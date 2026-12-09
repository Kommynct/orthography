"""Derive readable summaries and native-pixel review panels from this run."""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image, ImageChops, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from svg_inventory import label

KEYS = ("current_natural", "R545_natural", "nimbus", "roboto")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compact_panels(records, kind, body, selected=KEYS, prefix="compact"):
    roster = [r["key"] for r in records if r["normalization"] == "median26" and r["body_px"] == body]
    panels = {}
    for norm in ("median26", "median36"):
        source = Image.open(OUT / f"{kind}_{norm}_{body}.png").convert("RGB")
        current = {r["key"]: r for r in records if r["normalization"] == norm and r["body_px"] == body}
        if kind == "specimens":
            panel_width = (source.width - 30) // 2
            panel_height = (source.height - 90) // math.ceil(len(roster) / 2)
        else:
            panel_width = 600
            heights = [math.ceil(max(current[key]["prose_layout"]["nominal_block_height_px"]
                                    for key in roster[i:i + 2]) + 105)
                       for i in range(0, len(roster), 2)]
        for key in selected:
            row, col = divmod(roster.index(key), 2)
            x = 20 + col * panel_width
            if kind == "specimens":
                y, height = 85 + row * panel_height, panel_height - 24
            else:
                y, height = 85 + sum(heights[:row]), heights[row] - 20
            panel = source.crop((x, y, x + panel_width - 10, y + height))
            bbox = ImageChops.difference(panel, Image.new("RGB", panel.size, "white")).getbbox()
            panels[norm, key] = (panel, bbox)
    width = max(box[2] for _, box in panels.values()) + 14
    row_heights = [max(panels[norm, key][0].height for norm in ("median26", "median36")) + 12
                   for key in selected]
    canvas = Image.new("RGB", (2 * width + 36, 102 + sum(row_heights)), "white")
    draw = ImageDraw.Draw(canvas)
    revision = next(r["name"] for r in records if r["key"] == "current_natural").removesuffix(" natural")
    label(draw, (14, 10), f"{revision} | {body} px | {kind} comparisons", 21)
    label(draw, (14, 39), "Native-pixel crops; no resizing. Both normalizations retained. Reading performance unmeasured.", 13)
    for col, norm in enumerate(("median26", "median36")):
        x = 14 + col * (width + 8)
        label(draw, (x, 69), norm, 17)
        y = 100
        for key, height in zip(selected, row_heights):
            panel = panels[norm, key][0]
            canvas.paste(panel.crop((0, 0, min(width, panel.width), panel.height)), (x, y))
            y += height
    name = f"{prefix}_{kind}_{body}.png"
    canvas.save(OUT / name, optimize=True)
    return {"file": name, "kind": kind, "body_px": body, "keys": list(selected),
            "normalizations": ["median26", "median36"], "resized": False,
            "dimensions": list(canvas.size), "sha256": sha(OUT / name)}


def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, default=OUT)
    OUT = parser.parse_args().directory.resolve()
    records = json.loads((OUT / "metrics.json").read_text())
    summaries = []
    for row in records:
        summary = {k: v for k, v in row.items() if k not in ("characters", "prose_layout")}
        summary["prose_layout"] = {k: v for k, v in row["prose_layout"].items() if k != "lines"}
        summaries.append(summary)
    (OUT / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n")
    flat = []
    for row in summaries:
        record = {k: v for k, v in row.items() if k not in ("texts", "prose_layout")}
        for name, values in row["texts"].items():
            for field, value in values.items():
                record[f"{name}_{field}"] = json.dumps(value) if isinstance(value, list) else value
        for field, value in row["prose_layout"].items():
            record[f"wrapped_prose_{field}"] = json.dumps(value) if isinstance(value, list) else value
        flat.append(record)
    with (OUT / "summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)

    original = json.loads((ROOT / "evidence/comparators/render_receipts.json").read_text())
    receipts = json.loads((OUT / "render_receipts.json").read_text())
    def key(row):
        return row["figure"], row["key"], row.get("text", "prose")
    prior = {key(row): row for row in original["rows"]}
    stable = [row for row in receipts["rows"] if not row["key"].startswith("current")]
    assert all(row == prior[key(row)] for row in stable)
    figures = {}
    for row in receipts["rows"]:
        totals = figures.setdefault(row["figure"], {"frames": 0, "boundary_ink_frames": 0})
        totals["frames"] += 1
        totals["boundary_ink_frames"] += int(row["edge_ink"])
    rendering = {"frames": len(receipts["rows"]), "boundary_ink_frames": receipts["edge_ink_rows"],
                 "unchanged_frozen_and_control_receipts": len(stable),
                 "unchanged_receipts_equal_reviewed_R550_run": True, "figures": figures,
                 "full_receipts_sha256": sha(OUT / "render_receipts.json")}
    (OUT / "render_summary.json").write_text(json.dumps(rendering, indent=2) + "\n")

    panels = [compact_panels(records, "specimens", body) for body in (14, 18)]
    panels.append(compact_panels(records, "prose", 14))
    panels.extend(compact_panels(records, kind, body, ("current_equal", "current_natural"), "review_current")
                  for kind in ("specimens", "prose") for body in (14, 18))
    (OUT / "panels.json").write_text(json.dumps(panels, indent=2) + "\n")
    manifest = {"raw_metrics": {"file": "metrics.json", "bytes": (OUT / "metrics.json").stat().st_size,
                                "sha256": sha(OUT / "metrics.json"), "retention": "local reproducible raw data"},
                "readable_summaries": [{"file": name, "bytes": (OUT / name).stat().st_size, "sha256": sha(OUT / name)}
                                       for name in ("summary.json", "summary.csv", "inputs.json", "render_summary.json")],
                "conditions": len(records), "numerical_values_changed": False,
                "omitted_from_summary": ["per-character metrics", "per-wrapped-line text and bounds"],
                "compression_or_obfuscation": False}
    (OUT / "DATA_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for path in OUT.glob("*.png"):
        with Image.open(path) as image:
            image.verify()
    print(json.dumps({"conditions": len(records), "frames": rendering["frames"],
                      "boundary_ink": rendering["boundary_ink_frames"], "panels": panels}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Comparator review artifacts: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
