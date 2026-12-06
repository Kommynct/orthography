"""Layout-correct vector diagnostics; exact monospaced cell advance in every view."""
import json,sys,math
from pathlib import Path
import numpy as np,cairosvg
from xml.sax.saxutils import escape
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'orthography_phase58'));import outline58 as O
SPEC=('quick nymph bugs vex fjord waltz','0123456789')
ORDER='abcdefghijklmnopqrstuvwxyz0123456789'
def render(path,show_case=False):
    order=ORDER if not show_case else ORDER[:26]+ORDER[:26].upper()+ORDER[26:]
    spec=SPEC if not show_case else (SPEC[0],SPEC[0].upper(),SPEC[1])
    j=json.loads(path.read_text());w,h=j['layout'];mapping={c:[np.asarray(q) for q in g] for c,g in j['mapping'].items()};bar=j.get('overline',[.13,.055,.87,.105]);d={c:' '.join('M '+' '.join(map(str,z[0,0]))+' '+' '.join('C '+' '.join(map(str,O.edge(z,i)[1:].ravel())) for i in range(len(z)))+' Z' for z in g) for c,g in mapping.items()};ratio=w/h
    def glyph(c,x,y,size):
        if c==' ':return ''
        x1,y1,x2,y2=bar
        return f'<g transform="translate({x} {y}) scale({size*ratio} {size})"><path d="{d[c.lower()]}" fill-rule="evenodd"/>'+ (f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}"/>' if c.isupper() else '')+'</g>'
    def write(kind,ww,hh,body):
        p=path.with_name(kind+path.stem.removeprefix('alphabet')+'_layout_correct.svg');p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{math.ceil(ww)}" height="{math.ceil(hh)}"><rect width="100%" height="100%" fill="white"/>{body}</svg>');cairosvg.svg2png(url=str(p),write_to=str(p.with_suffix('.png')))
    size=64;col=max(64,size*ratio+16);body=''
    for i,c in enumerate(order):
        x=i%13*col;y=i//13*88;body+=glyph(c,x+(col-size*ratio)/2,y+2,size)+f'<text x="{x+col/2}" y="{y+83}" font-size="14" font-family="sans-serif" text-anchor="middle">{escape(c)}</text>'
    write('alphabet',col*13,88*math.ceil(len(order)/13),body);size=42;body=''
    for i,line in enumerate(spec):
        for k,c in enumerate(line):body+=glyph(c,8+k*size*ratio,8+i*size,size)
    write('specimen',16+max(map(len,spec))*size*ratio,16+len(spec)*size,body)
    text='the quick brown fox jumps over the lazy dog 0123456789';body='';y=8
    for size in (12,18,24,32):
        for k,c in enumerate(text):body+=glyph(c,8+k*size*ratio,y,size)
        y+=size+8
    write('native',16+len(text)*32*ratio,y,body)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('paths',nargs='+',type=Path)
    parser.add_argument('--show-case',action='store_true')
    args=parser.parse_args()
    for p in args.paths:render(p,args.show_case)
