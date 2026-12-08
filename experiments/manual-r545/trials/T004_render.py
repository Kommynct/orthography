from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import BASE, SVGInventory, chart, label, paste_line, tag, write_svg
from evaluate import compare

OUT=ROOT/'trials'
PARENT=OUT/'T004_parent.svg'
TRIAL=OUT/'T004_t_bar.svg'
CASE=OUT/'T004_t_bar_width_following_case.svg'


def edit():
    tree=ET.parse(PARENT);root=tree.getroot()
    root.set('data-revision','T004 t top bar minus48 units')
    group=next(g for g in root.find(tag('defs')).findall(tag('g')) if g.attrib.get('data-label')=='t')
    path=group.find(tag('path'))
    assert path.attrib['d']=='M169.29459 -37.999V599.971H26V680.473H374V599.971H230.70541V-37.999H169.29459Z'
    path.set('d','M169.29459 -37.999V599.971H50V680.473H350V599.971H230.70541V-37.999H169.29459Z')
    group.set('data-natural-origin-x','-24.0')
    group.set('data-natural-advance','352.0')
    write_svg(tree,TRIAL)
    inv=SVGInventory(TRIAL)
    root.set('data-revision','T004 t bar with width-following case, separate sensitivity')
    inset=33.32631578947368-26
    for g in root.find(tag('defs')).findall(tag('g')):
        if 'data-upper-label' not in g.attrib:continue
        c=g.attrib['data-upper-label'].lower();b=inv.bounds[c]
        bar=g.find(tag('rect'))
        bar.set('x',repr(b[0]+inset))
        bar.set('width',repr(b[2]-b[0]-2*inset))
    write_svg(tree,CASE)


def rivals(mode,body,phase):
    old,new=SVGInventory(PARENT,mode),SVGInventory(TRIAL,mode)
    im=Image.new('RGB',(1360,950),'white');d=ImageDraw.Draw(im)
    label(d,(20,12),f'T004 | all36 t neighbors | {mode}, {body}px, phase{phase}',23)
    label(d,(20,46),'R546 above, T004 below. Unchanged upright, height and stroke thickness.',16)
    for n,c in enumerate(BASE):
        row,col=divmod(n,8);x,y=18+168*col,86+160*row
        label(d,(x,y),c,17)
        text='t'+c+'t '+c+'t'+c
        paste_line(im,old,text,x,y+70,body=body,phase=phase)
        paste_line(im,new,text,x,y+135,body=body,phase=phase)
    im.save(OUT/f'T004_rivals_{mode}_{body}_phase{phase[0]}_{phase[1]}.png')


def focus(body,phase,sigma=0):
    texts=['t1t1 titi trtr','tptp t6t6 tztz','tt ttt ttttt tttttttt','tTtT TtTt TTTTTTTT','iT1T rTpT 6TzT']
    im=Image.new('RGB',(1500,1440),'white');d=ImageDraw.Draw(im)
    label(d,(20,12),f'T004 | targeted repeats and separate case sensitivity | {body}px phase{phase} sigma{sigma}',23)
    label(d,(20,47),'Each string: R546, T004 legacy mark, then T004 width-following mark. Bases identical in last two rows.',15)
    for col,mode in enumerate(['equal','natural']):
        x=20+col*745;label(d,(x,80),mode,18)
        versions=[SVGInventory(p,mode) for p in [PARENT,TRIAL,CASE]]
        for n,text in enumerate(texts):
            y=118+n*252;label(d,(x,y),text,15)
            for j,inv in enumerate(versions):paste_line(im,inv,text,x,y+70+j*67,body=body,phase=phase,sigma=sigma)
    im.save(OUT/f'T004_focus_{body}_phase{phase[0]}_{phase[1]}_sigma{sigma}.png')


