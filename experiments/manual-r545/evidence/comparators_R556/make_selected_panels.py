"""Present the declared R556 controls and verify the prior snapshot receipts."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image
from compare_controls import roster, specimen_figure
from svg_inventory import SVGInventory

KEYS = ("current_natural", "R545_natural", "nimbus", "roboto",
        "liberation_sans", "liberation_serif", "source_serif_20")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    snapshot = json.loads((OUT / "SNAPSHOT.json").read_text())
    source = ROOT / snapshot["source"]
    if sha(source) != snapshot["source_sha256"]:
        raise ValueError("Accepted R556 source differs from the confirmed snapshot")
    records = json.loads((OUT / "metrics.json").read_text())
    selected = [row for row in roster(source) if row[0] in KEYS]
    selected_records = [row for row in records if row["key"] in KEYS]
    receipts, panels = [], []
    for norm in ("median26", "median36"):
        path = OUT / f"selected_controls_{norm}_18.png"
        receipts.extend(specimen_figure(selected, selected_records, norm, 18, path))
        with Image.open(path) as image:
            size = list(image.size)
            image.verify()
        panels.append({"file": path.name, "normalization": norm, "body_px": 18,
                       "keys": list(KEYS), "sha256": sha(path), "bytes": path.stat().st_size,
                       "dimensions": size, "renderer": "compare_controls.specimen_figure",
                       "presentation_subset_only": True, "glyph_fitting_or_resizing": False})
    (OUT / "selected_panels.json").write_text(json.dumps({
        "source_sha256": snapshot["source_sha256"], "panels": panels,
        "render_receipts": receipts, "boundary_ink_frames": sum(r["edge_ink"] for r in receipts)
    }, indent=2) + "\n")

    prior_dir = ROOT / snapshot["reference_snapshot"]
    old_receipts = json.loads((prior_dir / "render_receipts.json").read_text())
    new_receipts = json.loads((OUT / "render_receipts.json").read_text())
    def key(row):
        return row["figure"], row["key"], row.get("text", "prose")
    prior_by_key = {key(row): row for row in old_receipts["rows"]}
    unchanged = [row for row in new_receipts["rows"] if not row["key"].startswith("current")]
    if len(unchanged) != 220 or any(row != prior_by_key[key(row)] for row in unchanged):
        raise ValueError("Frozen/control receipts differ from reviewed T009/R554 snapshot")
    prior = json.loads((prior_dir / "metrics.json").read_text())
    def metric_key(row):
        return row["key"], row["normalization"], row["body_px"]
    old_metrics = {metric_key(row): row for row in prior}
    stable_metrics = [row for row in records if not row["key"].startswith("current")]
    if any(row != old_metrics[metric_key(row)] for row in stable_metrics):
        raise ValueError("Frozen/control metrics differ from reviewed T009/R554 snapshot")
    deltas = []
    for current in records:
        if not current["key"].startswith("current"):
            continue
        old = old_metrics[metric_key(current)]
        old_chars = {c["label"]: c for c in old["characters"]}
        deltas.append({"key": current["key"], "normalization": current["normalization"],
                       "body_px": current["body_px"],
                       "changed_character_bounds_or_advance": [c["label"] for c in current["characters"] if c != old_chars[c["label"]]],
                       "balanced_mean_advance_delta_px": current["mean_base36_advance_px"] - old["mean_base36_advance_px"],
                       "balanced_mean_ink_width_delta_px": current["mean_base36_ink_width_px"] - old["mean_base36_ink_width_px"],
                       "paragraph_advance_delta_px": current["texts"]["prose"]["advance_px"] - old["texts"]["prose"]["advance_px"],
                       "paragraph_wrap_count_before_after": [old["prose_layout"]["line_count"], current["prose_layout"]["line_count"]],
                       "paragraph_nominal_height_before_after": [old["prose_layout"]["nominal_block_height_px"], current["prose_layout"]["nominal_block_height_px"]],
                       "paragraph_actual_ink_height_before_after": [old["prose_layout"]["ink_height_px"], current["prose_layout"]["ink_height_px"]]})
    before = SVGInventory(ROOT / "accepted/R554.svg", "natural")
    after = SVGInventory(source, "natural")
    changed_paths = [c for c in before.path_hashes if before.path_hashes[c] != after.path_hashes[c]]
    proof = {"reference_geometry": "R554", "reference_snapshot": snapshot["reference_snapshot"],
             "reference_snapshot_source_sha256": prior[0]["source_sha256"],
             "accepted_R554_sha256": before.sha256, "current_revision": "R556",
             "current_svg_sha256": after.sha256, "changed_base_paths": changed_paths,
             "unchanged_frozen_control_receipts": len(unchanged),
             "unchanged_frozen_control_metric_conditions": len(stable_metrics),
             "current_conditions": deltas}
    (OUT / "relative_to_R554.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"selected_panels": [p["file"] for p in panels],
                      "selected_frames": len(receipts), "unchanged_control_frames": len(unchanged),
                      "changed_base_paths": changed_paths, "current_conditions": len(deltas)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("R556 comparator review: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
