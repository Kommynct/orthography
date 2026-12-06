"""Outline-based controls: same line-height convention as physical85.control."""
from pathlib import Path
import subprocess, hashlib
import numpy as np
import shapely as S
from shapely.ops import polygonize, unary_union
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

CH='abcdefghijklmnopqrstuvwxyz0123456789'
NAMES=('DejaVu Sans Mono','Liberation Mono','Noto Sans Mono')
class FlattenPen(BasePen):
    def __init__(self,gs,steps=32):
        super().__init__(gs); self.contours=[]; self.path=[]; self.steps=steps
    def _moveTo(self,p): self.path=[p]
    def _lineTo(self,p): self.path.append(p)
    def _qCurveToOne(self,p1,p2):
        a,b,c=np.asarray([self.path[-1],p1,p2]); t=np.arange(1,self.steps+1)[:,None]/self.steps
        self.path.extend((1-t)**2*a+2*t*(1-t)*b+t*t*c)
    def _curveToOne(self,p1,p2,p3):
        a,b,c,d=np.asarray([self.path[-1],p1,p2,p3]); t=np.arange(1,self.steps+1)[:,None]/self.steps
        self.path.extend((1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d)
    def _closePath(self):
        if len(self.path)>2:self.contours.append(np.asarray(self.path,float))
        self.path=[]
    def _endPath(self): raise ValueError('open font contour')

def winding(rings,point):
    x,y=point; out=0
    for ring in rings:
        a=ring;b=np.roll(a,-1,axis=0);c=(b[:,0]-a[:,0])*(y-a[:,1])-(b[:,1]-a[:,1])*(x-a[:,0]);out+=int(((a[:,1]<=y)&(b[:,1]>y)&(c>0)).sum()-((a[:,1]>y)&(b[:,1]<=y)&(c<0)).sum())
    return out

def filled(rings,evenodd=False):
    segments=[S.LineString(np.vstack([r,r[0]])) for r in rings if len(r)>2]
    faces=list(polygonize(unary_union(segments)))
    ink=[p for p in faces if (winding(rings,p.representative_point().coords[0]) % 2 if evenodd else winding(rings,p.representative_point().coords[0])) != 0]
    shape=unary_union(ink)
    if shape.is_empty or not shape.is_valid or shape.geom_type not in ('Polygon','MultiPolygon'):raise ValueError('invalid outline polygon')
    return shape

def load_font(name,steps=32):
    family=subprocess.check_output(['fc-match','-f','%{family}',name],text=True)
    if name not in family.split(','):raise ValueError(f'font mismatch: {name}, {family}')
    path=Path(subprocess.check_output(['fc-match','-f','%{file}',name],text=True))
    with TTFont(path) as f:
        h=f['hhea']; scale=29/(h.ascent-h.descent+h.lineGap); gs=f.getGlyphSet(); cmap=f.getBestCmap(); out=[]
        for ch in CH:
            pen=FlattenPen(gs,steps); gs[cmap[ord(ch)]].draw(pen)
            rings=[r*np.array([scale,-scale])+[0,h.ascent*scale] for r in pen.contours]
            out.append(filled(rings))
    return out,{'family':family,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'curve_steps':steps,'scale':scale}

def exported(path,steps=24):
    import json
    x=json.loads(Path(path).read_text());out=[];t=np.arange(steps)[:,None]/steps
    for ch in CH:
        rings=[]
        for c in x['mapping'][ch]:
            r=np.asarray(c)*np.asarray(x['layout']);a,b,d,e=r[:,0],r[:,1],np.roll(r[:,2],-1,axis=0),np.roll(r[:,0],-1,axis=0)
            points=((1-t)**3*a[:,None,:]+3*(1-t)**2*t*b[:,None,:]+3*(1-t)*t*t*d[:,None,:]+t**3*e[:,None,:]).reshape(-1,2)
            rings.append(points)
        out.append(filled(rings,evenodd=True))
    return out