def measure():
    old,new,follow=[SVGInventory(p,'natural') for p in [PARENT,TRIAL,CASE]]
    assert [c for c in BASE if old.path_hashes[c]!=new.path_hashes[c]]==['t']
    assert old.mapping==new.mapping and old.bars==new.bars
    assert new.path_hashes==follow.path_hashes
    area_old=348*80.502+(230.70541-169.29459)*(599.971+37.999)
    area_new=300*80.502+(230.70541-169.29459)*(599.971+37.999)
    record={'parent_revision':old.name,'parent_sha256':old.sha256,'trial_sha256':new.sha256,'case_sensitivity_sha256':follow.sha256,'protocol_sha256':hashlib.sha256((OUT/'T004_protocol.md').read_bytes()).hexdigest(),'changed_base_labels':['t'],'mapping_unchanged':True,'legacy_case_rectangles_unchanged':True,'base_identical_between_case_variants':True,'t_bounds_before':old.bounds['t'],'t_bounds_after':new.bounds['t'],'t_area_before':area_old,'t_area_after':area_new,'t_area_change':area_new-area_old,'t_area_change_percent':100*(area_new/area_old-1),'t_width_before_after':[348,300],'t_upright_width':230.70541-169.29459,'t_bar_thickness':80.502,'t_natural_origin_before_after':[0,-24],'t_natural_advance_before_after':[400,352],'equal_advance_before_after':[400,400],'mean36_natural_advance_before':sum(old.advances[c] for c in BASE)/36,'mean36_natural_advance_after':sum(new.advances[c] for c in BASE)/36,'bar_gap_before':400-old.bars['T']['width'],'legacy_bar_gap_after':352-new.bars['T']['width'],'width_following_bar_gap_after':352-follow.bars['T']['width'],'legacy_bar_left_bearing_after':new.bars['T']['x']-24,'legacy_bar_right_bearing_after':352-(new.bars['T']['x']+new.bars['T']['width']-24),'width_following_rule':'bar x=xMin+7.32631578947368; width=inkWidth-14.65263157894736; original y and height retained; all26 capitals; separate sensitivity only'}
    (OUT/'T004_measurements.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


def balanced_review():
    schedule=json.loads((OUT/'T002_sequences.json').read_text())
    (OUT/'T004_sequences.json').write_text(json.dumps(schedule,indent=2)+'\n')
    pair=schedule['ordered_pairs'];chunks=schedule['mixed_chunks']
    lines=[pair[i:i+33] for i in range(0,len(pair)-1,32)]
    for mode in ['equal','natural']:
        old,new=SVGInventory(PARENT,mode),SVGInventory(TRIAL,mode)
        for page in range(3):
            im=Image.new('RGB',(1300,1140),'white');d=ImageDraw.Draw(im)
            label(d,(20,12),f'T004 | balanced ordered pairs | {mode},18px | page{page+1}',24)
            label(d,(20,48),'R546 left, T004 right. T002 exact schedule; one-symbol overlap across rows.',16)
            for row,text in enumerate(lines[page*14:(page+1)*14]):
                y=110+row*70
                paste_line(im,old,text,20,y,body=18)
                paste_line(im,new,text,670,y,body=18)
            im.save(OUT/f'T004_pairs_{mode}_{page+1}.png')
        im=Image.new('RGB',(1300,1000),'white');d=ImageDraw.Draw(im)
        label(d,(20,12),f'T004 | variable-length balanced chunks | {mode},18px',24)
        label(d,(20,48),'R546 left, T004 right. T002 exact stream, each neutral identity five times.',16)
        for row in range(0,len(chunks),3):
            text=' '.join(chunks[row:row+3]);y=115+(row//3)*80
            paste_line(im,old,text,20,y,body=18)
            paste_line(im,new,text,670,y,body=18)
        im.save(OUT/f'T004_mixed_{mode}.png')


if __name__=='__main__':
    edit();measure()
    compare(PARENT,TRIAL,'t',OUT/'T004_evaluation')
    chart(PARENT,OUT/'T004_parent_alphabet.png')
    chart(CASE,OUT/'T004_width_following_case_alphabet.png')
    for mode in ['equal','natural']:
        for body in [18,24]:rivals(mode,body,(.375,.25))
        for phase in [(0,0),(.375,.25),(.5,.5),(.75,.75)]:rivals(mode,14,phase)
    for body in [18,24]:focus(body,(.375,.25))
    for phase in [(0,0),(.375,.25),(.5,.5),(.75,.75)]:focus(14,phase)
    focus(14,(.375,.25),.65)
    balanced_review()
