"""Move h's lower walls together, preserving straight wall thickness."""
from pathlib import Path
import json
import sys
import numpy as np
from fontTools.pens.areaPen import AreaPen
from fontTools.svgLib.path import parse_path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import BASE,SVGInventory,tag,write_svg
OUT=Path(__file__).resolve().parent

def area(d):
    pen=AreaPen();parse_path(d,pen);return pen.value

def curve_x_at_y(y,x0,x2,y1,y2):
    a=119-2*y1+y2;b=2*(y1-119);c=119-y
    roots=np.roots([a,b,c]);t=next(float(v.real) for v in roots if abs(v.imag)<1e-9 and -1e-9<=v.real<=1+1e-9)
    return x0+(x2-x0)*t*t

def main():
    inv=SVGInventory(ROOT/'accepted/R554.svg');p=inv.groups['h'].find(tag('path'));old=p.attrib['d'];new=old
    changes=[('M86 -38V119Q86 180','M73 -38V119Q73 180'),('Q314 180 314 119V-38Z','Q327 180 327 119V-38Z'),('M151 27H249V119Q249 185','M138 27H262V119Q262 185'),('Q151 185 151 119Z','Q138 185 138 119Z')]
    for before,after in changes:
        if new.count(before)!=1:raise ValueError('Unexpected h source fragment '+before)
        new=new.replace(before,after)
    p.set('d',new);inv.root.set('data-revision','T010 h enclosure trial');inv.root.find(tag('title')).text='T010 wider lower h enclosure; unaccepted'
    path=OUT/'T010_h_enclosure.svg';write_svg(inv.tree,path);after=SVGInventory(path)
    changed=[c for c in BASE if after.path_hashes[c]!=inv.path_hashes[c]]
    if changed!=['h'] or after.bounds!=inv.bounds or after.mapping!=inv.mapping or after.bars!=inv.bars or after.advances!=inv.advances or after.origins!=inv.origins:raise ValueError('Unexpected scope or layout change')
    measurements={}
    for name,d,outerx,innerx in [('R554',old,86,151),('T010',new,73,138)]:
        outer,inner=d.split('Z',1);inner=inner.rstrip('Z')+'Z'
        horizontal=[curve_x_at_y(y,innerx,168,185,220)-curve_x_at_y(y,outerx,105,180,233) for y in np.linspace(119,220,1001)]
        measurements[name]={'signed_outer_area':area(outer+'Z'),'signed_counter_area':area(inner),'filled_area':abs(area(d)),'straight_counter_width':400-2*innerx,'straight_sidewall_width':innerx-outerx,'lower_outer_width':400-2*outerx,'horizontal_curved_wall_min':min(horizontal),'horizontal_curved_wall_max':max(horizontal),'wall_measure_note':'1001 horizontal sections y119..220; not perpendicular normal thickness'}
    receipt={'parent_sha256':inv.sha256,'trial_sha256':after.sha256,'changed_base_labels':changed,'bounds_layout_case_mapping_unchanged':True,'h_bounds':after.bounds['h'],'measurements':measurements,'fragments':changes}
    (OUT/'geometry.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print('T010-build: '+str(error).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
