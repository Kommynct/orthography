"""Phase210B: full-region affine witness and exact trial constraint exchange.

The witness is a geometric diagnostic, not a human-confusion model. Polygon
regions approximate a continuous signed field; report mesh sensitivity.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize_scalar
import shapely as S
from shapely import affinity
from shapely.geometry import Polygon
from PIL import Image, ImageDraw

import joint_inverse_core as core
import constructive_information as c
import vector_topology_constructor as v
import native_diagnostic as native

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SAMPLES=36
ROUNDS=3


def transform(g,M,t):
    M,t=np.asarray(M,float),np.asarray(t,float)
    return affinity.affine_transform(g,[M[0,0],M[0,1],M[1,0],M[1,1],t[0],t[1]])


def moments(g):
    """Area-uniform covariance, exact polygon integrals including holes."""
    if g.is_empty or not g.is_valid or g.area<=0:
        raise ValueError("empty or invalid region")
    mean=np.array([g.centroid.x,g.centroid.y])
    z=S.orient_polygons(affinity.translate(g,xoff=-mean[0],yoff=-mean[1]))
    area=xx=yy=xy=0.
    for part in S.get_parts(z):
        for ring in (part.exterior,*part.interiors):
            p=np.asarray(ring.coords)
            a,b=p[:-1],p[1:]
            x,y=a.T
            X,Y=b.T
            cross=x*Y-X*y
            area+=cross.sum()/2
            xx+=np.sum(cross*(x*x+x*X+X*X))/12
            yy+=np.sum(cross*(y*y+y*Y+Y*Y))/12
            xy+=np.sum(cross*(2*x*y+x*Y+X*y+2*X*Y))/24
    if abs(area-g.area)>1e-8*max(g.area,1.):
        raise ValueError("polygon integral mismatch")
    covariance=np.array([[xx,xy],[xy,yy]])/area
    values,U=np.linalg.eigh(covariance)
    if values[0]<=1e-12*values[-1]:
        raise ValueError("ill-conditioned full region")
    whiten=(U*values**-.5)@U.T
    color=(U*values**.5)@U.T
    return mean,covariance,whiten,color


def distance(a,b):
    # Bounded symmetric difference normalized by total area. No fit weights.
    return float(np.clip(a.symmetric_difference(b).area/(a.area+b.area),0.,1.))


def rotation(theta):
    return np.array([[math.cos(theta),-math.sin(theta)],
                     [math.sin(theta),math.cos(theta)]])


def witness(target,source,samples=SAMPLES):
    """Recover arbitrary nonsingular affine equivalence by area whitening.

    For exact affine copies, whitening makes the residual map orthogonal.
    For near matches, this is a particular moment-constrained witness search,
    not an exhaustive search over all possible non-moment-matching maps.
    Search both reflections and continuously refine every coarse local minimum.
    """
    ma,_,Wa,Ca=moments(target)
    mb,_,Wb,_=moments(source)
    a=transform(target,Wa,-Wa@ma)
    b=transform(source,Wb,-Wb@mb)
    delta=2*math.pi/samples
    found=[]
    coarse=[]
    for flip in (False,True):
        F=np.diag([-1. if flip else 1.,1.])
        def objective(theta):
            return distance(a,transform(b,rotation(theta)@F,np.zeros(2)))
        angles=np.arange(samples)*delta
        vals=np.array([objective(t) for t in angles])
        k=int(vals.argmin())
        coarse.append(float(vals[k]))
        minima=[i for i in range(samples) if vals[i]<=vals[i-1] and
                vals[i]<=vals[(i+1)%samples] and
                (vals[i]<vals[i-1] or vals[i]<vals[(i+1)%samples])]
        for i in sorted(set(minima+[k])):
            t=angles[i]
            opt=minimize_scalar(objective,bounds=(t-delta,t+delta),
                                method="bounded",options={"xatol":1e-12})
            found.extend(((float(vals[i]),float(t),flip),(float(opt.fun),float(opt.x),flip)))
    residual,theta,flip=min(found,key=lambda z:z[0])
    O=rotation(theta)@np.diag([-1. if flip else 1.,1.])
    M=Ca@O@Wb
    t=ma-M@mb
    matched=transform(source,M,t)
    s=np.linalg.svd(M,compute_uv=False)
    original=distance(target,matched)
    return {"residual":original,"whitened_residual":residual,"coarse_residual":min(coarse),
            "matrix":M.tolist(),"offset":t.tolist(),"reflection":bool(np.linalg.det(M)<0),
            "singular_values":s.tolist(),"axis_ratio":float(s[0]/s[-1]),
            "boundary_hausdorff":float(target.boundary.hausdorff_distance(matched.boundary)),
            "topology_target":list(v.curves.topology(target)),
            "topology_source":list(v.curves.topology(source)),
            "angular_samples_per_reflection":samples}


def bidirectional(a,b,samples=SAMPLES):
    return {"a_to_b":witness(b,a,samples),"b_to_a":witness(a,b,samples)}


def minimum(row):
    return min(z["residual"] for z in row.values())


def signed_region(native_mesh,basis,coeff,mesh):
    points,tri=mesh
    return native_mesh.region(points,tri,basis.field(coeff,points-12.),0.)


def extract(basis,coeff,native_mesh,meshes):
    a,b=[signed_region(native_mesh,basis,coeff,m) for m in meshes]
    if a.is_empty or b.is_empty or not a.is_valid or not b.is_valid:
        raise ValueError("field region unavailable")
    return a,b,{"coarse_area":float(a.area),"fine_area":float(b.area),
                "coarse_topology":list(v.curves.topology(a)),
                "fine_topology":list(v.curves.topology(b)),
                "mesh_difference":distance(a,b),
                "boundary_hausdorff":float(a.boundary.hausdorff_distance(b.boundary))}


def geometric_audit(basis,coeff,native_mesh,meshes):
    regions=[extract(basis,q,native_mesh,meshes) for q in coeff]
    rows={}
    for i,k in combinations(range(len(regions)),2):
        a,b=regions[i],regions[k]
        coarse=bidirectional(a[0],b[0],SAMPLES)
        # Independent denser angular audit on the finer region approximation.
        fine=bidirectional(a[1],b[1],2*SAMPLES)
        rows[f"{i}/{k}"]={"pair":[i,k],"coarse":coarse,"fine":fine,
                           "residual_mesh_sensitivity":abs(minimum(coarse)-minimum(fine))}
    return {"pairs":rows,"regions":[r[2] for r in regions],
            "paths":[v.path(r[1]) for r in regions]}


class FixedWitness:
    """Smooth signed-field comparison at a fixed adversarial affine witness.

    Sample the union of both possible supports, not just the target cell.
    Both identities have derivatives. This surrogate does not substitute for
    a fresh full-region witness after the trial.
    """
    def __init__(self,basis,target,source,row,name):
        self.i,self.j,self.name=target,source,name
        M=np.asarray(row["matrix"],float)
        t=np.asarray(row["offset"],float)+M@np.array([12.,12.])-12.
        inv=np.linalg.inv(M)
        corners=np.array([[a,b] for a in (-basis.advance/2,basis.advance/2) for b in (-12.,12.)])
        bounds=np.concatenate((corners,corners@M.T+t))
        lo,hi=bounds.min(0),bounds.max(0)
        pitch=min(basis.pitch)
        shape=np.maximum(1,np.ceil((hi-lo)/pitch).astype(int))
        if np.prod(shape)>100000:
            raise ValueError("affine guard integration exceeds fixed control budget")
        x,y=[lo[i]+(np.arange(shape[i])+.5)*(hi[i]-lo[i])/shape[i] for i in range(2)]
        xx,yy=np.meshgrid(x,y)
        points=np.stack((xx,yy),axis=-1)
        self.Ba=basis.design(points)
        self.Bb=basis.design((points-t)@inv.T)
        self.transition=basis.transition

    def response(self,B,q):
        t=np.clip((B@q-1.+self.transition)/(2*self.transition),0.,1.)
        a=t*t*(3-2*t)
        J=(6*t*(1-t)/(2*self.transition))[...,None]*B
        return a,J

    def row(self,a):
        v,J=self.response(self.Ba,a[self.i])
        w,K=self.response(self.Bb,a[self.j])
        return core.negative_distance(core.Response(v,{self.i:J}),
                                      core.Response(w,{self.j:K}),len(a),a.shape[1])


class GuardedProblem(core.Problem):
    def __init__(self,basis,n,contexts,witnesses):
        super().__init__(basis,n,contexts=contexts)
        self.witnesses=tuple(witnesses)

    def build(self,params):
        lin=super().build(params)
        guards=lin.value.guards.copy()
        jac=lin.guard_jac.copy()
        a=self.unpack(params)
        for w in self.witnesses:
            guards[w.name],jac[w.name]=w.row(a)
        return core.Linearization(core.Snapshot(lin.value.primary,guards),lin.primary_jac,jac)


def guard_ceilings(snapshot):
    # Exact same numerical proof ceilings as Phase210A for comparison.
    limits={}
    for key,value in snapshot.guards.items():
        family=key.split("/")[0]
        limits[key]={"mass_upper":.40,"mass_lower":-.07,"center_squared":.12,
                     "ink_gradient_energy":.10}.get(family,value if family=="affine" else value+.01)
    return limits


def new_witnesses(basis,audit,keys,round_index):
    out=[]
    for k in keys:
        row=audit["pairs"][k]
        i,j=row["pair"]
        for target,source,direction in ((j,i,"a_to_b"),(i,j,"b_to_a")):
            out.append(FixedWitness(basis,target,source,row["fine"][direction],
                                    f"affine/{round_index}/{source}/{target}"))
    return out


def violations(base,trial):
    # Strict nonregression relative to this numerical control, not a new
    # acceptance threshold or proof of transform discrimination. Report mesh
    # sensitivity separately, do not reinterpret it as empirical tolerance.
    return [k for k in base["pairs"] if minimum(trial["pairs"][k]["fine"])+1e-8
            <minimum(base["pairs"][k]["fine"])]


def replay_and_exchange(native_mesh,meshes):
    b=core.FieldBasis(22,3,24)
    a,birth=core.collective_birth(b,b.empty(3))
    contexts=((0,1,2),(2,0,1))
    p=core.Problem(b,3,contexts=contexts)
    snap=p.evaluate(a.ravel())
    ung=p.transaction(a,.12,guard_ceilings(snap))
    original=json.loads((HERE/"results/joint-inverse/joint-inverse-20261214-01/summary.json").read_text())
    if ung.accepted!=original["accepted"] or abs(max(p.evaluate(ung.x).primary.values())-
                                                  original["worst_primary_after"])>1e-10:
        raise ValueError("Phase210A numerical replay mismatch")
    base=geometric_audit(b,a,native_mesh,meshes)
    unguarded=geometric_audit(b,ung.x.reshape(a.shape),native_mesh,meshes)
    fixed=new_witnesses(b,base,list(base["pairs"]),0)
    history=[]
    final=a.copy()
    final_audit=base
    accepted=False
    # Fixed bound on inner constraint exchange; no stochastic restart, no
    # new birth, no change in primary rows/guard ceilings or trust radius.
    for iteration in range(ROUNDS):
        problem=GuardedProblem(b,3,contexts,fixed)
        initial=problem.evaluate(a.ravel())
        ceilings=guard_ceilings(initial)
        trial=problem.transaction(a,.12,ceilings)
        rec={"iteration":iteration,"witness_rows":len(fixed),"solver_accepted":trial.accepted,
             "reason":trial.reason,"trace":trial.trace,
             "trial_coefficients":trial.x.reshape(a.shape).tolist()}
        history.append(rec)
        if not trial.accepted:
            break
        audit=geometric_audit(b,trial.x.reshape(a.shape),native_mesh,meshes)
        rec["independent_audit"]=audit
        bad=violations(base,audit)
        rec["fresh_witness_regressions"]=bad
        if not bad:
            final=trial.x.reshape(a.shape)
            final_audit=audit
            accepted=True
            break
        if iteration+1<ROUNDS:
            fixed+=new_witnesses(b,audit,bad,iteration+1)
    return {"birth":birth,"initial_coefficients":a.tolist(),"initial":base,
            "unguarded":{"coefficients":ung.x.reshape(a.shape).tolist(),"audit":unguarded,
                         "primary_before":max(snap.primary.values()),"primary_after":max(p.evaluate(ung.x).primary.values()),
                         "fresh_witness_regressions":violations(base,unguarded)},
            "exchange":{"accepted":accepted,"rounds":history,"final_coefficients":final.tolist(),
                        "final":final_audit,"primary_after":max(p.evaluate(final.ravel()).primary.values()),
                        "changed_identities":np.linalg.norm(final-a,axis=1).tolist()}}


def analytic_controls():
    shapes=c.reachability()
    a=v.vectorize(shapes["junction"],v.FINE_TOL)
    ring=v.vectorize(shapes["closed"],v.FINE_TOL)
    parts=v.vectorize(shapes["disconnected"],v.FINE_TOL)
    line=v.vectorize(shapes["variable_radius"],v.FINE_TOL)
    combined=rotation(.43)@np.diag([1.7,.67])@rotation(-.29)@np.diag([-1.,1.])
    def moved(g,M,t):
        return transform(g,np.asarray(M,float),np.asarray(t,float))
    cases={"translation":(a,moved(a,np.eye(2),[3.,-4.])),
           "uniform_scale":(a,moved(a,1.4*np.eye(2),[-1.,2.])),
           "axis_scale":(a,moved(a,np.diag([1.35,.8]),[0.,0.])),
           "rotation":(a,moved(a,rotation(.37),[0.,0.])),
           "reflection":(a,moved(a,np.diag([-1.,1.]),[24.,0.])),
           "combined":(a,moved(a,combined,[4.,8.])),
           "combined_counter":(ring,moved(ring,combined,[4.,8.])),
           "combined_parts":(parts,moved(parts,combined,[4.,8.])),
           "different_connected":(a,line),"different_counter":(a,ring),
           "different_parts":(a,parts)}
    rows={}
    for name,(one,two) in cases.items():
        rows[name]={"expected":"different" if name.startswith("different") else "exact_transform",
                    "witnesses":bidirectional(one,two,2*SAMPLES)}
    return rows


def parse_path(data):
    """Only the archived exact polygon exporter grammar M x y L x y Z."""
    tokens=data.split()
    rings=[]
    i=0
    while i<len(tokens):
        if tokens[i]!="M":
            raise ValueError("unsupported archived polygon path")
        points=[[float(tokens[i+1]),float(tokens[i+2])]]
        i+=3
        while tokens[i]=="L":
            points.append([float(tokens[i+1]),float(tokens[i+2])])
            i+=3
        if tokens[i]!="Z":
            raise ValueError("unterminated archived polygon ring")
        i+=1
        rings.append(np.asarray(points,float))
    parts=[]
    exterior=None
    holes=[]
    for r in rings:
        q=np.roll(r,-1,axis=0)
        ccw=np.sum(r[:,0]*q[:,1]-q[:,0]*r[:,1])>0
        if ccw:
            if exterior is not None:
                parts.append(Polygon(exterior,holes))
            exterior,holes=r,[]
        else:
            if exterior is None:
                raise ValueError("hole before exterior")
            holes.append(r)
    if exterior is not None:
        parts.append(Polygon(exterior,holes))
    g=v.polygonal(S.union_all(parts))
    if g.is_empty or not g.is_valid:
        raise ValueError("invalid archived polygon")
    return g


def legacy_rows(a,b):
    rows={}
    aa,bb=v.engine.observer_skeleton_stages(a,c.CFG),v.engine.observer_skeleton_stages(b,c.CFG)
    for size,one,two in zip(c.CFG["skeleton_observer_sizes_px"],aa,bb):
        row={}
        for name,x,y in zip(("raw","minimized"),one,two):
            p,q=np.argwhere(x)[:,::-1],np.argwhere(y)[:,::-1]
            if min(len(p),len(q))<2:
                row[name]={"unavailable":"degenerate skeleton"}
            else:
                value=c.old_similarity(p,q)
                row[name]={"legacy_fine_cosine":value,"legacy_flag":value>c.LIMIT}
        rows[str(size)]=row
    return rows


def external_controls(native_mesh,mesh):
    env=json.loads((ROOT/"environment.json").read_text())["fonts"]
    family="DejaVu Sans Mono"
    ink,_=native.font_set(family,112,env[family])
    points,tri=mesh
    labels=native.LABELS
    def region(a):
        xy=points*len(a)/24-.5
        values=ndi.map_coordinates(a,xy[:,::-1].T,order=1,mode="constant",cval=0.)
        return native_mesh.region(points,tri,values,.5)
    fonts={}
    for label in ("bd","pq","cl","ox"):
        a,b=[ink[labels.index(k)] for k in label]
        ga,gb=region(a),region(b)
        fonts[label]={"region_source":"native raster threshold, triangulated at .25 em units",
                      "witnesses":bidirectional(ga,gb,2*SAMPLES),"legacy":legacy_rows(a,b)}
    rejected={}
    archive=json.loads((HERE/"results/visible-chain/visible-chain-20261214-01/summary.json").read_text())
    # Exposed negative controls; selection is the previously recorded worst
    # legacy pair in each named arm, not a hidden/independent outcome.
    for arm in ("18/region","18/visible_chain","22/region","22/visible_chain"):
        data=archive["interventions"][arm]
        def maximum(row):
            return max(q["legacy_fine_cosine"] for s in row["legacy"].values()
                       for q in s.values() if "legacy_fine_cosine" in q)
        selected=max(data["final_comparison"],key=maximum)
        i,j=selected["pair"]
        a,b=[parse_path(data["exports"][k]["path"]) for k in (i,j)]
        rejected[arm]={"pair":[i,j],"region_source":"archived exact polygon",
                       "witnesses":bidirectional(a,b,2*SAMPLES),
                       "archived_legacy":selected["legacy"],"archived_max_cosine":maximum(selected)}
    return fonts,rejected


def chart(replay,out):
    paths=[("Initial numerical control",replay["initial"]["paths"]),
           ("Old unguarded transaction",replay["unguarded"]["audit"]["paths"]),
           ("Witness-exchange result",replay["exchange"]["final"]["paths"])]
    img=Image.new("L",(600,32+len(paths)*120),255)
    dr=ImageDraw.Draw(img)
    dr.text((8,8),"Phase210A replay - mathematical controls, not an alphabet",fill=0)
    for row,(name,group) in enumerate(paths):
        y=32+row*120
        dr.text((8,y),name,fill=0)
        for i,p in enumerate(group):
            a=v.raster(p,112)
            img.paste(Image.fromarray(np.uint8(np.rint((1-a)*255))),(220+i*120,y))
    img.save(out/"numerical-controls.png")


def main(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    mesh=v.Native(24,24)
    meshes=(mesh.meshes[-1],mesh.mesh(.25))
    result={"status":"AFFINE_REGION_EXCHANGE_UNQUALIFIED","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"formal_synthesis_authorized":False,
            "legacy_threshold":c.LIMIT,"analytic_controls":analytic_controls()}
    result["replay"]=replay_and_exchange(mesh,meshes)
    chart(result["replay"],out)
    (out/"partial.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    result["font_controls"],result["rejected_controls"]=external_controls(mesh,meshes[1])
    result["limitations"]=["witness search moment-constrained for near matches; no exhaustive absence certificate",
                           "continuous field boundary approximated by triangulation; report mesh sensitivity",
                           "fixed smooth witness guards require independent full-region recheck",
                           "no empirical transform-confusion threshold, full structural or learned context model"]
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()


if __name__=="__main__":
    main(sys.argv[1])
