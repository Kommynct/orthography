"""Numerical regression fixtures only; no production glyph seeds."""
from pathlib import Path
import json,sys,itertools
import numpy as np
from shapely.geometry import Point,LineString,box
from shapely.affinity import translate,rotate,scale
from shapely.ops import unary_union
from outline_controls import CH,NAMES,load_font,exported
from branches import describe,compare
from cycles import describe as cycle,compare as cp
from family_witness import scan
from bank_audit import BANKS
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).parent
sys.path.insert(0,str(ROOT/'orthography_phase58'))
import outline58 as O

def ring(r,w):return Point(0,0).buffer(r,quad_segs=64).difference(Point(0,0).buffer(r-w,quad_segs=64))

def main():
    r=ring(5,1.5);nested=r.union(ring(2.5,1));two=unary_union([r,translate(r,0,9),box(-1,4,1,5)]);islands=r.union(translate(r,12,0));fixtures=[]
    for spacing in (.6,.3,.15):
        for name,s,n in [('ring',r,1),('nested',nested,2),('connected_two',two,2),('disconnected_two',islands,2)]:
            q=cycle(s,spacing);assert q['holes']==n==len(q['cycles']), (name,spacing,q['missing']);assert all(0<x['ink_fraction']<=1+1e-10 for x in q['cycles']);fixtures.append({'name':name,'spacing':spacing,'holes':n,'ink_fractions':[x['ink_fraction'] for x in q['cycles']]})
    a=unary_union([LineString([(0,0),(0,8)]).buffer(.8),LineString([(-6,0),(6,0)]).buffer(.8)])
    b=unary_union([LineString([(0,0),(0,8)]).buffer(.8),LineString([(-6,0),(6,0.6)]).buffer(.8)])
    rows=[]
    for spacing in (.6,.3,.15):
        d=describe(a,spacing);e=describe(b,spacing);ref=compare(d,e)
        assert ref[0] is not None
        for name,fn in [('translation',lambda s:translate(s,.127,-.283)),('rotation',lambda s:rotate(s,37,origin=(0,0))),('reflection',lambda s:scale(s,xfact=-1,yfact=1,origin=(0,0)))]:
            q=compare(describe(fn(a),spacing),describe(fn(b),spacing));rev=compare(e,d);assert abs(ref[0]-rev[0])<1e-10 and abs(ref[1]-rev[1])<1e-10
            rows.append({'spacing':spacing,'transform':name,'base':ref[:2],'transformed':q[:2],'difference':abs(ref[0]-q[0])})
        for change in (.001,.01,.05):
            q=compare(d,describe(b.buffer(change),spacing));rows.append({'spacing':spacing,'change':change,'base':ref[:2],'changed':q[:2],'difference':abs(ref[0]-q[0])})
    # Independent authoritative Cairo cubic raster versus sampled polygon
    # coverage. Compare mean absolute differences rather than requiring
    # point-sampling agreement at antialiased boundaries.
    import shapely as S
    geometry=[]
    for k,path in BANKS.items():
        f=json.loads((ROOT/path).read_text());shapes=exported(ROOT/path,24);refine=exported(ROOT/path,96);w,h=[round(v*8) for v in f['layout']];scale_xy=np.array(f['layout']);xx,yy=np.meshgrid((np.arange(w)+.5)/w*scale_xy[0],(np.arange(h)+.5)/h*scale_xy[1]);errors=[];area=[];top=[]
        for c,p,q in zip(CH,shapes,refine):
            raster=O.raster([np.asarray(v) for v in f['mapping'][c]],w,h,ss=4);binary=S.contains_xy(p,xx,yy);errors.append(float(np.mean(abs(raster-binary))));area.append(float(p.symmetric_difference(q).area/(scale_xy.prod())));top.append((p.geom_type,len(p.geoms) if p.geom_type=='MultiPolygon' else 1,sum(len(z.interiors) for z in (p.geoms if p.geom_type=='MultiPolygon' else [p])))==(q.geom_type,len(q.geoms) if q.geom_type=='MultiPolygon' else 1,sum(len(z.interiors) for z in (q.geoms if q.geom_type=='MultiPolygon' else [q]))))
        geometry.append({'bank':k,'mean_raster_absolute_difference':float(np.mean(errors)),'max_raster_absolute_difference':max(errors),'max_polygonization_xor_fraction':max(area),'equal_topology':sum(top)})
    out={'cycle_fixtures':fixtures,'branch_transform_and_deformation':rows,'export_outline_checks':geometry,'qualified':False};(DEST/'geometry_tests.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
