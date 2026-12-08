from pathlib import Path
import hashlib
import json
import random
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from svg_inventory import BASE, SVGInventory, chart, label, paste_line, tag, write_svg

OUT = ROOT / 'trials'
ORIGINAL = ROOT / 'baseline/R545.svg'
TRIAL = OUT / 'T002_i_foot.svg'


def debruijn(k, n):
    a, result = [0] * (k * n), []
    def visit(t, p):
        if t > n:
            if n % p == 0:
                result.extend(a[1:p+1])
        else:
            a[t] = a[t-p]
            visit(t+1, p)
            for j in range(a[t-p]+1, k):
                a[t] = j
                visit(t+1, t)
    visit(1, 1)
    return ''.join(BASE[i] for i in result) + BASE[0] * (n-1)


def edit():
    tree = ET.parse(ORIGINAL)
    root = tree.getroot()
    root.set('data-revision', 'T002 i foot minus 48 units')
    g = next(g for g in root.find(tag('defs')).findall(tag('g')) if g.attrib.get('data-label') == 'i')
    path = g.find(tag('path'))
    assert path.attrib['d'] == 'M374 -37.999V680.473H295.7V45.52H26V-37.999H374Z'
    path.set('d', 'M326 -37.999V680.473H247.7V45.52H26V-37.999H326Z')
    g.set('data-natural-advance', '352.0')
    write_svg(tree, TRIAL)


def rivals(mode, body, phase=(.375,.25)):
    old, new = SVGInventory(ORIGINAL, mode), SVGInventory(TRIAL, mode)
    canvas = Image.new('RGB', (1360, 950), 'white')
    d = ImageDraw.Draw(canvas)
    label(d, (20, 12), f'T002 | every base rival | {body}px | {mode} layout', 23)
    label(d, (20, 46), 'Each cell: R545 above, T002 below. Fixed reference, origins, baselines; no optical alignment.', 16)
    for n, c in enumerate(BASE):
        row, col = divmod(n, 8)
        x, y = 18 + 168 * col, 86 + row * 160
        label(d, (x, y), c, 17)
        text = 'i' + c + 'i ' + c + 'i' + c
        paste_line(canvas, old, text, x, y+70, body=body, phase=phase)
        paste_line(canvas, new, text, x, y+135, body=body, phase=phase)
    label(d, (20, 911), f'Clear native raster, phase{phase}. Labels are neutral identities.', 14)
    canvas.save(OUT / f'T002_rivals_{mode}_{body}_phase{phase[0]}_{phase[1]}.png')


def focus():
    texts = ['ilil lili zizi iziz', 'itit i1i1 ipip i7i7', 'ii iii iiiii iiiiiiii', 'iIiI IiIi IIIIIIII', 'lIlI IlIl tItI 1I1I', 'pIpI I7I7 ziIZ iLIz']
    conditions = [(18, (.375,.25), 0), (24, (.375,.25), 0)] + [(14, p, 0) for p in [(0,0),(.375,.25),(.5,.5),(.75,.75)]] + [(14,(.375,.25),.65)]
    for body, phase, sigma in conditions:
        canvas = Image.new('RGB', (1400, 1240), 'white')
        d = ImageDraw.Draw(canvas)
        label(d, (20, 10), 'T002 | i-family and retained overline | native conditions', 25)
        label(d, (20, 50), f'{body}px; phase{phase}; sigma{sigma}. R545 above, T002 below for each string.', 18)
        for mi, mode in enumerate(['equal', 'natural']):
            old,new = SVGInventory(ORIGINAL,mode), SVGInventory(TRIAL,mode)
            label(d,(20+mi*690,85),mode,18)
            for n,text in enumerate(texts):
                x,y = 20+mi*690, 120+n*180
                label(d,(x,y),text,15)
                paste_line(canvas,old,text,x,y+70,body=body,phase=phase,sigma=sigma)
                paste_line(canvas,new,text,x,y+135,body=body,phase=phase,sigma=sigma)
        canvas.save(OUT/f'T002_focus_{body}_phase{phase[0]}_{phase[1]}_sigma{sigma}.png')


