"""Render stored pair witnesses at the same native cell size; no score fusion or geometry fitting."""
import argparse
import html
import json
import math
from pathlib import Path

IDENTITIES=set('abcdefghijklmnopqrstuvwxyz0123456789')


def path_data(contours):
    def coords(point):
        if len(point)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in point):raise ValueError('invalid cubic coordinate')
        return ' '.join(format(v,'.17g') for v in point)
    parts=[]
    for contour in contours:
        if len(contour)<2 or any(len(k)!=3 for k in contour):raise ValueError('invalid cubic knot')
        parts.append('M '+coords(contour[0][0]))
        for i,k in enumerate(contour):
            q=contour[(i+1)%len(contour)]
            parts.append('C '+coords(k[1])+' '+coords(q[2])+' '+coords(q[0]))
        parts.append('Z')
    return ' '.join(parts)


def alphabet_path(candidate):
    paths=sorted(p for p in candidate.glob('alphabet*.json') if p.is_file())
    if not paths:return None
    if len(paths)!=1:raise ValueError('ambiguous candidate alphabet geometry')
    return paths[0]


def render(candidate,destination):
    path=alphabet_path(candidate)
    if path is None:return False
    j=json.loads(path.read_text())
    w,h=j['layout']
    if set(j['mapping'])!=IDENTITIES or not all(isinstance(v,(int,float)) and math.isfinite(v) and 0<v<=256 for v in (w,h)):
        raise ValueError('invalid alphabet layout')
    audit=json.loads((candidate/'independent.json').read_text())
    rows=[]
    for scale,info in audit.get('optical',{}).items():
        rows.extend((f'aligned optical {scale}',pair[0],pair[1],v) for pair,v in info.get('closest',[])[:5])
    for mode,info in audit.get('shape',{}).items():
        if mode in ('dominant','half_satellites','upright'):
            rows.extend((mode,a,b,v) for a,b,v in info.get('worst',[])[:5])
    if (candidate/'whole_summary.json').is_file():
        whole=json.loads((candidate/'whole_summary.json').read_text())
        rows.extend(('whole outline',pair[0],pair[1],v) for pair,v in whole.get('worst',[])[:5])
    if not rows:return False
    scale=min(5,65/w,100/h);cw,ch=w*scale,h*scale;rh=max(ch+30,70);width=580;height=40+len(rows)*rh
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><text x="16" y="24" font-family="sans-serif" font-size="15">Stored diagnostic witnesses, not human confusion rates</text>']
    for i,(label,a,b,value) in enumerate(rows):
        if a not in IDENTITIES or b not in IDENTITIES or not math.isfinite(value):raise ValueError('invalid witness')
        y=36+i*rh
        parts.append(f'<text x="16" y="{y+22}" font-family="sans-serif" font-size="13">{html.escape(label)}: {value:.5g}</text>')
        for x,c in ((300,a),(440,b)):
            d=path_data(j['mapping'][c])
            parts.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="none" stroke="#aaa"/><g transform="translate({x} {y}) scale({cw} {ch})"><path d="{d}" fill-rule="evenodd" fill="black"/></g><text x="{x+cw/2}" y="{y+ch+15}" font-family="monospace" text-anchor="middle" font-size="12">{c}</text>')
    parts.append('</svg>')
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text('\n'.join(parts)+'\n')
    return True


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
    if not render(a.candidate,a.destination):raise SystemExit('no stored pair witnesses')
