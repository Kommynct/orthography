"""Reproduce one local filled-outline edit from the frozen SVG."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from svg_inventory import ROOT, SVGInventory, tag, write_svg

inv=SVGInventory(ROOT/"baseline/R545.svg")
p=inv.groups["s"].find(tag("path"))
d=p.attrib["d"]
replacements={
    "Q109.639749 39.578 126.815468 95.572Q143.991186 151.567 143.991186 256.199":
    "Q105.639749 39.578 115.815468 95.572Q129.991186 151.567 129.991186 256.199",
    "H143.618046Q142.497962 410.695 126.068525 460.559Q109.639749 510.422 84.622122 510.422":
    "H129.618046Q128.497962 410.695 115.068525 460.559Q105.639749 510.422 84.622122 510.422",
    "Q290.734053 510.422 274.118046 460.559Q257.502038 410.695 256.755095 320.777":
    "Q294.734053 510.422 285.118046 460.559Q271.502038 410.695 270.755095 320.777",
    "H256.381954Q256.381954 151.567 273.557673 95.572Q290.734053 39.578 323.965407 39.578":
    "H270.381954Q270.381954 151.567 284.557673 95.572Q294.734053 39.578 323.965407 39.578"}
for old,new in replacements.items():
    if d.count(old)!=1: raise ValueError("Expected exact unique s segment")
    d=d.replace(old,new)
p.set("d",d)
inv.root.set("data-revision","T001")
write_svg(inv.tree,ROOT/"trials/T001_s_waists.svg")