def sequences():
    pair = debruijn(36,2)
    rng = random.Random(545)
    mixed = []
    for _ in range(5):
        items = list(BASE)
        rng.shuffle(items)
        mixed.extend(items)
    mixed = ''.join(mixed)
    chunks, start, i = [], 0, 0
    while start < len(mixed):
        n = [3,5,7,11][i%4]
        chunks.append(mixed[start:start+n]); start += n; i += 1
    data = {'ordered_pairs':pair,'mixed_chunks':chunks,'seed':545,'coverage':'Pair stream contains all1296 ordered36-base pairs. Render wraps keep one-symbol overlap; mixed stream contains each identity five times.'}
    (OUT/'T002_sequences.json').write_text(json.dumps(data,indent=2)+'\n')
    lines = [pair[i:i+33] for i in range(0,len(pair)-1,32)]
    for mode in ['equal','natural']:
        old,new = SVGInventory(ORIGINAL,mode), SVGInventory(TRIAL,mode)
        for page in range(3):
            rows=lines[page*14:(page+1)*14]
            if not rows: continue
            canvas=Image.new('RGB',(1300,1140),'white');d=ImageDraw.Draw(canvas)
            label(d,(20,12),f'T002 | balanced ordered pairs | {mode},18px | page{page+1}',24)
            label(d,(20,48),'R545 left, T002 right. Continuous pair stream wraps with one-symbol overlap.',16)
            for row,text in enumerate(rows):
                y=110+row*70
                paste_line(canvas,old,text,20,y,body=18)
                paste_line(canvas,new,text,670,y,body=18)
            canvas.save(OUT/f'T002_pairs_{mode}_{page+1}.png')
        canvas=Image.new('RGB',(1300,1000),'white');d=ImageDraw.Draw(canvas)
        label(d,(20,12),f'T002 | variable-length balanced chunks | {mode},18px',24)
        label(d,(20,48),'R545 left, T002 right. Each neutral identity occurs five times across the complete stream.',16)
        for row in range(0,len(chunks),3):
            text=' '.join(chunks[row:row+3]);y=115+(row//3)*80
            paste_line(canvas,old,text,20,y,body=18)
            paste_line(canvas,new,text,670,y,body=18)
        canvas.save(OUT/f'T002_mixed_{mode}.png')


def measure():
    old,new=SVGInventory(ORIGINAL,'natural'),SVGInventory(TRIAL,'natural')
    assert old.mapping==new.mapping and old.bars==new.bars
    changed=[c for c in BASE if old.path_hashes[c]!=new.path_hashes[c]]
    assert changed==['i']
    area_old=78.3*718.472+(295.7-26)*83.519
    area_new=78.3*718.472+(247.7-26)*83.519
    bar=new.bars['I'];right=bar['x']+bar['width']
    result={'trial_sha256':new.sha256,'parent_sha256':old.sha256,'protocol_sha256':hashlib.sha256((OUT/'T002_protocol.md').read_bytes()).hexdigest(),'changed_labels':changed,'mapping_unchanged':True,'case_rectangles_unchanged':True,'i_bounds_before':old.bounds['i'],'i_bounds_after':new.bounds['i'],'i_area_before':area_old,'i_area_after':area_new,'i_area_change':area_new-area_old,'i_area_change_percent':100*(area_new/area_old-1),'i_width_before':348,'i_width_after':300,'i_width_change_percent':100*(300/348-1),'i_natural_advance_before':400,'i_natural_advance_after':352,'base36_mean_natural_advance_before':sum(old.advances[c] for c in BASE)/36,'base36_mean_natural_advance_after':sum(new.advances[c] for c in BASE)/36,'base36_mean_natural_advance_change':-48/36,'equal_advance_before_after':[400,400],'capital_I_bar_bounds':[bar['x'],right],'capital_I_bar_right_of_new_body':right-new.bounds['i'][2],'capital_I_bar_overhang_right_of_advance':right-new.advances['I'],'repeated_capital_I_bar_gap_before':400-bar['width'],'repeated_capital_I_bar_gap_after':352-bar['width'],'case_bar_gap_px_at18_before':(400-bar['width'])*18/600,'case_bar_gap_px_at18_after':(352-bar['width'])*18/600,'new_base_right_bearing':352-new.bounds['i'][2]}
    (OUT/'T002_measurements.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    edit();measure()
    chart(ORIGINAL,OUT/'T002_baseline_alphabet.png')
    chart(TRIAL,OUT/'T002_trial_alphabet.png')
    for mode in ['equal','natural']:
        for body in [18,24]: rivals(mode,body)
        for phase in [(0,0),(.375,.25),(.5,.5),(.75,.75)]: rivals(mode,14,phase)
    focus();sequences()
