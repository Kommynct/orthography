"""T009 changes one foot endpoint and applies the established generic case rule."""
from pathlib import Path
import json
import sys
from fontTools.pens.areaPen import AreaPen
from fontTools.svgLib.path import parse_path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import BASE,SVGInventory,tag,svg_bounds,write_svg
from derive_case import apply as derive_case
OUT=ROOT/'trials/T009'
PARENT=ROOT/'accepted/R553.svg'
TRIAL=OUT/'T009_p_foot.svg'

def area(d):
    pen=AreaPen();parse_path(d,pen);return abs(pen.value)

def main():
    inv=SVGInventory(PARENT);oldnatural=SVGInventory(PARENT,'natural')
    expected='e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2'
    if inv.sha256!=expected:raise ValueError('Parent differs')
    group=inv.groups['p'];path=group.find(tag('path'));d=path.attrib['d']
    if d.count('H374')!=1:raise ValueError('Foot endpoint differs')
    path.set('d',d.replace('H374','H344'))
    bounds=svg_bounds(path.attrib['d'])
    group.set('data-natural-advance',str(bounds[2]-bounds[0]+52))
    inv.root.set('data-revision','T009 p foot trial');inv.root.find(tag('title')).text='T009 isolated p foot; unaccepted'
    write_svg(inv.tree,TRIAL)
    interim=SVGInventory(TRIAL);case=derive_case(interim);write_svg(interim.tree,TRIAL)
    trial=SVGInventory(TRIAL);natural=SVGInventory(TRIAL,'natural')
    changed=[c for c in BASE if inv.path_hashes[c]!=trial.path_hashes[c]]
    if changed!=['p'] or inv.mapping!=trial.mapping or inv.origins!=trial.origins:raise ValueError('Scope mismatch')
    b0=inv.bars['P'];b1=trial.bars['P']
    receipt={'parent_sha256':inv.sha256,'trial_sha256':trial.sha256,'changed_base_labels':changed,'mapping_equal':True,
       'before_bounds':inv.bounds['p'],'after_bounds':trial.bounds['p'],'before_area':area(d),'after_area':area(path.attrib['d']),
       'foot_projection_before':374-273.26316,'foot_projection_after':344-273.26316,'stem_thickness':273.26316-209.15789,
       'foot_thickness':47.6363+38,'natural_advance_before':oldnatural.advances['p'],'natural_advance_after':natural.advances['p'],
       'natural_origin_before':oldnatural.origins['p'],'natural_origin_after':natural.origins['p'],
       'balanced_mean_advance_before':sum(oldnatural.advances[c] for c in BASE)/36,'balanced_mean_advance_after':sum(natural.advances[c] for c in BASE)/36,
       'case_updates':case,'P_marker_area_change_percent':100*(b1['width']*b1['height']/(b0['width']*b0['height'])-1)}
    (OUT/'geometry.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('T009: '+str(e).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
