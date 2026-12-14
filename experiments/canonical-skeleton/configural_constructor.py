"""Development controls for whole-configuration inverse design (Phase206)."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize_scalar
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
import constructive_information as c
import engine
import skeleton_geometry as sk
import visible_skeleton as old

SEED=2026121407
STEPS=6
# Uniform scale disappears in the legacy normalization. Preserve every fine
# anisotropy ratio and angle (including both reflections), no coarse shortlist.
RATIOS=sorted({round(x/y,10) for x,y,_,_ in old.FINE})
FINE=[(r,1.,f,a) for r in RATIOS for f in (False,True) for a in range(0,360,15)]
IDENTITY=[(1.,1.,False,0)]
Y,X=np.mgrid[:32,:32]
WINDOWS=np.stack([np.ones((32,32))]+[
    (1-np.exp(-((X-x)**2+(Y-y)**2)/(2*5.**2)))**2
    for x,y in ((9,16),(23,16),(16,9),(16,23),(11,11),(21,21))],axis=-1).reshape(-1,7).astype(np.float32)

def rotation(a):
    return np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])

def affine_registration(target,source):
    """Affine-equivalence witness; inverse-closed bounded singular-value ratio."""
    a,b=c.normalize(target),c.normalize(source)
    def covariance(p):
        values,U=np.linalg.eigh(p.T@p/len(p))
        if values[0] < 1e-8*values[-1]:
            return None
        return (U*values**-.5)@U.T,(U*values**.5)@U.T
    ca,cb=covariance(a),covariance(b)
    if ca is None or cb is None:
        # Rank-deficient configurations do not define a whitening frame.
        return {"method":"rank_deficient_legacy",**c.directed_registration(a,b)}
    wa,sa=ca
    wb,sb=cb
    ta=cKDTree(a)
    bound=1.5/.67
    def witness(angle,flip,detail=False):
        q=rotation(angle)@np.diag([-1. if flip else 1.,1.])
        u,s,vh=np.linalg.svd(wb@q@sa)
        s[0]=min(s[0],s[1]*bound)
        matrix=(u*s)@vh
        z=c.normalize(b@matrix)
        distance=np.r_[ta.query(z)[0],cKDTree(z).query(a)[0]]
        err=float(np.mean(distance**2))
        if not detail:
            return err
        return {"method":"whitened_affine_witness","rms":math.sqrt(err),
                "q95":float(np.quantile(distance,.95)),"max":float(distance.max()),
                "axis_ratio":float(s[0]/s[1]),"matrix":matrix.tolist(),
                "reflection":bool(np.linalg.det(matrix)<0)}
    found=[]
    for flip in (False,True):
        seeds=[(witness(t,flip),t) for t in np.arange(24)*math.pi/12]
        for _,angle in sorted(seeds)[:3]:
            opt=minimize_scalar(lambda t:witness(t,flip),bounds=(angle-math.pi/12,angle+math.pi/12),
                                method="bounded",options={"xatol":1e-11})
            found.extend((witness(angle,flip,True),witness(opt.x,flip,True)))
    return min(found,key=lambda r:r["rms"])

def bidirectional(a,b):
    return {"a_to_b":affine_registration(b,a),"b_to_a":affine_registration(a,b)}

def geometry(shape):
    B=c.bezier(33)
    return np.concatenate([B@np.asarray(p) for p,r in shape.sweeps])

def split_cubic(values,t):
    v=np.asarray(values,float)
    a=(1-t)*v[:-1]+t*v[1:]
    b=(1-t)*a[:-1]+t*a[1:]
    m=(1-t)*b[0]+t*b[1]
    return np.stack((v[0],a[0],b[0],m)),np.stack((m,b[1],a[2],v[3]))

def branch(shape,index,t,target,bend):
    """Attach at a free continuous axis location, preserving original sweep."""
    p,r=shape.sweeps[index]
    l,h=split_cubic(p,t)
    lr,hr=split_cubic(r,t)
    anchor=l[-1]
    target=np.asarray(target,float)
    axis=target-anchor
    path=np.asarray(c.line(anchor,target))
    perp=np.array([-axis[1],axis[0]])/max(np.linalg.norm(axis),1e-9)
    path[1:3]+=bend*perp
    # Broad connected feature, independent radii inherited from local stroke
    # scale. No taper-to-zero or new hand-coded topology.
    radius=float(lr[-1])
    sweeps=list(shape.sweeps)
    sweeps[index:index+1]=[(l.tolist(),lr.tolist()),(h.tolist(),hr.tolist())]
    return c.Shape(tuple(sweeps),shape.edits).sweep(path,[radius]*4)

def bend(shape,axis,sign,amount):
    # A coherent deformation of ALL controls, with shared endpoint equality
    # preserved. Nonaffine displacement; no thickness-only repair.
    axis=np.asarray(axis,float)
    perpendicular=np.array([-axis[1],axis[0]])
    pts=geometry(shape)
    center=pts.mean(0)
    coords=(pts-center)@axis
    scale=max(float(np.max(np.abs(coords))),1.)
    result=c.Shape((),shape.edits)
    for p,r in shape.sweeps:
        p=np.asarray(p,float)
        t=(p-center)@axis/scale
        displacement=sign*amount*(1-np.minimum(t*t,1.))
        result=result.sweep(p+displacement[:,None]*perpendicular,r)
    return result

def propose_feature(shape,rival,advance,rng,directed):
    # Continuous target sites sampled inside the full current common cell.
    # Allocate a broad missing structural relation instead of a radius change.
    own,other=geometry(shape),geometry(rival)
    candidates=rng.uniform([-advance/2+2.,-8.5],[advance/2-2.,8.5],(32,2))
    own_tree=cKDTree(own)
    near,idx=own_tree.query(candidates)
    far=cKDTree(other).query(candidates)[0]
    valid=np.flatnonzero((near>3.)&(near<10.))
    if not len(valid):
        return shape
    if directed:
        center=(candidates+own[idx])/2
        centering=np.exp(-np.sum((center/np.array([advance/2,10.]))**2,axis=1))
        k=int(valid[np.argmax((np.minimum(near,far)*centering)[valid])])
    else:
        k=int(rng.choice(valid))
    edge=int(idx[k]//33)
    t=float(np.clip((idx[k]%33)/32, .08,.92))
    return branch(shape,edge,t,candidates[k],float(rng.uniform(-1.3,1.3)))

def axis_of(a,b,rng,directed):
    if not directed:
        angle=rng.uniform(0,2*math.pi)
        return np.array([math.cos(angle),math.sin(angle)])
    pts=np.vstack((geometry(a),geometry(b)))
    _,u=np.linalg.eigh(np.cov(pts.T))
    axis=u[:,-1]
    return axis if axis[1]>=0 else -axis

def proposals(shapes,pair,advance,rng,directed,step):
    i,j=pair
    a,b=shapes[i],shapes[j]
    axis=axis_of(a,b,rng,directed)
    amount=3.6 if step<3 else 2.
    # Same operator access and evaluation budget; only target/direction changes.
    for k in range(4):
        if k==0:
            x,y=bend(a,axis,1,amount),bend(b,axis,-1,amount)
        elif k==1:
            x,y=propose_feature(a,b,advance,rng,directed),bend(b,axis,1,amount)
        elif k==2:
            x,y=bend(a,axis,-1,amount),propose_feature(b,a,advance,rng,directed)
        else:
            x,y=propose_feature(a,b,advance,rng,directed),propose_feature(b,a,advance,rng,directed)
        new=list(shapes)
        new[i],new[j]=x,y
        yield tuple(new)

def describe(shape,advance,initial):
    # Same physical em across widths. Relative extent/area protections are
    # diagnostic anti-destruction controls, not production topology quotas.
    ink=c.mask(shape,112,97)
    q=c.quality(ink)
    if not c.feasible(ink,advance,True) or q["span"]<.82*initial["span"] or q["area"]<.75*initial["area"]:
        return None
    traces=[]
    try:
        stages=engine.observer_skeleton_stages(ink,c.CFG,traces)
    except (engine.InvalidGeometry,ValueError):
        return None
    result=[]
    mdl=[]
    for (_,mini),trace in zip(stages,traces):
        points=np.argwhere(mini)[:,::-1]
        if len(points)<2:
            return None
        z=old.point_vectors(points,FINE)
        ref=old.point_vectors(points,IDENTITY)[0]
        result.append((ref,z,(z*z)@WINDOWS))
        chains,_=sk._chains(mini)
        steps=[s for ch in trace.get("chains",[]) for s in ch.get("steps",[])]
        mdl.append({"chains":len(chains),"covered_primitives":len(steps),
                    "accepted_cost":sum(s["cost"] for s in steps if s["accepted"]),
                    "rejected_primitives":sum(not s["accepted"] for s in steps),
                    "fallback":trace.get("fallback"),"skeleton_points":len(points),
                    "topology":list(sk.topology(mini))})
    return {"ink":ink,"stages":stages,"geometry":q,"vectors":result,"mdl":mdl}

def directed_contrast(a,b):
    ref=a[0]; z=b[1]
    # Every fine transform and every localized attenuation, exact finite-grid
    # squared difference. No favorable selection of orientation or window.
    residual=(ref*ref)@WINDOWS + b[2] - 2*(z@(ref[:,None]*WINDOWS))
    residual=np.maximum(residual,0.)
    return residual.min(axis=0).astype(float)

def rows(desc):
    out=[]
    for i,a in enumerate(desc):
        for j in range(i+1,len(desc)):
            b=desc[j]
            r=np.stack([np.minimum(directed_contrast(x,y),directed_contrast(y,x))
                        for x,y in zip(a["vectors"],b["vectors"])])
            out.append({"pair":[i,j],"clean":r[:,0].tolist(),"attenuated":r[:,1:].min(axis=1).tolist()})
    return out

def key(rows):
    # Positive robust structural difference: lexicographic whole-set weakest
    # contrast (all transforms and windows); not an admission threshold.
    return tuple(sorted(min(r["attenuated"]) for r in rows))

def pack(shapes,desc,rr):
    return {"rows":rr,"geometry":[d["geometry"] for d in desc],"mdl":[d["mdl"] for d in desc],
            "ink_contrast":c.pair_rows([c.mask(s) for s in shapes])}

def solve(initial,advance,directed,seed):
    rng=np.random.default_rng(seed)
    initial_q=[c.quality(c.mask(s,112,97)) for s in initial]
    shapes=initial
    desc=[describe(s,advance,q) for s,q in zip(shapes,initial_q)]
    if any(d is None for d in desc):
        raise ValueError("initial diagnostic control unavailable")
    rr=rows(desc)
    trace=[pack(shapes,desc,rr)]
    n=0
    failures=0
    for step in range(STEPS):
        pair=min(rr,key=lambda r:min(r["attenuated"]))["pair"]
        best=(key(rr),shapes,desc,rr)
        for candidate in proposals(shapes,pair,advance,rng,directed,step):
            n+=1
            ds=list(desc)
            for i in pair:
                if candidate[i]!=shapes[i]:
                    ds[i]=describe(candidate[i],advance,initial_q[i])
            if any(d is None for d in ds):
                failures+=1
                continue
            r=rows(ds)
            k=key(r)
            if k>best[0]:
                best=(k,candidate,ds,r)
        _,shapes,desc,rr=best
        trace.append(pack(shapes,desc,rr))
    final=[]
    for i in range(len(shapes)):
        for j in range(i+1,len(shapes)):
            old_report=c.compare_masks(desc[i]["ink"],desc[j]["ink"])
            new={}
            for size,one,two in zip(c.CFG["skeleton_observer_sizes_px"],desc[i]["stages"],desc[j]["stages"]):
                p,q=np.argwhere(one[1])[:,::-1],np.argwhere(two[1])[:,::-1]
                new[str(size)]=bidirectional(p,q)
            final.append({"pair":[i,j],"legacy":old_report,"affine_minimized":new})
    return shapes,{"evaluations":n,"unavailable_proposals":failures,"trace":trace,
                   "final_shapes":[{"sweeps":s.sweeps,"edits":s.edits} for s in shapes],
                   "final_comparison":final}

def transform_controls():
    p=c.bezier(81)@np.asarray(c.control_set()[0][0].sweeps[0][0])
    q=c.bezier(81)@np.asarray(c.control_set()[0][2].sweeps[0][0])
    cases={"translate":p+[4,8],"uniform":1.4*p,"axis":p@np.diag([1.35,.8]),
           "rotate":p@rotation(.37),"reflect":p@np.diag([-1.,1.]),
           "combined":p@rotation(.31)@np.diag([1.7,1.])@rotation(-.43)@np.diag([-1.,1.])+[3,5],
           "bend":p+np.column_stack((.65*np.sin(np.linspace(0,np.pi,len(p))),np.zeros(len(p)))),
           "different":q}
    return {name:bidirectional(p,b) for name,b in cases.items()}

def charts(groups,out):
    c.chart(groups,out)
    generated=Image.new("L",(220+3*120,34+len(groups)*120),255)
    gd=ImageDraw.Draw(generated)
    mini=Image.new("L",(220+3*3*70,34+len(groups)*78),255)
    md=ImageDraw.Draw(mini)
    gd.text((8,8),"Generated continuous axes",fill=0)
    md.text((8,8),"Extracted minimized axes: 14 / 18 / 24 px",fill=0)
    for row,(name,ss) in enumerate(groups):
        y=34+row*120
        yy=34+row*78
        gd.text((8,y),name,fill=0)
        md.text((8,yy),name,fill=0)
        for i,s in enumerate(ss):
            for p,r in s.sweeps:
                points=c.bezier(97)@np.asarray(p)
                gd.line([tuple(v) for v in (points+12)*4.5+[220+i*120,y]],fill=0,width=2)
            stages=engine.observer_skeleton_stages(c.mask(s,112,97),c.CFG)
            for j,(_,m) in enumerate(stages):
                tile=Image.fromarray(np.uint8(255-255*m)).resize((64,64),Image.Resampling.NEAREST)
                mini.paste(tile,(220+i*210+j*70,yy))
    generated.save(out/"generated-axes.png")
    mini.save(out/"minimized-controls.png")

def main(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    result={"status":"CONFIGURAL_CONSTRUCTOR_CONTROLS_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
            "seed":SEED,"fine_transforms":len(FINE),"full_alphabet_generated":False,
            "formal_synthesis_authorized":False,"historical_seed_used":False,"protected_outcomes_read":False,
            "legacy_threshold":c.LIMIT,"transform_controls":transform_controls(),"interventions":{}}
    groups=[]
    for k,initial in enumerate(c.control_set()):
        groups.append((f"{k}/initial",initial))
        for advance in (18,22):
            for directed in (False,True):
                name=f"{k}/{advance}/{'directed' if directed else 'random'}"
                s,r=solve(initial,advance,directed,SEED+k)
                groups.append((name,s))
                result["interventions"][name]=r
                print("Completed "+name,flush=True)
                (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    charts(groups,out)
    (out/"partial.json").unlink()
    result["files"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))}
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main(sys.argv[1])
