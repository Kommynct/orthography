"""Predeclared failure analysis; diagnostic state is never a synthesis seed."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import affine_transform
from scipy.stats import pearsonr,spearmanr
import shapely as S
from shapely import affinity as A
import integrate as I
import audit as U
import curve_regions as C


def reason(g,f,base,w):
    if not g.is_valid or not f.is_valid:return 'invalid'
    if not I.valid([g,f],w):return 'extent'
    if C.topology(f)!=C.topology(base):return 'topology'
    return 'ok'


def feasibility(d):
    w=d['width'];cv=I.decode(d['curves']);gs=I.regions(cv);native=I.Native(w,I.PITCH);op=I.Physical(w)
    x=I.raster(native,gs);base=(*op.merit(x),w);_,weight=op.value_gradient(x)
    grads=[C.gradient(native,g,C.tessellate(g,I.FLAT),v) for g,v in zip(cv,weight)]
    scale=max(float(np.linalg.norm(v,axis=1).max()) for g in grads for p in g for r in p for v in r)
    rows=[];best=base
    for j in range(8):
        trial=[C.displaced(q,v,-.5/(scale*2**j)) for q,v in zip(cv,grads)]
        raw=I.regions(trial);rf=I.regions(trial,I.FLAT/4)
        reasons=[reason(g,f,b,w) for g,f,b in zip(raw,rf,gs)]
        projected=[]
        for old,new in zip(cv,trial):
            projected.append([[[ (c,np.clip(v,np.minimum(orig,0),np.maximum(orig,[w,I.PITCH]))) for (_,orig),(c,v) in zip(or_,nr)] for or_,nr in zip(op_,np_)] for op_,np_ in zip(old,new)])
        pr=I.regions(projected);pf=I.regions(projected,I.FLAT/4)
        why=[reason(g,f,b,w) for g,f,b in zip(pr,pf,gs)]
        screened=[g if r=='ok' else b for g,r,b in zip(pr,why,gs)]
        v=(*op.merit(I.raster(native,screened)),w)
        moved=sum(not a.equals_exact(b,1e-12) for a,b in zip(screened,gs));row={'halvings':j,'raw':reasons,'projected':why,'changed':moved,'screened_merit':v,'accepted_best':v<best};rows.append(row)
        if v<best:best=v
        print('feasibility',j,'raw',reasons.count('ok'),'projected',why.count('ok'),'changed',moved,'score',v[0],flush=True)
    return {'baseline':base,'best':best,'rows':rows,'active':np.flatnonzero(np.max(np.abs(weight),axis=(1,2))>0).tolist()}


def standardized(x,area,size=96):
    # Exact area of the affine-transformed piecewise constant native pixels.
    out=[];yy,xx=np.indices(x.shape[1:]);t=size/2
    for a in x:
        m=a.sum();cent=np.array([(a*(yy+.5)).sum(),(a*(xx+.5)).sum()])/m;s=np.sqrt(area/m)
        def overlap(n,c):
            lo=(np.arange(n)-c)*s+t;hi=lo+s;k=np.arange(size)[:,None]
            return np.maximum(0,np.minimum(hi,k+1)-np.maximum(lo,k))
        q=overlap(a.shape[0],cent[0])@a@overlap(a.shape[1],cent[1]).T
        if abs(q.sum()-area)>1e-8:raise ValueError('normalized area clipped')
        out.append(q)
    return np.stack(out)


def normalize_test(d):
    w=d['width'];gs=I.regions(I.decode(d['curves']));x=I.raster(I.Native(w,I.PITCH),gs);dj,md=U.conventional('DejaVu Sans Mono',w);li,ml=U.conventional('Liberation Mono',w);a=float(np.median(dj.sum((1,2))));out={'target_ink_area':a,'sets':{}}
    for k,r in [('diagnostic',x),('DejaVu Sans Mono',dj),('Liberation Mono',li)]:
        q=standardized(r,a);row={'original_areas':r.sum((1,2)).tolist(),'normalized_areas':q.sum((1,2)).tolist(),'holdout':[U.mc(q,v,I.SEED+int(100*v)) for v in (.28,.55)]};out['sets'][k]=row
        print(k,'areas',min(row['original_areas']),max(row['original_areas']),'normalized errors',[(z['mean_glyph_error'],z['worst_glyph_error']) for z in row['holdout']],flush=True)
    return out


def shape10():
    # Original reconstruction from phase112/kernet2_human.py, source stim blob 722a5acd8e61315b57f2e54d54d1eb65d40b38a3.
    r0=1/np.sqrt(np.pi);r1=1/np.sqrt(2);r6=.8*np.sqrt(4/(3*np.sqrt(3)))
    x=r0/np.sqrt(2);xs=r0*np.cos(np.pi/6);ys=r0*np.sin(np.pi/6)
    def regular(n,r,rot):
        th=np.arange(n)*2*np.pi/n;a=np.column_stack((np.cos(th),np.sin(th)))*r
        if n==3:a[:,0]-=.25*r
        return A.rotate(S.Polygon(a),rot,origin=(0,0)).boundary
    def line(a,b):return S.LineString([a,b])
    paths=[S.Point(0,0).buffer(r0,quad_segs=64).boundary,regular(4,r1,45),S.union_all([line((r0,0),(-r0,0)),line((0,r0),(0,-r0))]),S.union_all([line((x,x),(-x,-x)),line((-x,x),(x,-x))]),S.union_all([line((0,r0),(0,-r0)),line((xs,ys),(-xs,-ys)),line((-xs,ys),(xs,-ys))]),regular(4,r1,0),*(regular(3,r6,rot) for rot in (-90,90,180,0))]
    return [A.scale(p.buffer(4.5/(2*36),quad_segs=64,cap_style='round',join_style='round'),xfact=1,yfact=-1,origin=(0,0)) for p in paths]


def human():
    # All 45 L9 entries in upper-triangular order, verified pinned evidence blob.
    vals=[.75449,.97006,.95808,.9521,.75449,.76048,.76048,.79641,.8024,.89222,.8503,.98204,.26347,.7485,.79042,.74251,.7485,.29341,.58683,.88024,.86228,.91018,.92814,.91018,.57485,.88024,.85629,.91617,.92814,.86826,.8982,.95808,1,.98204,.91018,.72455,.71856,.71856,.79042,.11976,.13174,.14371,.15569,.15569,.12575]
    ii,jj=np.triu_indices(10,1);h=np.zeros((10,10));h[ii,jj]=vals;h+=h.T;np.fill_diagonal(h,np.inf)
    y,x=np.indices((64,64));cells=S.box(x.ravel(),y.ravel(),x.ravel()+1,y.ravel()+1)
    arr=[]
    for g in shape10():
        q=A.translate(A.scale(g,29,29,origin=(0,0)),32,32);arr.append(S.area(S.intersection(cells,q)).reshape(64,64))
    arr=np.stack(arr);out=[]
    for a in (.2,.4,.8,1.6):
        f=I.transfer(96,96,a);x=np.pad(arr,((0,0),(16,16),(16,16)));v=np.fft.ifft2(np.fft.fft2(x,axes=(-2,-1))*f,axes=(-2,-1)).real.reshape(10,-1);d=np.sqrt(I.distance2(v));z=d.copy();np.fill_diagonal(z,np.inf);p=z.argmin(1);rank=1+(h<h[np.arange(10),p,None]).sum(1);row={'angular_pitch':a,'distance':d.tolist(),'pearson':float(pearsonr(d[ii,jj],vals).statistic),'spearman':float(spearmanr(d[ii,jj],vals).statistic),'nearest_rival_agreement':int(np.sum(rank==1)),'nearest_human_ranks':rank.tolist(),'model_nearest':p.tolist()};out.append(row);print('human',a,row['pearson'],row['spearman'],row['nearest_rival_agreement'],flush=True)
    return {'human_blob':'75659da4d267ef4f12147ed4f481a3a92bdedacb','stimulus_blob':'722a5acd8e61315b57f2e54d54d1eb65d40b38a3','l9':vals,'rows':out}

if __name__=='__main__':
    d=json.loads(Path(sys.argv[1]).read_text());p=Path(sys.argv[2]);mode=sys.argv[3];fn={'feasibility':lambda:feasibility(d),'normalization':lambda:normalize_test(d),'human':human}[mode];p.write_text(json.dumps(fn(),separators=(',',':'),allow_nan=False)+'\n')
