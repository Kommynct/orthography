"""Native phase, context and localized-fill receipts for T008."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import label as connected
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from svg_inventory import BASE,SVGInventory,label,paste_line
from vector_fixture import render_text,as_image
from evaluate import probe
OUT=ROOT/'trials/T008'
PARENT=ROOT/'accepted/R550.svg'
TRIAL=OUT/'T008_joined8.svg'
PHASES=[(0,0),(.375,.25),(.5,.5),(.75,.75)]

def main():
    im=Image.new('RGB',(1440,1450),'white');d=ImageDraw.Draw(im)
    label(d,(24,14),'T008 | 8 shaft/cup join | R550 above trial | native scale',24)
    for col,mode in enumerate(['equal','natural']):
        x=24+col*715;label(d,(x,55),mode+' | bounds, advance and origin unchanged',16)
        old,new=SVGInventory(PARENT,mode),SVGInventory(TRIAL,mode)
        for r,(b,phase) in enumerate((b,p) for b in (24,18,14) for p in PHASES):
            y=100+r*108
            label(d,(x,y),f'{b}px phase{phase}',13)
            paste_line(im,old,'8888 8s8 8h8 8q8 818 8o8',x+230,y+47,body=b,phase=phase)
            paste_line(im,new,'8888 8s8 8h8 8q8 818 8o8',x+230,y+91,body=b,phase=phase)
    im.save(OUT/'primary_phases.png')
    for mode in ['equal','natural']:
        old,new=SVGInventory(PARENT,mode),SVGInventory(TRIAL,mode)
        im=Image.new('RGB',(1280,850),'white');d=ImageDraw.Draw(im)
        label(d,(24,14),'T008 | every 8-rival-8 | '+mode+'18px | R550 above trial',22)
        for i,c in enumerate(BASE):
            row,col=divmod(i,6);x,y=24+210*col,88+row*120
            label(d,(x,y-20),'8'+c+'8',14)
            paste_line(im,old,'8'+c+'8',x+45,y+25,body=18)
            paste_line(im,new,'8'+c+'8',x+45,y+69,body=18)
        im.save(OUT/f'rivals_{mode}_18.png')
    rows=[]
    old,new=SVGInventory(PARENT),SVGInventory(TRIAL)
    for b,sigma in [(24,0),(18,0),(14,0),(14,.65),(10,.65)]:
        for phase in PHASES:
            a=probe(old,'8',b,phase,sigma);z=probe(new,'8',b,phase,sigma);delta=z-a
            changed=np.argwhere(delta!=0)
            topology=[]
            for threshold in [.25,.5,.75]:
                topology.append({'threshold':threshold,'parent_components8':int(connected(a>=threshold,np.ones((3,3)))[1]),'trial_components8':int(connected(z>=threshold,np.ones((3,3)))[1])})
            rows.append({'body':b,'phase':phase,'sigma':sigma,'parent_coverage':float(a.sum()),'trial_coverage':float(z.sum()),'coverage_delta':float(delta.sum()),'removed_coverage':float(-np.minimum(delta,0).sum()),'changed_pixel_count':len(changed),'changed_bbox_xyxy':None if not len(changed) else [int(changed[:,1].min()),int(changed[:,0].min()),int(changed[:,1].max()+1),int(changed[:,0].max()+1)],'threshold_components':topology})
    # Inner left cubic runs from(91.02105,410) to(200,42). Integrate y dx between x167.5 and200; symmetry doubles it.
    points=np.array([[91.02105,410],[91.02105,190],[133.14737,42],[200,42]],float)
    coeff=np.array([-points[0]+3*points[1]-3*points[2]+points[3],3*(points[0]-2*points[1]+points[2]),3*(points[1]-points[0]),points[0]])
    roots=np.roots(coeff[:,0]-np.array([0,0,0,167.5]))
    t=float([r.real for r in roots if abs(r.imag)<1e-9 and 0<=r.real<=1][0])
    anti=np.polyint(np.polymul(coeff[:,1],np.polyder(coeff[:,0])))
    fill_area=float(2*(np.polyval(anti,1)-np.polyval(anti,t)))
    report={'parent_sha256':old.sha256,'trial_sha256':new.sha256,'filled_junction_area_units2':fill_area,'fixed_width':348,'fixed_height':718.4737,'fixed_natural_advance':400,'junction_geometry':'Cup intersect shaft x167.5..232.5 and y0..inner cubic. Integral of y dx, doubled by exact bilateral symmetry. No change to lateral channel boundaries above intersection.','native_rows':rows}
    (OUT/'localized_measurements.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'added_fill_area_units2':fill_area,'conditions':len(rows),'coverage_gain_clear18':[r['coverage_delta'] for r in rows if r['body']==18],'max_removed_coverage':max(r['removed_coverage'] for r in rows)}))

if __name__=='__main__':
    try: main()
    except Exception as e:
        print('T008-review: '+str(e).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
