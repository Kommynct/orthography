"""T008 reverses one contour without moving its geometric locus."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import BASE, SVGInventory, tag, write_svg
from fontTools.pens.areaPen import AreaPen
from fontTools.svgLib.path import parse_path

OUT=ROOT/'trials/T008'
PARENT=ROOT/'accepted/R550.svg'
TRIAL=OUT/'T008_joined8.svg'

def main():
    inv=SVGInventory(PARENT)
    p=inv.groups['8'].find(tag('path'))
    original=p.attrib['d']
    first,rest=original.split('Z',1)
    expected='M26 410C26 175 73.62105 -38 200 -38C326.37895 -38 374 175 374 410H308.97895C308.97895 190 266.85263 42 200 42C133.14737 42 91.02105 190 91.02105 410H26'
    if first!=expected: raise ValueError('Unexpected parent cup contour')
    reverse='M26 410H91.02105C91.02105 190 133.14737 42 200 42C266.85263 42 308.97895 190 308.97895 410H374C374 175 326.37895 -38 200 -38C73.62105 -38 26 175 26 410Z'
    p.set('d',reverse+rest)
    inv.root.set('data-revision','T008 joined 8 trial')
    inv.root.find(tag('title')).text='T008 joined 8 trial; unaccepted'
    write_svg(inv.tree,TRIAL)
    after=SVGInventory(TRIAL)
    changed=[c for c in BASE if inv.path_hashes[c]!=after.path_hashes[c]]
    if changed!=['8'] or inv.bounds!=after.bounds or inv.mapping!=after.mapping or inv.bars!=after.bars or inv.advances!=after.advances or inv.origins!=after.origins:
        raise ValueError('T008 scope changed')
    areas={}
    for name,d in [('parent',original),('trial',after.groups['8'].find(tag('path')).attrib['d'])]:
        values=[]
        for contour in re.split(r'(?=M)',d):
            if not contour: continue
            a=AreaPen();parse_path(contour,a);values.append(a.value)
        areas[name]=values
    receipt={'parent_sha256':inv.sha256,'candidate_sha256':after.sha256,'changed_base_labels':changed,
        'all_bounds_equal':True,'mapping_equal':True,'case_equal':True,'layout_equal':True,
        'signed_contour_areas':areas,'area_caution':'Signed contour sums are not filled-union area for overlapping contours.'}
    (OUT/'edit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))

if __name__=='__main__':
    try: main()
    except Exception as e:
        print('T008: '+str(e).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
