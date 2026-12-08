"""Show a wide candidate under both inherited and globally wider equal controls."""
import argparse
import json
import sys
from pathlib import Path
from PIL import Image,ImageDraw
from svg_inventory import SVGInventory,BASE,FULL,label,paste_line


def render(parent,candidate,output):
    lines=["gggg gsgs gigi gtgt gbgb gkgk gwgw gxgx", "g3g5g8 gGgG GGGG iItT sS8 hHqQ",
           "quick nymph bugs vex fjord waltz", "QUICK NYMPH BUGS VEX FJORD WALTZ", "0123456789"]
    im=Image.new("RGB",(1660,1000),"white");d=ImageDraw.Draw(im)
    label(d,(20,15),"Wide-g control | parent above candidate | no geometry scaling or registration",24)
    measured=[]
    for col,(mode,advance) in enumerate((("equal",400),("equal",440),("natural",None))):
        x=20+550*col;old,new=SVGInventory(parent,mode),SVGInventory(candidate,mode)
        if advance:
            for inv in (old,new):inv.advances={c:advance for c in inv.advances}
        label(d,(x,62),"natural" if advance is None else f"equal {advance} for both inventories",17)
        for row,text in enumerate(lines):
            y=108+row*130;label(d,(x,y),text,11)
            paste_line(im,old,text,x,y+55,body=18);paste_line(im,new,text,x,y+101,body=18)
        label(d,(x,790),"14 px, native phase (.375,.25)",16)
        paste_line(im,old,lines[0],x,845,body=14);paste_line(im,new,lines[0],x,890,body=14)
        for role,inv in (("parent",old),("candidate",new)):
            b=inv.bounds["g"];measured.append({"mode":mode,"equal_advance":advance,"role":role,
              "g_repeat_extreme_ink_gap_units":inv.advances["g"]-(b[2]-b[0]),"g_advance_units":inv.advances["g"]})
    im.save(output)
    output.with_suffix(".json").write_text(json.dumps(measured,indent=2)+"\n")


if __name__=="__main__":
    try:
        p=argparse.ArgumentParser();p.add_argument("parent",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path)
        a=p.parse_args();render(a.parent,a.candidate,a.output)
    except Exception as e:
        print("width-control: "+str(e).replace("\n"," "),file=sys.stderr);raise SystemExit(2)
