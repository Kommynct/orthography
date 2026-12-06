"""Independent recognition simulation and exact-geometry diagnostic; not qualification."""
import json,sys
from pathlib import Path
import subprocess,io
import numpy as np
from scipy.ndimage import shift
from scipy.special import ndtr
import shapely as S
from shapely import affinity as A
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
import integrate as I
import curve_regions as C

LABELS=I.CH+' '


def mc(raw,angular,seed):
    op=I.Physical(raw.shape[-1],(angular,));x=np.concatenate([raw,np.zeros_like(raw[:1])]);h=I.transfer(raw.shape[-2]+2*op.pad,raw.shape[-1]+2*op.pad,angular);v=op.responses(x,h);G=v@v.T;d=I.distance2(v)
    values,U=np.linalg.eigh(G);factor=U*np.sqrt(np.maximum(values,0))[None,:];rng=np.random.default_rng(seed)
    noise=rng.normal(size=(512,len(v)))@factor.T*I.SIGMA
    bias=-.5*G.diagonal();counts=[]
    for i in range(len(v)):
        s=G[i]+bias+noise;pred=s.argmax(1);counts.append(np.bincount(pred,minlength=len(v)))
    counts=np.array(counts);p=ndtr(-np.sqrt(d)/(2*I.SIGMA));np.fill_diagonal(p,0.)
    digit=G[26:36,26:36];scores_noise=noise[:,26:36];digit_rows=[]
    for i in range(10):
        pred=(digit[i]-.5*digit.diagonal()+scores_noise).argmax(1);digit_rows.append(np.bincount(pred,minlength=10))
    digit_rows=np.array(digit_rows);errors=1-counts.diagonal()/512;de=1-digit_rows.diagonal()/512
    return {'angular_pitch_deg':angular,'draws_per_identity':512,'distances':d.tolist(),'pair_error':p.tolist(),'confusion_counts':counts.tolist(),'digit_confusion_counts':digit_rows.tolist(),'worst_glyph_error':float(errors[:36].max()),'mean_glyph_error':float(errors[:36].mean()),'worst_digit_error':float(de.max()),'mean_digit_error':float(de.mean()),'blank_error':float(errors[-1]),'worst_glyph':LABELS[errors[:36].argmax()],'per_identity_error':errors.tolist()}


def shape_comparison(gs):
    # Unit area + centroid. Compare discrete rotations/reflections only, not a full registration certificate.
    norm=[]
    for g in gs:
        if g.is_empty:norm.append(g);continue
        q=A.translate(g,-g.centroid.x,-g.centroid.y);s=1/np.sqrt(q.area);norm.append(A.scale(q,s,s,origin=(0,0)))
    variants=[[A.rotate(A.scale(g,xfact=sign,yfact=1,origin=(0,0)),a,origin=(0,0)) for a in (0,90,180,270) for sign in (1,-1)] for g in norm]
    pairs=[]
    for i,g in enumerate(norm):
        for j in range(i+1,len(norm)):
            if g.is_empty or norm[j].is_empty:best=1. if g.is_empty and norm[j].is_empty else 0.;idx=0
            else:
                q=[g.intersection(h).area/g.union(h).area for h in variants[j]];idx=int(np.argmax(q));best=q[idx]
            pairs.append({'i':LABELS[i],'j':LABELS[j],'max_normalized_iou':float(best),'angle':(idx//2)*90,'reflected':bool(idx%2)})
    return sorted(pairs,key=lambda p:p['max_normalized_iou'],reverse=True)


def conventional(name,matched_width):
    p=subprocess.check_output(['fc-match','-f','%{file}',name],text=True)
    with TTFont(p) as f:
        h=f['hhea'];u=f['head'].unitsPerEm;ad=f['hmtx'].metrics[f.getBestCmap()[ord('a')]][0];ratio=ad/(h.ascent-h.descent+h.lineGap);em=I.PITCH*u/(h.ascent-h.descent+h.lineGap);asc=h.ascent/u*em;actual=round(I.PITCH*ratio)
    ss=8;font=ImageFont.truetype(p,round(em*ss));raw=[]
    for c in I.CH:
        im=Image.new('L',(actual*ss,I.PITCH*ss));ImageDraw.Draw(im).text(((actual*ss-font.getlength(c))/2,asc*ss),c,font=font,anchor='ls',fill=255)
        raw.append(np.asarray(im.resize((matched_width,I.PITCH),Image.Resampling.BOX),dtype=float)/255)
    return np.array(raw),{'font':p,'natural_rounded_advance':actual,'evaluated_advance':matched_width,'renderer':'8x PIL, BOX area average; possible width scaling'}


def main():
    d=json.loads(Path(sys.argv[1]).read_text());w=d['width'];cv=I.decode(d['curves']);gs=I.regions(cv);fine=I.regions(cv,I.FLAT/4);native=I.Native(w,I.PITCH);raw=I.raster(native,gs);fine_raw=I.raster(native,fine)
    out={'checkpoint_iteration':d['iteration'],'width':w,'pitch':I.PITCH,'geometry':{'components_and_holes':[C.topology(g) for g in gs],'area':[g.area for g in gs],'fine_topology_equal':all(C.topology(a)==C.topology(b) for a,b in zip(gs,fine)),'max_fine_area_change':max(a.symmetric_difference(b).area for a,b in zip(gs,fine)),'max_coverage_difference':float(np.max(np.abs(raw-fine_raw))),'max_normalized_iou_pairs':shape_comparison(gs)},'sets':{}}
    for name in ['diagnostic','DejaVu Sans Mono','Liberation Mono']:
        if name=='diagnostic':r=raw;meta={'evaluated_advance':w}
        else:r,meta=conventional(name,w)
        op=I.Physical(w);out['sets'][name]={'metadata':meta,'train_merit':op.merit(r),'holdout':[mc(r,a,I.SEED+int(100*a)) for a in (.28,.55)]}
        print(name,out['sets'][name]['train_merit'],[(x['worst_glyph_error'],x['mean_glyph_error'],x['worst_digit_error']) for x in out['sets'][name]['holdout']],flush=True)
    Path(sys.argv[2]).write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')

if __name__=='__main__':main()
