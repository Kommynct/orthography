"""Carry one reviewed base edit forward, retaining current inventory and case policy."""
import argparse
import json
import sys
from pathlib import Path
from svg_inventory import SVGInventory, tag, write_svg
from derive_case import apply as derive_case


if __name__=="__main__":
    try:
        p=argparse.ArgumentParser();p.add_argument("parent",type=Path);p.add_argument("trial",type=Path)
        p.add_argument("label");p.add_argument("output",type=Path);p.add_argument("--revision",required=True)
        a=p.parse_args();parent=SVGInventory(a.parent);trial=SVGInventory(a.trial);c=a.label
        if parent.mapping!=trial.mapping:raise ValueError("Mapping change is not authorized")
        parent.groups[c].find(tag("path")).set("d",trial.groups[c].find(tag("path")).attrib["d"])
        for key in ("data-natural-origin-x","data-natural-advance"):
            parent.groups[c].set(key,trial.groups[c].attrib[key])
        parent.root.set("data-revision",a.revision)
        parent.root.find(tag("title")).text=a.revision+" neutral inventory, editable filled paths"
        write_svg(parent.tree,a.output)
        result=SVGInventory(a.output)
        case_changes=derive_case(result) if parent.root.attrib.get("data-case-policy")=="width-following-overline-v1" else []
        write_svg(result.tree,a.output)
        print(json.dumps({"label":c,"revision":a.revision,"case_updates_from_existing_rule":case_changes}))
    except Exception as e:
        print("apply-trial: "+str(e).replace("\n"," "),file=sys.stderr);raise SystemExit(2)
