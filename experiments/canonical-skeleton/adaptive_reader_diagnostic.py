"""Phase211: bounded, unqualified, collectively constructed 36-way diagnostic."""
import io
import itertools
import json
import os
from pathlib import Path
import sys

import cairosvg
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.fft import dct
from scipy.sparse import csr_matrix

import joint_inverse_core as core
import affine_region_exchange as affine
import constructive_information as c
import vector_topology_constructor as v
import visible_skeleton as legacy
import native_diagnostic as native

N=36
LABELS=native.LABELS
ADV=22.
TARGET=.20
STYLES=("regular","bold","italic","bolditalic")
SIZES=(12,18,24,48)
SCHEDULE=((8,"transform",16),(8,"recognition",16),(10,"transform",8),(10,"recognition",12),(10,"context",8))
STRUCT=np.ones((3,3),bool)


class Basis(core.FieldBasis):
    def design(self,xy):
        p=np.asarray(xy,float).copy()
        # Reserve common physical room for case and style, not glyph anchors.
        p[...,0]*=self.advance/(self.advance-3.)
        p[...,1]=(p[...,1]-.5)*12/9.
        return super().design(p)

    def refine(self,coeff,order):
        b=Basis(self.advance,order,self.ny,self.transition)
        a=np.zeros((len(coeff),b.d))
        a[:,:self.d]=coeff
        return b,a


def response(B,a,transition):
    t=np.clip((B@a.T-1+transition)/(2*transition),0,1)
    return (t*t*(3-2*t)).T,(6*t*(1-t)/(2*transition)).T


def mass_restore(b,a):
    a=a.copy()
    B=b.B.reshape(-1,b.d)
    base=B[:,1:]@a[:,1:].T-1
    envelope=B[:,0,None]
    lo=np.full(len(a),-12.)
    hi=np.full(len(a),20.)
    for _ in range(24):
        mid=(lo+hi)*.5
        t=np.clip((base+envelope*mid+b.transition)/(2*b.transition),0,1)
        mass=(t*t*(3-2*t)).mean(0)
        lo=np.where(mass<TARGET,mid,lo)
        hi=np.where(mass<TARGET,hi,mid)
    a[:,0]=(lo+hi)/2
    return a


def restore(b,a):
    B=b.B.reshape(-1,b.d)
    xy=b.xy.reshape(-1,2)/np.array([ADV/2,12.])
    a=mass_restore(b,a)
    ix=[b.terms.index((1,0)),b.terms.index((0,1))]
    for _ in range(2):
        ink,der=response(B,a,b.transition)
        centroid=ink@xy/np.maximum(ink.sum(1)[:,None],1e-9)
        for k in range(len(a)):
            J=(xy-centroid[k]).T@(der[k,:,None]*B[:,ix])/max(ink[k].sum(),1e-9)
            dx=np.linalg.solve(J.T@J+np.eye(2)*1e-5,J.T@centroid[k])
            a[k,ix]-=np.clip(dx,-.65,.65)
        a=mass_restore(b,a)
    return a


def birth(b,state):
    n=len(state)
    if state.shape!=(n,b.d) or np.any(state!=0):
        raise ValueError("requires exact joint empty state")
    B=b.B.reshape(-1,b.d)
    xy=b.xy.reshape(-1,2)
    nuisance=np.column_stack((np.ones(len(B)),xy)).T@B/len(B)
    _,s,V=np.linalg.svd(nuisance,full_matrices=True)
    Z=V[int((s>1e-10).sum()):].T
    R=B@Z
    e,U=np.linalg.eigh(R.T@R/len(R))
    k=n-1
    if k>len(e) or e[-k]<=1e-12:
        raise ValueError("insufficient joint field rank")
    W=(Z@U[:,-k:])/np.sqrt(np.maximum(e[-k:],e[-1]*.025))
    simplex=np.zeros((n,k))
    for i in range(k):
        q=np.sqrt((i+1)*(i+2))
        simplex[:i+1,i]=1/q
        simplex[i+1,i]=-(i+1)/q
    directions=simplex@dct(np.eye(k),norm="ortho",axis=0)@W.T
    directions*=2.6/max(float(np.max(abs(directions@B.T))),1e-10)
    a=restore(b,directions)
    if np.any(np.max(a@B.T-1,axis=1)<=0):
        raise ValueError("collective activation failed")
    return a,{"empty_identities":n,"joint_birth_transactions":1,"basis_rank":len(e),
              "allocated_directions":k,"initial_mass":response(B,a,b.transition)[0].mean(1).tolist()}


