"""Apply the accepted generic width-following overline to SVG rectangles."""
import argparse
import json
import sys
from pathlib import Path
from svg_inventory import SVGInventory, tag, write_svg

INSET = 7.32631578947368


def apply(inv):
    changes=[]
    for g in inv.root.find(tag("defs")).findall(tag("g")):
        if "data-upper-label" not in g.attrib: continue
        c=g.attrib["data-upper-label"]; b=inv.bounds[c.lower()];rect=g.find(tag("rect"))
        before={k:float(v) for k,v in rect.attrib.items()}
        values={"x":b[0]+INSET,"width":b[2]-b[0]-2*INSET}
        for k,v in values.items():
            if abs(v-before[k])>1e-9:rect.set(k,repr(v))
        after={k:float(v) for k,v in rect.attrib.items()}
        if before!=after:changes.append({"label":c,"before":before,"after":after})
    inv.root.set("data-case-policy","width-following-overline-v1")
    return changes


if __name__=="__main__":
    try:
        p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path)
        p.add_argument("--revision",required=True);a=p.parse_args();inv=SVGInventory(a.source)
        changes=apply(inv);inv.root.set("data-revision",a.revision)
        inv.root.find(tag("title")).text=a.revision+" neutral inventory, editable filled paths"
        write_svg(inv.tree,a.output);print(json.dumps(changes))
    except Exception as e:
        print("derive-case: "+str(e).replace("\n"," "),file=sys.stderr);raise SystemExit(2)
