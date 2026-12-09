"""Record T009 dimensional differences and unchanged control receipts."""
import json
import hashlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]


def main():
    parent_dir = ROOT / "evidence/comparators_R553"
    old = json.loads((parent_dir / "render_receipts.json").read_text())
    new = json.loads((OUT / "render_receipts.json").read_text())
    def key(row):
        return row["figure"], row["key"], row.get("text", "prose")
    lookup = {key(row): row for row in old["rows"]}
    stable = [row for row in new["rows"] if not row["key"].startswith("current")]
    assert all(row == lookup[key(row)] for row in stable)
    current = json.loads((OUT / "metrics.json").read_text())
    prior = json.loads((parent_dir / "metrics.json").read_text())
    rows = []
    for c in current:
        if not c["key"].startswith("current"):
            continue
        p = next(r for r in prior if (r["key"], r["normalization"], r["body_px"]) ==
                 (c["key"], c["normalization"], c["body_px"]))
        oldchars = {r["label"]: r for r in p["characters"]}
        newchars = {r["label"]: r for r in c["characters"]}
        rows.append({"key": c["key"], "normalization": c["normalization"], "body_px": c["body_px"],
                     "changed_character_geometry_or_advance": [label for label in newchars if newchars[label] != oldchars[label]],
                     "balanced_mean_advance_delta_px": c["mean_base36_advance_px"] - p["mean_base36_advance_px"],
                     "balanced_mean_ink_width_delta_px": c["mean_base36_ink_width_px"] - p["mean_base36_ink_width_px"],
                     "paragraph_advance_delta_px": c["texts"]["prose"]["advance_px"] - p["texts"]["prose"]["advance_px"],
                     "paragraph_wrap_count_before_after": [p["prose_layout"]["line_count"], c["prose_layout"]["line_count"]],
                     "paragraph_nominal_height_before_after": [p["prose_layout"]["nominal_block_height_px"], c["prose_layout"]["nominal_block_height_px"]],
                     "paragraph_actual_ink_height_before_after": [p["prose_layout"]["ink_height_px"], c["prose_layout"]["ink_height_px"]]})
    proof = {"parent_svg_sha256": "e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2",
             "trial_svg_sha256": "5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710",
             "frozen_control_receipts_equal_R553": len(stable), "current_conditions": rows}
    (OUT / "relative_to_R553.json").write_text(json.dumps(proof, indent=2) + "\n")
    promotion_file = OUT.parent / "PROMOTION.json"
    if promotion_file.exists():
        promotion = json.loads(promotion_file.read_text())
        trial = OUT.parent / "T009_p_foot.svg"
        accepted = ROOT / "accepted" / (promotion["accepted_revision"] + ".svg")
        def canonical(element):
            if element.tag.rsplit("}", 1)[-1] in ("title", "desc", "metadata"):
                return None
            attributes = sorted((k, v) for k, v in element.attrib.items() if k != "data-revision")
            children = [value for child in element if (value := canonical(child)) is not None]
            return element.tag, attributes, (element.text or "").strip(), children
        trial_hash = hashlib.sha256(trial.read_bytes()).hexdigest()
        accepted_hash = hashlib.sha256(accepted.read_bytes()).hexdigest()
        equal = canonical(ET.parse(trial).getroot()) == canonical(ET.parse(accepted).getroot())
        assert trial_hash == promotion["trial_sha256"]
        assert accepted_hash == promotion["accepted_svg_sha256"] and equal
        (OUT / "promotion_check.json").write_text(json.dumps({
            "trial_sha256": trial_hash, "accepted_revision": promotion["accepted_revision"],
            "accepted_sha256": accepted_hash, "geometry_and_layout_tree_equal": equal,
            "ignored": ["data-revision", "title", "desc", "metadata", "XML formatting whitespace"],
            "rendering_repeated": False, "root_native_check_count": promotion["native_promotion_checks"]
        }, indent=2) + "\n")
    print(json.dumps({"invariant_receipts_R553": len(stable), "current_conditions": len(rows)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("T009 parent comparison: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