def normalized(z):
    r=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-9)
    return z/r,r


def pull(u,r,g):
    return (g-u*np.sum(g*u,axis=1,keepdims=True))/r


def weights(rows,temperature=.025):
    mask=np.isfinite(rows)
    m=rows[mask].min()
    z=np.zeros_like(rows)
    z[mask]=np.exp(-(rows[mask]-m)/temperature)
    return z/z.sum()


def recognition_pair(query,template):
    q,qn=normalized(query)
    t,tn=normalized(template)
    sim=q@t.T
    margins=np.diag(sim)[:,None]-sim
    np.fill_diagonal(margins,np.inf)
    return margins,(q,qn,t,tn)


def recognition_pull(cache,w):
    q,qn,t,tn=cache
    mass=w.sum(1)
    return pull(q,qn,mass[:,None]*t-w@t),pull(t,tn,mass[:,None]*q-w.T@q)


def blur(a,b,size,mult=1.):
    return ndi.gaussian_filter(a,(0,24*.65*mult/size/b.pitch[0],24*.65*mult/size/b.pitch[1]),mode="constant")


def shift(a,dy,dx):
    z=np.roll(a,(dy,dx),axis=(1,2))
    if dy>0:z[:,:dy]=0
    if dy<0:z[:,dy:]=0
    if dx>0:z[:,:,:dx]=0
    if dx<0:z[:,:,dx:]=0
    return z


def recognition(b,a,context=False,gradient=False):
    B=b.B.reshape(-1,b.d)
    flat,der=response(B,a,b.transition)
    n=len(a);h,w=b.B.shape[:2]
    ink=flat.reshape(n,h,w)
    rows=[];caches=[]
    if not context:
        windows=[np.ones((h,w))]
        for p in ((-5,0),(5,0),(0,-5),(0,5)):
            windows.append(1-.65*np.exp(-np.sum((b.xy-np.asarray(p))**2,axis=-1)/18))
        for size in (14,24):
            t=blur(ink,b,size)
            for k,window in enumerate(windows):
                mult=1.35 if k==0 else 1.
                q=blur(ink*window,b,size,mult)
                r,cache=recognition_pair(q.reshape(n,-1),t.reshape(n,-1))
                rows.append(r);caches.append((size,window,mult,0,cache))
            for dx in (-1,1):
                q=blur(shift(ink,0,dx),b,size)
                r,cache=recognition_pair(q.reshape(n,-1),t.reshape(n,-1))
                rows.append(r);caches.append((size,None,1.,dx,cache))
    else:
        # Actual common-cell optical competition; synthetic context only.
        t=blur(ink,b,14)
        for offset in (1,7):
            left=(np.arange(n)+offset)%n
            right=(np.arange(n)-offset)%n
            strip=np.concatenate((ink[left],ink,ink[right]),axis=2)
            for dx in (-1,0,1):
                q=shift(blur(strip,b,14),0,dx)[:,:,w:2*w]
                r,cache=recognition_pair(q.reshape(n,-1),t.reshape(n,-1))
                rows.append(r);caches.append((left,right,dx,cache))
    rows=np.stack(rows)
    if not gradient:return rows,None
    allw=weights(rows)
    total=np.zeros_like(ink)
    for item,wr in zip(caches,allw):
        if not context:
            size,window,mult,dx,cache=item
            q,t=recognition_pull(cache,wr)
            q=blur(q.reshape(n,h,w),b,size,mult)
            q=q*window if window is not None else shift(q,0,-dx)
            total+=q+blur(t.reshape(n,h,w),b,size)
        else:
            left,right,dx,cache=item
            q,t=recognition_pull(cache,wr)
            z=np.zeros((n,h,3*w))
            z[:,:,w:2*w]=q.reshape(n,h,w)
            z=blur(shift(z,0,-dx),b,14)
            np.add.at(total,left,z[:,:,:w])
            total+=z[:,:,w:2*w]+blur(t.reshape(n,h,w),b,14)
            np.add.at(total,right,z[:,:,2*w:])
    return rows,(total.reshape(n,-1)*der)@B


