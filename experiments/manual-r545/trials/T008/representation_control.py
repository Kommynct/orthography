"""Separate native contour-direction quantization from geometric junction filling."""
from pathlib import Path
import json
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import SVGInventory,tag
from vector_fixture import svg_outline,render_text
from evaluate import probe
OUT=ROOT/'trials/T008'

def main():
    parent=SVGInventory(ROOT/'accepted/R550.svg')
    trial=SVGInventory(OUT/'T008_joined8.svg')
    oldcup=SVGInventory(ROOT/'accepted/R550.svg')
    newcup=SVGInventory(OUT/'T008_joined8.svg')
    for inv in [oldcup,newcup]:
        d=inv.groups['8'].find(tag('path')).attrib['d'].split('Z',1)[0]+'Z'
        inv.paths['8']=[svg_outline(d)]
    p=np.array([[91.02105,410],[91.02105,190],[133.14737,42],[200,42]],float)
    coeff=np.array([-p[0]+3*p[1]-3*p[2]+p[3],3*(p[0]-2*p[1]+p[2]),3*(p[1]-p[0]),p[0]])
    t=float([r.real for r in np.roots(coeff[:,0]-[0,0,0,167.5]) if abs(r.imag)<1e-9 and 0<=r.real<=1][0])
    ymax=float(np.polyval(coeff[:,1],t))
    rows=[]
    for b in [24,18,14]:
        for phase in [(0,0),(.375,.25),(.5,.5),(.75,.75)]:
            a=probe(parent,'8',b,phase,0);z=probe(trial,'8',b,phase,0)
            ca=probe(oldcup,'8',b,phase,0);cz=probe(newcup,'8',b,phase,0)
            # Compare integer native coverage codes, avoiding floating roundoff.
            df=np.rint(z*255).astype(int)-np.rint(a*255).astype(int)
            dc=np.rint(cz*255).astype(int)-np.rint(ca*255).astype(int)
            s=b/600;origin=16+phase[0];baseline=80+phase[1]
            x0=int(np.floor(origin+167.5*s))-1;x1=int(np.ceil(origin+232.5*s))+1
            y0=int(np.floor(baseline-ymax*s))-1;y1=int(np.ceil(baseline))+1
            outside=np.ones(df.shape,bool);outside[y0:y1,x0:x1]=False
            rows.append({'body':b,'phase':phase,'analytic_junction_bounds':[167.5,0,232.5,ymax],
                         'native_junction_rectangle_plus1px':[x0,y0,x1,y1],
                         'max_full_delta_outside_8bit':int(np.max(df[outside])),
                         'min_full_delta_outside_8bit':int(np.min(df[outside])),
                         'outside_residual_vs_cup_only_max_abs_8bit':int(np.max(np.abs((df-dc)[outside]))),
                         'full_changed_pixels_outside':int(np.count_nonzero(df[outside])),
                         'cup_only_max_abs_delta_8bit':int(np.max(np.abs(dc)))})
    output={'interpretation':'Original versus reversed isolated cup has exactly identical geometric locus. Exterior whole-8 coverage changes are compared with that winding-direction control. One-pixel padding around analytic junction accounts for native partial-pixel interaction; it is not a geometry change or acceptance threshold.',
            'conditions':rows,'every_exterior_difference_explained_exactly':all(r['outside_residual_vs_cup_only_max_abs_8bit']==0 for r in rows)}
    (OUT/'representation_control.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'conditions':len(rows),'all_exterior_explained':output['every_exterior_difference_explained_exactly'],'max_outside_delta':max(r['max_full_delta_outside_8bit'] for r in rows),'max_residual':max(r['outside_residual_vs_cup_only_max_abs_8bit'] for r in rows)}))
if __name__=='__main__':
    try: main()
    except Exception as e:
        print('T008-control: '+str(e).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
