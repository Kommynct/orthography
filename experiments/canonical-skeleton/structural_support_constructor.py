"""Phase214: jointly allocate continuous structural support before vector birth.

A small finite numerical chart, not a catalog of shapes. All potential edges
are initially inactive; sites are freely movable and all gates can activate
or disappear. Only the exported graph is geometry. Relaxed arc-density
distances are construction proposals, never a replacement for exact checks.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.special import expit
from PIL import Image
import shapely as S

import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c
import vector_topology_constructor as v
import affine_region_exchange as affine
from trust_region import linear_step

N=4
K=6
EDGES=np.array(list(combinations(range(K),2)))
E=len(EDGES)
D=2*K+E
THRESHOLD=.5
SIDE=24
T,W=np.polynomial.legendre.leggauss(11)
T=(T+1)/2
W=W/2
ANGLES=tuple((flip,angle) for flip in (False,True) for angle in range(0,360,15))
MATRICES=np.stack([affine.rotation(math.radians(angle))@np.diag([-1. if flip else 1.,1.])
                   for flip,angle in ANGLES])
STAGES=("distinction","cohesion","distinction","polarization","distinction","polarization")
# These are the frozen physical engineering limits of Phase213, not
# recognition thresholds. Anonymous identities have the previous maximum
# generated-axis ceiling rather than an arbitrary prior identity assignment.
LIMITS={"peripheral":.013735261806159572,
        "generated_peripheral":[.0068141251715824495]*N,
        "erosion_dominant":1.,"erosion_retained":.4919431279620853}

def sites():
    # Numerical support chart; all coordinates become independent variables.
    # No pre-existing glyph, fixed anchor, assigned topology or motif.
    i=np.arange(K,dtype=float)
    angle=i*math.pi*(3-math.sqrt(5))
    return 12+5.7*np.sqrt((i+.5)/K)[:,None]*np.stack((np.cos(angle),np.sin(angle)),axis=1)

def empty():
    return np.concatenate((np.broadcast_to(sites().ravel(),(N,2*K)),np.zeros((N,E))),axis=1)

def unpack(q):
    return q[:2*K].reshape(K,2),q[2*K:]

def samples(q):
    xy,g=unpack(q)
    u,z=xy[EDGES[:,0]],xy[EDGES[:,1]]
    lengths=np.linalg.norm(z-u,axis=1)
    pos=u[:,None,:]*(1-T[None,:,None])+z[:,None,:]*T[None,:,None]
    weights=g[:,None]*lengths[:,None]*W
    return pos.reshape(-1,2),weights.ravel(),lengths

def splat(points,weights,matrices):
    # Broad density in a normalized coordinate frame; keep any escaped mass
    # as an explicit numerical guard instead of silently cropping information.
    xy=np.einsum("tij,nj->tni",matrices,points)*2.6+(SIDE-1)/2
    floor=np.floor(xy).astype(np.intp)
    f=xy-floor
    out=np.zeros((len(matrices),SIDE,SIDE),float)
    ids=np.broadcast_to(np.arange(len(matrices))[:,None],floor.shape[:2])
    for dx in (0,1):
        for dy in (0,1):
            ix,iy=floor[:,:,0]+dx,floor[:,:,1]+dy
            good=(ix>=0)&(ix<SIDE)&(iy>=0)&(iy<SIDE)
            wt=weights[None,:]*(f[:,:,0] if dx else 1-f[:,:,0])*(f[:,:,1] if dy else 1-f[:,:,1])
            np.add.at(out,(ids[good],iy[good],ix[good]),wt[good])
    retained=out.sum(axis=(1,2))/max(float(weights.sum()),1e-12)
    out=ndi.gaussian_filter(out,(0,1.05,1.05),mode="constant").reshape(len(matrices),-1)
    out/=np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-12)
    return out,retained

def connectivity(g,lengths):
    # Max-product paths: exactly 0 disconnected mass for connected binary
    # active supports, while fractional edges retain reversible continuity.
    A=np.eye(K)
    A[EDGES[:,0],EDGES[:,1]]=g
    A[EDGES[:,1],EDGES[:,0]]=g
    for k in range(K):
        A=np.maximum(A,A[:,k,None]*A[None,k,:])
    mass=np.zeros(K)
    np.add.at(mass,EDGES[:,0],g*lengths/2)
    np.add.at(mass,EDGES[:,1],g*lengths/2)
    mass/=max(float(mass.sum()),1e-12)
    return float(mass@(1-A)@mass)

def stats(q,transforms):
    pos,w,lengths=samples(q)
    if w.sum()<=1e-10:
        raise ValueError("inactive support has no normalized descriptor")
    mean=np.average(pos,axis=0,weights=w)
    d=pos-mean
    cov=(d.T*w)@d/w.sum()
    values,U=np.linalg.eigh(cov)
    whiten=(U*np.maximum(values,.025)**-.5)@U.T
    f,retained=splat(d@whiten.T,w,transforms)
    center=sr.center_rows(pos,w,a.ADV)
    _,g=unpack(q)
    guards=np.array([10-w.sum(),w.sum()-29,center["peripheral_excess"],
                     center["centroid_squared"],1.5-lengths.min(),1-retained.min()])
    return f,guards,connectivity(g,lengths),float((lengths*g*(1-g)).sum()/max(float(w.sum()),1e-12))

def activation(state):
    if state.shape!=(N,D) or np.any(state[:,2*K:]!=0):
        raise ValueError("collective activation requires every support inactive")
    # Allocate orthogonal directions in the broad continuous edge response
    # space, excluding total arc mass. No glyph is synthesized or selected
    # separately; all support weights are solved in one joint activation.
    q=state[0].copy();q[2*K:]=1.
    pos,_,lengths=samples(q)
    R=[]
    for i in range(E):
        z=pos.reshape(E,len(T),2)[i]-12
        f,_=splat(z/2.7,W*lengths[i],MATRICES[:1])
        R.append(f[0])
    _,_,Vh=np.linalg.svd(lengths[None,:],full_matrices=True)
    Z=Vh[1:].T
    _,s,V=np.linalg.svd(np.asarray(R).T@Z,full_matrices=False)
    if s[N-2]<1e-9:
        raise ValueError("insufficient support allocation rank")
    simplex=np.zeros((N,N-1))
    for i in range(N-1):
        scale=math.sqrt((i+1)*(i+2))
        simplex[:i+1,i]=1/scale
        simplex[i+1,i]=-(i+1)/scale
    directions=simplex@V[:N-1]@Z.T
    result=state.copy()
    for i,z in enumerate(directions):
        # A physical arc-mass constraint, not a feature count or topology quota.
        z=z/max(np.std(z),1e-9)
        lo,hi=-15.,15.
        for _ in range(50):
            mid=(lo+hi)/2
            weights=expit(3.5*(z-mid))
            if weights@lengths>18.:lo=mid
            else:hi=mid
        result[i,2*K:]=expit(3.5*(z-(lo+hi)/2))
    return result,{"empty_identities":N,"joint_birth_transactions":1,
                   "latent_sites":K,"potential_edges":E,"allocated_directions":N-1,
                   "singular_values":s[:N-1].tolist(),"initial_gates":result[:,2*K:].tolist()}

def full(state):
    z=[stats(q,MATRICES) for q in state]
    pair=[]
    for i,j in combinations(range(N),2):
        for target,source in ((i,j),(j,i)):
            scores=z[source][0]@z[target][0][0]
            winner=int(scores.argmax())
            pair.append((target,source,winner,float(scores[winner])))
    g=np.concatenate([q[1] for q in z])
    cohesion=np.array([q[2] for q in z])
    fraction=np.array([q[3] for q in z])
    return pair,g,cohesion,fraction

def fixed(state,witnesses):
    # Both identities in every active witness retain all local variables.
    ids=[sorted({0}|{k for i,j,k in witnesses if j==n}) for n in range(N)]
    z=[stats(q,MATRICES[ids[i]]) for i,q in enumerate(state)]
    sim=np.array([z[i][0][0]@z[j][0][ids[j].index(k)] for i,j,k in witnesses])
    return sim,np.concatenate([q[1] for q in z]),np.array([q[2] for q in z]),np.array([q[3] for q in z])

def snapshot(x,kind,witnesses=None):
    if witnesses is None:
        pair,g,cohesion,frac=full(x)
        p=np.array([q[3] for q in pair])
        witnesses=[q[:3] for q in pair]
    else:
        p,g,cohesion,frac=fixed(x,witnesses)
    if kind=="distinction":
        return p,np.r_[g,cohesion],witnesses
    if kind=="cohesion":
        return cohesion,np.r_[g,p],witnesses
    return frac,np.r_[g,cohesion,p],witnesses

def guard_limits(g,kind,pair,cohesion):
    # Relaxation is a numerical proposal, not physical admission. If its
    # initial geometry violates a physical proxy, do not move it further
    # from the target. Export must still pass the unchanged exact guards.
    ceiling=np.tile([0.,0.,LIMITS["generated_peripheral"][0],.12,0.,.02],N)
    ceiling=np.maximum(ceiling,g)
    if kind=="distinction":return np.r_[ceiling,cohesion]
    if kind=="cohesion":return np.r_[ceiling,np.full(len(pair),max(q[3] for q in pair))]
    return np.r_[ceiling,cohesion,np.full(len(pair),max(q[3] for q in pair))]

def transaction(state,kind):
    pair,g,cohesion,frac=full(state)
    p,h,witnesses=snapshot(state,kind)
    local_p,_,_=snapshot(state,kind,witnesses)
    if not np.allclose(local_p,p,atol=1e-10):
        raise ValueError("frozen primary witness mismatch")
    ceilings=guard_limits(g,kind,pair,cohesion)
    base=state.ravel()
    J=np.zeros((len(p),len(base)));L=np.zeros((len(h),len(base)))
    for k in range(len(base)):
        eps=.006 if k%D<2*K else .001
        lo=base.copy();hi=base.copy()
        if k%D>=2*K:
            lo[k]=max(0.,lo[k]-eps);hi[k]=min(1.,hi[k]+eps)
        else:
            lo[k]-=eps;hi[k]+=eps
        lp,lh,_=snapshot(lo.reshape(N,D),kind,witnesses)
        hp,hh,_=snapshot(hi.reshape(N,D),kind,witnesses)
        J[:,k]=(hp-lp)/(hi[k]-lo[k]);L[:,k]=(hh-lh)/(hi[k]-lo[k])
    lower=np.tile([4.,4.]*K+[0.]*E,N)
    upper=np.tile([20.,20.]*K+[1.]*E,N)
    radius=np.tile([.45]*(2*K)+[.20]*E,N)
    if np.any(base<lower) or np.any(base>upper):
        raise ValueError("invalid initial free support bounds")
    bounds=list(zip(np.maximum(lower-base,-radius),np.minimum(upper-base,radius)))
    delta,lp=linear_step(p,h,J,L,ceilings,bounds,full=True)
    record={"stage":kind,"primary_before":p.tolist(),"guards_before":h.tolist(),"lp":lp}
    if delta is None:
        return state,{**record,"reason":"unavailable"}
    pred=J@delta
    # Independent small directional check on the frozen correspondence.
    trial=(base+delta).reshape(N,D)
    if np.any(trial.ravel()<lower-1e-9) or np.any(trial.ravel()>upper+1e-9):
        raise ValueError("relaxed parameter bounds")
    small=(base+.025*delta).reshape(N,D)
    fp,_,_=snapshot(small,kind,witnesses)
    err=float(np.max(abs((fp-p)/.025-pred)))
    record.update(predicted_gain=float(p.max()-(p+pred).max()),directional_error=err)
    if err>.025 and err>.35*max(float(np.max(abs(pred))),1e-12):
        return state,{**record,"reason":"directional_derivative_unreliable"}
    np_,nh,_=snapshot(trial,kind)
    record.update(primary_after=np_.tolist(),guards_after=nh.tolist())
    if np.any(nh>ceilings+1e-7):
        return state,{**record,"reason":"relaxed_guard"}
    if np_.max()>=p.max()-1e-7:
        return state,{**record,"reason":"no_relaxed_gain"}
    return trial,{**record,"reason":"relaxed_accepted",
                  "changed_identities":int(np.count_nonzero(np.linalg.norm(trial-state,axis=1)>1e-8))}

def graph(q):
    xy,g=unpack(q)
    edges=EDGES[g>=THRESHOLD]
    if not len(edges):
        return a.Graph(np.empty((0,3)),(),np.empty((0,2,2)))
    used=np.unique(edges)
    lookup={int(j):i for i,j in enumerate(used)}
    nodes=np.column_stack((xy[used],np.full(len(used),1.10)))
    graph=a.Graph(nodes,tuple((lookup[int(i)],lookup[int(j)]) for i,j in edges),
                  np.zeros((len(edges),2,2)))
    # Recenter physical arc mass, never normalize its spatial spread.
    return a.recenter(graph)

def export(gs,out,label):
    desc=[];errors=[];paths=[]
    for i,g in enumerate(gs):
        if not len(g.edges):
            desc.append({"ink":np.zeros((112,112)),"stages":[]})
            paths.append("");errors.append([i,"empty_support"]);continue
        region=a.region(g,allow_disconnected=True)
        path=v.path(region);paths.append(path)
        try:
            d=a.describe(g,allow_disconnected=True)
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            d={"ink":v.raster(path,112),"stages":[]}
            errors.append([i,str(exc)])
        desc.append(d)
    data={"label":label,"graphs":[g.serial() for g in gs],"paths":paths,"errors":errors}
    # All available actual exports are presented even if extraction fails.
    if errors:
        data["structurally_feasible"]=False
        return data,desc,None,None
    rows=a.compare(desc)
    witnesses=sr.affine_audit([d["region"] for d in desc],a.LABELS)
    data.update(a.summary(desc,rows,witnesses))
    data["geometry_failures"]=a.geometry_failures(desc,LIMITS)
    data["structurally_feasible"]=bool(data["structurally_feasible"] and not data["geometry_failures"])
    data["mesh_parity"]=[{"difference":affine.distance(d["region"],a.region(g,v.FINE_TOL,allow_disconnected=True)),
                          "topology":list(v.curves.topology(a.region(g,v.FINE_TOL,allow_disconnected=True)))}
                         for g,d in zip(gs,desc)]
    return data,desc,rows,witnesses

def eligible(old,new,rows,newrows,w,nw):
    if new["errors"] or new["geometry_failures"]:return False,"geometry"
    if any(x["similarity"]<=sr.LIMIT<y["similarity"] for x,y in zip(rows,newrows)):
        return False,"new_skeleton_violation"
    if a.rank(newrows)>=a.rank(rows):return False,"no_exact_structural_gain"
    if any(not x["exact_control_tolerance_flag"] and y["exact_control_tolerance_flag"]
           for x,y in zip(w["pairs"],nw["pairs"])):return False,"new_exact_affine_duplicate"
    if min(x["residual"] for x in nw["pairs"])<min(x["residual"] for x in w["pairs"])-1e-8:
        return False,"worst_affine_regression"
    return True,"accepted"

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    x,birth=activation(empty())
    trace=[]
    seen=set()
    for kind in STAGES:
        key=(kind,x.tobytes())
        if key in seen:
            trace.append({"stage":kind,"reason":"duplicate_state_not_repeated"})
            continue
        seen.add(key)
        x,record=transaction(x,kind)
        trace.append(record)
        print(kind,record["reason"],flush=True)
    # The relaxed chart is not a glyph. This is the first materialization
    # of the jointly allocated support, with no independently admitted births.
    gs=tuple(graph(q) for q in x)
    data,desc,rows,w=export(gs,out,"Joint support birth")
    states=[("Joint support birth",gs,desc)]
    a.charts(states,out)
    result={"status":"STRUCTURAL_SUPPORT_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":birth,"relaxed_trace":trace,"final_support":x.tolist(),
            "limits":LIMITS,"initial":data,"trials":[],"accepted_transactions":0}
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    if rows is not None:
        try:
            a.parameter_bounds(gs)
            trial,proposal=a.smooth_proposal(gs,desc,rows,LIMITS,.45)
        except (ValueError,RuntimeError) as exc:
            trial=None;proposal={"reason":"solver_error","detail":str(exc)}
        if trial is not None:
            dd,ds,nr,nw=export(trial,out,"Continuous trial")
            states.append(("Continuous trial",trial,ds))
            ok,reason=eligible(data,dd,rows,nr,w,nw) if nr is not None else (False,"missing_extraction")
            result["trials"].append({"proposal":proposal,"result":dd,"decision":reason})
            if ok:
                result["accepted_transactions"]=1
                data=dd
        else:
            result["trials"].append({"proposal":proposal,"decision":"unavailable"})
    result["final"]=data
    result["limitations"]=[
        "Small six-site free-coordinate complete support chart only; finite numerical resolution, not a glyph catalog.",
        "Relaxed broad whitened arc density is a constructive surrogate, not a human model or exact affine/skeleton check.",
        "Gate activation/deactivation/reconnection permitted; full adaptive support creation, vertex merger/split and unrestricted signed regions remain open.",
        "Straight variable-radius graph realization, one continuous cubic refinement; radius transport derivative absent.",
        "Connected-body control retains Phase213 physical limits; meaningful disconnected identities not generally prohibited.",
        "Exact-copy tolerance is numerical; continuous moment-constrained affine search not an absence certificate.",
        "All historical and formal acceptance gates remain independent and unmodified; no reading or width optimization."
    ]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