class Transform:
    """Continuous field in moment-whitened frame, bidirectional pair competition."""
    def __init__(self,size=24,angles=24):
        self.size=size
        t=(np.arange(size)+.5)*8/size-4
        x,y=np.meshgrid(t,t)
        self.xy=np.stack((x,y),axis=-1).reshape(-1,2)
        self.warps=[]
        p=size*size
        for reflect in (False,True):
            for angle in np.arange(angles)*2*np.pi/angles:
                M=affine.rotation(angle)@np.diag([-1 if reflect else 1,1])
                z=(self.xy@M+4)*size/8-.5
                ix=np.floor(z).astype(int);frac=z-ix
                rr=[];cc=[];vv=[]
                for dx,dy in itertools.product((0,1),repeat=2):
                    x0=ix[:,0]+dx;y0=ix[:,1]+dy
                    use=(x0>=0)&(x0<size)&(y0>=0)&(y0<size)
                    wt=(frac[:,0] if dx else 1-frac[:,0])*(frac[:,1] if dy else 1-frac[:,1])
                    rr.extend(np.flatnonzero(use));cc.extend((y0[use]*size+x0[use]).tolist());vv.extend(wt[use])
                self.warps.append(csr_matrix((vv,(rr,cc)),shape=(p,p)))

    def frame(self,b,a,gradient):
        flat,_=response(b.B.reshape(-1,b.d),a,b.transition)
        xy=b.xy.reshape(-1,2)
        out=[];design=[];der=[];mass_retention=[]
        for ink,coeff in zip(flat,a):
            mass=ink.sum()
            mean=ink@xy/max(mass,1e-9)
            d=xy-mean
            cov=(d.T*ink)@d/max(mass,1e-9)
            e,U=np.linalg.eigh(cov)
            C=(U*np.sqrt(np.maximum(e,1e-6)))@U.T
            B=b.design(self.xy@C.T+mean)
            ink2,j=response(B,coeff[None,:],b.transition)
            out.append(ink2[0])
            if gradient:design.append(B);der.append(j[0])
            estimated=ink2.sum()*(8/self.size)**2*abs(np.linalg.det(C))
            mass_retention.append(float(estimated/(mass*np.prod(b.pitch))))
        return np.stack(out),design,der,mass_retention

    def score(self,b,a,gradient=False):
        value,B,der,retention=self.frame(b,a,gradient)
        base,bn=normalized(value)
        sims=[];variants=[]
        for warp in self.warps:
            z,zn=normalized(warp.dot(value.T).T)
            sims.append(base@z.T)
            if gradient:variants.append((z,zn))
        sims=np.stack(sims)
        winner=sims.argmax(0)
        rows=np.maximum(0,1-sims.max(0))
        np.fill_diagonal(rows,np.inf)
        if not gradient:return rows,None,retention
        W=weights(rows)
        grad=np.zeros_like(value);db=np.zeros_like(base)
        for k,(warp,(z,zn)) in enumerate(zip(self.warps,variants)):
            wk=np.where(winner==k,W,0.)
            db-=wk@z
            dz=pull(z,zn,-wk.T@base)
            grad+=warp.T.dot(dz.T).T
        grad+=pull(base,bn,db)
        # Frozen frame proposal derivative; trial frame is independently recomputed.
        g=np.stack([(grad[i]*der[i])@B[i] for i in range(len(a))])
        return rows,g,retention


def geometry(b,a,gradient=False):
    B=b.B.reshape(-1,b.d)
    flat,der=response(B,a,b.transition)
    xy=b.xy.reshape(-1,2)
    h,w=b.B.shape[:2]
    rows=[];preference=np.zeros_like(flat)
    for i,z in enumerate(flat):
        ink=z.reshape(h,w)
        center=z@xy/max(z.sum(),1e-9)
        pts=xy[z>.5]
        dominant=[]
        for smooth in (0.,.65):
            mask=ink>.5 if smooth==0 else ndi.gaussian_filter(ink,smooth)>.4
            lab,nc=ndi.label(mask,STRUCT)
            counts=np.bincount(lab.ravel())[1:]
            dominant.append(float(counts.max()/counts.sum()) if len(counts) else 0.)
            if gradient and smooth==0 and len(counts)>1:
                big=lab==1+counts.argmax()
                near=ndi.gaussian_filter(big.astype(float),1.3)
                preference[i]=(near*(~mask)-.8*(mask&~big)).ravel()
        rows.append({"mass":float(z.mean()),"center":float(np.linalg.norm(center)),
                     "span":float(np.ptp(pts,axis=0).max()) if len(pts)>1 else 0.,
                     "components":int(ndi.label(ink>.5,STRUCT)[1]),
                     "dominant":dominant[0],"visible_dominant":dominant[1]})
    return rows,((preference*der)@B if gradient else None)


