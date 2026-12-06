"""Render original sampled planar outlines without cubic fitting."""
import json,sys
from pathlib import Path
import cairosvg
import synth94g as G
Q=G.Q

def main(p):
    j=json.loads(p.read_text());body='';w=64;h=88;scale=64/Q.P
    for i,c in enumerate(Q.CH):
        z=Q.shape(j['mapping'][c]);d=''
        for poly in Q.parts(z):
            for ring in (poly.exterior,*poly.interiors):
                d+='M '+' L '.join(f'{x:.5f} {y:.5f}' for x,y in ring.coords)+' Z '
        x=i%13*w+(w-Q.A*scale)/2;y=i//13*h+2
        body+=f'<g transform="translate({x} {y}) scale({scale})"><path d="{d}" fill-rule="evenodd"/></g><text x="{i%13*w+w/2}" y="{i//13*h+83}" font-family="sans-serif" font-size="14" text-anchor="middle">{c}</text>'
    out=p.parent/'program_chart.svg';out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="832" height="264"><rect width="100%" height="100%" fill="white"/>{body}</svg>');cairosvg.svg2png(url=str(out),write_to=str(out.with_suffix('.png')))
if __name__=='__main__':main(Path(sys.argv[1]))
