"""Phase142 exposed outcomes reused for development, not blind validation."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.optimize import minimize,check_grad
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase142'))
from readout import load, norm, pred, loss, DEV,HOLD,rd,rc,re
from observer import extract,distances,set_weights
from boundary import support,boundary_distance
KINDS={'native':[0],'structure':[0,1,2],'exclusive':[0,1,2,5],'relational':[0,1,2,5,6],'conditioned':[0,1,2,5,6,7],'boundary':[0,1,2,8],'boundary_rel':[0,1,2,8,9]}
def raster(p,scale=2):
    size=24*scale;factor=4;im=Image.new('L',(size*factor,size*factor));ImageDraw.Draw(im).polygon([tuple(v) for v in norm(p)*20*scale*factor+(size*factor-1)/2],fill=255)
    return np.asarray(im,dtype=float).reshape(size,factor,size,factor).mean((1,3))/255

def main():
    root=Path(__file__).parent;path,oldcache=sys.argv[1:3];ex,_,qs,y,c,o,imp,_=load(path);tr=np.isin(c,DEV)&np.isin(o,DEV);he=np.isin(c,HOLD)|np.isin(o,HOLD);ca=~he&~tr;bo=np.isin(c,HOLD)&np.isin(o,HOLD)
    D0=np.load(oldcache)['D'];assert D0.shape==(560,8,5)
    refs=[extract(raster(p),2) for p in ex];w=set_weights(refs);D=np.empty((len(qs),len(refs),10));D[:,:,:5]=D0; br=[support(raster(p),2) for p in ex]
    for i,p in enumerate(qs):
        a=extract(raster(p),2);D[i,:,5:8]=[distances(a,b,z) for b,z in zip(refs,w)]
        b=support(raster(p),2);D[i,:,8:]=[boundary_distance(b,t) for t in br]
        if i%100==0:print("features",i,flush=True)
    assert np.isfinite(D).all();np.save(root/'raw_features.npy',D);sc=np.maximum(np.median(D[tr],axis=(0,1)),1e-9);D=D/sc;ct=np.eye(8)[y[tr][:,rd]].sum(1);cv=np.eye(8)[y[ca][:,rc]].sum(1);grid={}
    for k,sel in KINDS.items():
        d=D[tr][:,:,sel];dv=D[ca][:,:,sel];grid[k]=[]
        for r in (1.,12.):
            b=np.r_[np.ones(len(sel)),-2.];g=check_grad(lambda b:loss(b,d[:4],ct[:4],r)[0],lambda b:loss(b,d[:4],ct[:4],r)[1],b)
            v=minimize(lambda b:loss(b,d,ct,r),b,jac=True,method='L-BFGS-B',bounds=[(0,100)]*len(sel)+[(-10,4)],options={'ftol':1e-12,'gtol':1e-6,'maxiter':500});assert v.success and g<1e-4
            p=pred(v.x,dv);grid[k].append(dict(beta=v.x.tolist(),ridge=r,cal_nll=float(-np.sum(cv*np.log(p))/cv.sum()),gradient=float(g)))
        print(k,grid[k],flush=True)
    best={k:min(v,key=lambda x:x['cal_nll']) for k,v in grid.items()};res=dict(scale=sc.tolist(),grid=grid,best=best,selected=min(best,key=lambda k:best[k]['cal_nll']),parts=[[len(l.mass) for l in a.levels] for a in refs]);(root/'frozen.json').write_text(json.dumps(res,indent=2)+'\n');np.save(root/'features.npy',D)
    result={}
    for name,m in [('reader_only',tr),('held_any',he),('held_both',bo),('held_distinct',he&(imp==1)),('held_indistinct',he&(imp==0))]:
        result[name]={}
        for k,sel in KINDS.items():
            p=pred(np.array(best[k]['beta']),D[m][:,:,sel]);yy=y[m][:,re];ii=np.arange(len(p));lp=np.log(p[ii[:,None],yy]);orig=p[ii,c[m]-1];don=p[ii,o[m]-1];result[name][k]=dict(n=int(yy.size),nll=float(-lp.mean()),reader_nll=(-lp.mean(0)).tolist(),origin=[float((yy==c[m,None]-1).mean()),float(orig.mean())],donor=[float((yy==o[m,None]-1).mean()),float(don.mean())])
    (root/'retrospective.json').write_text(json.dumps(result,indent=2)+'\n');print({k:{j:round(v['nll'],6) for j,v in r.items()} for k,r in result.items()},flush=True)
if __name__=='__main__':main()