def worst(rows):
    r=np.sort(np.asarray(rows)[np.isfinite(rows)])
    return float(r[0]),float(np.mean(r[:max(1,len(r)//10)]))


def metrics(b,a,tr):
    t,_,ret=tr.score(b,a)
    r,_=recognition(b,a)
    ctx,_=recognition(b,a,context=True)
    g,_=geometry(b,a)
    return {"transform":worst(t),"recognition":worst(r),"context":worst(ctx),
            "geometry":g,"mean_dominant":float(np.mean([q["dominant"] for q in g])),
            "min_visible_dominant":min(q["visible_dominant"] for q in g),
            "max_center":max(q["center"] for q in g),"min_span":min(q["span"] for q in g),
            "whitened_mass_ratio":ret}


def feasible(new,base,family):
    if any(not .17<=q["mass"]<=.23 for q in new["geometry"]):return False
    if new["max_center"]>max(2.,base["max_center"]+.10):return False
    if new["min_span"]<min(8.,base["min_span"])-.2:return False
    if new["mean_dominant"]<base["mean_dominant"]-.015:return False
    if new["min_visible_dominant"]<base["min_visible_dominant"]-.035:return False
    if family!="transform" and new["transform"][0]<base["transform"][0]-1e-5:return False
    if family=="context" and new["recognition"][0]<base["recognition"][0]-1e-5:return False
    return True


def optimize(b,a,out):
    tr=Transform()
    state=metrics(b,a,tr)
    trace=[{"stage":"birth","metrics":state}]
    initial=a.tolist()
    for order,family,steps in SCHEDULE:
        if order>b.order:
            b,a=b.refine(a,order)
            state=metrics(b,a,tr)
        B=b.B.reshape(-1,b.d)
        degree=np.array([i+j for i,j in b.terms])
        P=np.linalg.inv(B.T@B/len(B)+np.diag(.003*(1+degree/5)**2))
        for k in range(steps):
            if family=="transform":_,g,_=tr.score(b,a,True)
            else:_,g=recognition(b,a,context=family=="context",gradient=True)
            _,coh=geometry(b,a,True)
            direction=g@P
            cc=coh@P
            dot=float(np.sum(direction*cc))
            projected=direction-min(0.,dot)*cc/max(float(np.sum(cc*cc)),1e-12)
            best=None
            for mode,D in (("cohesion",projected),("raw",direction)):
                if mode=="raw" and np.array_equal(projected,direction):continue
                scale=max(float(np.max(abs(D@B.T))),1e-12)
                for radius in (.38,.19):
                    candidate=restore(b,a+D*radius/scale)
                    z=metrics(b,candidate,tr)
                    if not feasible(z,state,family) or tuple(z[family])<=tuple(state[family]):continue
                    key=(*z[family],z["mean_dominant"],z["min_visible_dominant"])
                    if best is None or key>best[0]:best=(key,candidate,z,mode,radius)
            if best is None:
                mode=None;radius=None;accepted=False
            else:
                _,a,state,mode,radius=best
                accepted=True
            trace.append({"order":order,"family":family,"iteration":k,"accepted":accepted,
                          "direction":mode,"radius":radius,"metrics":state})
        print("Completed",order,family,state[family],flush=True)
        (out/"optimization.json").write_text(json.dumps({"initial_coefficients":initial,"trace":trace,
                                          "order":b.order,"coefficients":a.tolist()},allow_nan=False)+"\n")
    return b,a,trace


def glyph(path,style="regular",upper=False):
    slant=' transform="matrix(1 0 -.12 1 1.44 0)"' if "italic" in style else ""
    stroke=' stroke="black" stroke-width=".65" stroke-linejoin="round"' if "bold" in style else ""
    bar='<path d="M3 1.25H21" stroke="black" stroke-width="'+("1.05" if "bold" in style else ".8")+'"/>' if upper else ""
    return f'<g{slant}><path d="{path}" fill="black" fill-rule="nonzero"{stroke}/>{bar}</g>'


def svg(content,width,height):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{content}</svg>'


def render(content,width,height,size):
    png=cairosvg.svg2png(bytestring=svg(content,width,height).encode(),
                         output_width=round(width*size/24),output_height=round(height*size/24))
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"),float)[:,:,3]/255


def masks(paths,n,style="regular",labels=LABELS):
    by=dict(zip(LABELS,paths))
    return np.stack([render(glyph(by[k.lower()],style,k.isupper()),24,24,n) for k in labels])


def chart(paths,out):
    width=960;height=470
    parts=['<rect width="100%" height="100%" fill="white"/>',
           '<text x="18" y="22" font-size="15" font-family="sans-serif">Phase211 - exploratory, unqualified</text>']
    for i,(k,p) in enumerate(zip(LABELS,paths)):
        x=20+i%9*104;y=36+i//9*105
        parts.append(f'<g transform="translate({x+11} {y}) scale(3.4)">{glyph(p)}</g>')
        parts.append(f'<text x="{x+52}" y="{y+96}" font-size="14" text-anchor="middle" font-family="sans-serif">{k}</text>')
    data=svg("".join(parts),width,height)
    (out/"chart.svg").write_text(data)
    cairosvg.svg2png(bytestring=data.encode(),write_to=str(out/"chart.png"),output_width=width,output_height=height)
    lines=("quick nymph bugs vex fjord waltz","QUICK NYMPH BUGS VEX FJORD WALTZ","0123456789")
    by=dict(zip(LABELS,paths))
    for style in STYLES:
        content=[]
        for row,line in enumerate(lines):
            for col,ch in enumerate(line):
                if ch!=" ":
                    content.append(f'<g transform="translate({col*ADV-(24-ADV)/2} {row*24})">{glyph(by[ch.lower()],style,ch.isupper())}</g>')
        data=svg('<rect width="100%" height="100%" fill="white"/>'+"".join(content),len(lines[0])*ADV,72)
        (out/f"specimen-{style}.svg").write_text(data)
        for n in SIZES:
            cairosvg.svg2png(bytestring=data.encode(),write_to=str(out/f"specimen-{style}-{n}px.png"),
                             output_width=round(len(lines[0])*ADV*n/24),output_height=3*n)
    im=Image.new("L",(36*27+100,4*34+26),255)
    draw=ImageDraw.Draw(im)
    for i,ch in enumerate(LABELS):draw.text((100+i*27,5),ch,fill=0)
    for row,style in enumerate(STYLES):
        draw.text((4,27+row*34),style,fill=0)
        for i,a in enumerate(masks(paths,24,style)):
            im.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(100+i*27,23+row*34))
    im.save(out/"styles.png")


def skeleton_audit(paths,out):
    a=masks(paths,112)
    stages=[];missing=[]
    for ch,ink in zip(LABELS,a):
        try:stages.append(v.engine.observer_skeleton_stages(ink,c.CFG))
        except (ValueError,v.engine.InvalidGeometry) as exc:
            stages.append(None);missing.append({"id":ch,"reason":str(exc)})
    rows={};matrices={}
    for mode,name in enumerate(("raw","minimized")):
        im=Image.new("L",(80+9*90,35+3*4*76),255)
        draw=ImageDraw.Draw(im)
        draw.text((6,8),f"{name}: actual extracted skeletons (not generated axes)",fill=0)
        for k,size in enumerate((14,18,24)):
            draw.text((3,36+k*4*76),str(size)+"px",fill=0)
            ids=[]
            for i,ch in enumerate(LABELS):
                x0=80+i%9*90;y0=35+(k*4+i//9)*76
                draw.text((x0,y0),ch,fill=0)
                if stages[i] is None:continue
                m=stages[i][k][mode]
                im.paste(Image.fromarray(np.uint8(255-255*m)).resize((56,56),Image.Resampling.NEAREST),(x0,y0+15))
                if m.sum()>=2:ids.append(i)
            matrix=np.full((N,N),np.nan,np.float32)
            if len(ids)>1:
                refs=np.stack([legacy.point_vectors(np.argwhere(stages[i][k][mode])[:,::-1],[(1.,1.,False,0)])[0] for i in ids])
                for j in ids:
                    _,z=legacy.point_descriptor(stages[j][k][mode],legacy.FINE)
                    matrix[ids,j]=(refs@z.T).max(1)
            sym=np.maximum(matrix,matrix.T)
            pairs=[{"pair":LABELS[i]+LABELS[j],"similarity":float(sym[i,j])} for i,j in itertools.combinations(ids,2)]
            pairs.sort(key=lambda z:z["similarity"],reverse=True)
            rows[f"{size}/{name}"]={"complete":len(ids),"tested_pairs":len(pairs),
                                    "max":pairs[0]["similarity"] if pairs else None,
                                    "flags":sum(z["similarity"]>c.LIMIT for z in pairs),"worst":pairs[:10]}
            matrices[f"{size}/{name}"]=matrix
        im.save(out/f"{name}-skeletons.png")
    np.savez_compressed(out/"legacy-matrices.npz",**matrices)
    return {"missing":missing,"stages":rows}


def native_audit(paths):
    result={"native":{},"styles":{},"case":{},"sequence":{}}
    case=LABELS[:26]+LABELS[:26].upper()+LABELS[26:]
    for size in SIZES:
        a=masks(paths,size)
        result["native"][str(size)]={}
        for cond,q in native.interventions(a).items():
            for name,f in (("optical",native.optical),("pixel",native.pixel)):
                result["native"][str(size)][cond+"/"+name]=native.row_summary(f(q,a))
        ca=masks(paths,size,labels=case)
        result["case"][str(size)]=native.row_summary(native.optical(ca,ca),case)
    a=masks(paths,24);ca=masks(paths,24,labels=case)
    for style in STYLES:
        q=masks(paths,24,style);qc=masks(paths,24,style,case)
        result["styles"][style]={"base":native.row_summary(native.optical(q,a)),
                                  "case":native.row_summary(native.optical(qc,ca),case)}
    for k in "am0":
        strip,crop=native.sequence(a,a[LABELS.index(k)],round(ADV))
        for mode,z in (("strip",strip),("crop",crop)):
            result["sequence"][k+"/"+mode]=native.row_summary(native.optical(z,z))
    return result


def transform_audit(b,a,regions):
    tr=Transform(40,72)
    r,_,ret=tr.score(b,a)
    pairs=[{"pair":LABELS[i]+LABELS[j],"ids":[i,j],"raster_residual":float(min(r[i,j],r[j,i]))}
           for i,j in itertools.combinations(range(N),2)]
    pairs.sort(key=lambda q:q["raster_residual"])
    for p in pairs[:20]:
        i,j=p["ids"]
        p["continuous_region"]=affine.bidirectional(regions[i],regions[j],36)
    return {"pairs":pairs,"all_pairs":len(pairs),"continuous_pairs":20,"mass_ratio":ret,
            "limitation":"Continuous region search only on 20 weakest raster-ranked pairs."}


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=Basis(ADV,8,32,.30)
    a,initial=birth(b,b.empty(N))
    (out/"birth.json").write_text(json.dumps(initial,indent=2,allow_nan=False)+"\n")
    b,a,trace=optimize(b,a,out)
    mesh=v.Native(24,24)
    fine=mesh.mesh(.25)
    regions=[];parity=[]
    for q in a:
        parts=[affine.signed_region(mesh,b,q,m) for m in (mesh.meshes[-1],fine)]
        if any(g.is_empty or not g.is_valid for g in parts):raise ValueError("invalid signed field export")
        regions.append(parts[1])
        parity.append({"coarse_topology":list(v.curves.topology(parts[0])),
                       "fine_topology":list(v.curves.topology(parts[1])),
                       "mesh_difference":affine.distance(*parts),
                       "hausdorff":float(parts[0].boundary.hausdorff_distance(parts[1].boundary))})
    paths=[v.path(g) for g in regions]
    (out/"paths.json").write_text(json.dumps({"labels":LABELS,"advance":ADV,"paths":paths},allow_nan=False)+"\n")
    chart(paths,out)
    result={"status":"UNQUALIFIED_DIAGNOSTIC","source_commit":os.environ.get("GITHUB_SHA"),
            "full_alphabet_generated":True,"formal_synthesis_authorized":False,
            "protected_outcomes_read":False,"historical_seed_used":False,"legacy_threshold":c.LIMIT,
            "advance":ADV,"birth":initial,"initial":trace[0],"final":trace[-1],"transactions":len(trace)-1,
            "accepted_transactions":sum(bool(x.get("accepted")) for x in trace),"vector_parity":parity,
            "limitations":["uncalibrated template reader, not learned human recognition",
              "global order refinement, not adaptive local medial-axis and boundary integration",
              "frozen moment frame proposal gradients; full nonlinear reevaluation",
              "engineering cohesion/centering, no complete MDL or structural correspondence",
              "simulated styles, not production font/terminal hinting",
              "synthetic optical context, not lexical or human crowding",
              "no generated medial axes; raw and minimized extracted charts"]}
    (out/"partial.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["legacy"]=skeleton_audit(paths,out)
    (out/"partial.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["affine"]=transform_audit(b,a,regions)
    (out/"partial.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["native"]=native_audit(paths)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()


if __name__=="__main__":
    main(sys.argv[1])
