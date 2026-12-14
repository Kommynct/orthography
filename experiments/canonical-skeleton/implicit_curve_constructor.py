"""Phase216: continuous implicit curved axes and independent signed regions.

All identities start empty. Free continuous level sets generate axes, not
fixed sites, chords, stroke families, or a bank of shapes. Actual cubic
sweeps and signed region edits are the exported geometry.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.fft import dct
from scipy.spatial import cKDTree
from skimage.measure import find_contours
import shapely as S

import joint_axis_restoration as a
import structural_restoration as sr
import structural_support_constructor as support
import physical_support_constructor as physical
import constructive_information as c
import vector_topology_constructor as v
import affine_region_exchange as affine
from trust_region import linear_step

N=a.N
K=5
D=K*K
P=3*D+3
LIMITS=support.LIMITS
FIT=.18
FINE=241
COARSE=121
ID=(1.,1.,False,0)

def cardinal(t):
    q=np.abs(t)
    z=np.where(q<1,(4-6*q*q+3*q*q*q)/6,
               np.where(q<2,(2-q)**3/6,0.))
    dz=np.sign(t)*np.where(q<1,-2*q+1.5*q*q,
                           np.where(q<2,-.5*(2-q)**2,0.))
    return z,dz

class Basis:
    """Local C2 field chart. Sites are integration coefficients, not vertices."""
    def __init__(self):
        self.centers=np.linspace(3.,21.,K)
        self.spacing=self.centers[1]-self.centers[0]
        z=(np.arange(48)+.5)*.5
        xx,yy=np.meshgrid(z,z)
        self.xy=np.stack((xx,yy),axis=-1)
        self.B=self.design(self.xy)
        self.mesh=v.Native(24,24)
        self.mesh_coarse=self.mesh.meshes[-1]
        self.mesh_fine=self.mesh.mesh(.25)
    def design(self,points,derivative=False):
        p=np.asarray(points,float)
        x,dx=cardinal((p[...,0,None]-self.centers)/self.spacing)
        y,dy=cardinal((p[...,1,None]-self.centers)/self.spacing)
        B=(y[..., :,None]*x[...,None,:]).reshape(*p.shape[:-1],D)
        den=B.sum(-1,keepdims=True)
        if np.any(den<1e-12):
            raise ValueError("outside continuous spline domain")
        if not derivative:return B/den
        X=(y[..., :,None]*dx[...,None,:]).reshape(B.shape)/self.spacing
        Y=(dy[..., :,None]*x[...,None,:]).reshape(B.shape)/self.spacing
        G=np.stack((X,Y),axis=-1)
        grad=(G*den[...,None]-B[...,None]*G.sum(-2,keepdims=True))/den[...,None]**2
        return B/den,grad
    def fields(self,q,points):
        B=self.design(points)
        f=B@q[:D]
        # The envelope is a physical domain, never an axis or filled seed.
        radial=np.linalg.norm((np.asarray(points)-12.)/[1.,1.02],axis=-1)
        gate=7.6-radial+B@q[D:2*D]
        edit=B@q[2*D:3*D]
        return f,gate,edit
    def radius(self,q,points):
        p=(np.asarray(points)-12.)/9.
        return 1.175+.325*np.tanh(q[-3]+p@q[-2:])

def empty():
    q=np.zeros((N,P))
    q[:,D:2*D]=-20.
    return q

def activate(b,state):
    if state.shape!=(N,P) or not np.array_equal(state,empty()):
        raise ValueError("requires exact joint empty curve-field state")
    # Allocate a simplex across a mixed, continuous, full-response subspace.
    # No neutral axis, neutral ink body, or identity-specific topology.
    xy=b.xy.reshape(-1,2)
    B=b.B.reshape(-1,D)
    w=np.exp(-np.sum((xy-12.)**2,axis=1)/70.)
    mean=(w@B)/w.sum()
    _,_,V=np.linalg.svd(mean[None,:],full_matrices=True)
    Z=V[1:].T
    _,s,U=np.linalg.svd(np.sqrt(w[:,None])*(B@Z),full_matrices=False)
    k=min(12,len(s))
    if k<N-1 or s[k-1]<=1e-10:
        raise ValueError("insufficient continuous field allocation rank")
    modes=Z@U[:k].T
    simplex=np.zeros((N,N-1))
    for j in range(N-1):
        scale=math.sqrt((j+1)*(j+2))
        simplex[:j+1,j]=1/scale
        simplex[j+1,j]=-(j+1)/scale
    # Mix across the retained numerical response bandwidth instead of
    # assigning the dominant rotation-equivalent modes to separate IDs.
    mix=dct(np.eye(k),axis=0,norm="ortho")
    directions=simplex@mix[1:N]@modes.T
    alternate=simplex@mix[-(N-1):]@modes.T
    out=state.copy()
    for i,(u,z) in enumerate(zip(directions,alternate)):
        f=B@u
        u=u/max(np.sqrt(w@(f*f)/w.sum()),1e-8)
        out[i,:D]=1.8*u
        g=B@z
        out[i,D:2*D]=.65*z/max(np.sqrt(w@(g*g)/w.sum()),1e-8)
        out[i,-3]=np.arctanh((1.10-1.175)/.325)
    return out,{"empty_identities":N,"joint_birth_transactions":1,
                "field_coefficients_per_identity":P,"response_rank":k,
                "response_singular_values":s[:k].tolist(),
                "initial_coefficients":out.tolist()}

def clip_chain(points,gate):
    """Clip a contour at continuously interpolated gate-zero crossings."""
    if np.all(gate>=0):return [points]
    if np.all(gate<0):return []
    closed=np.linalg.norm(points[0]-points[-1])<1e-8
    chunks=[];active=[points[0]] if gate[0]>=0 else []
    for x,y,g,h in zip(points[:-1],points[1:],gate[:-1],gate[1:]):
        if g>=0 and h>=0:active.append(y)
        elif g>=0 and h<0:
            active.append(x+g/(g-h)*(y-x))
            chunks.append(np.asarray(active));active=[]
        elif g<0 and h>=0:
            active=[x+g/(g-h)*(y-x),y]
    if active:chunks.append(np.asarray(active))
    if closed and gate[0]>=0 and len(chunks)>1:
        chunks=[np.vstack((chunks[-1],chunks[0][1:]))]+chunks[1:-1]
    return chunks

def sections(points):
    p=np.asarray(points,float)
    if len(p)<2:return []
    keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-8]
    p=p[keep]
    if len(p)<2:return []
    if np.linalg.norm(p[0]-p[-1])<1e-7:
        k=int(np.argmax(np.linalg.norm(p-p[0],axis=1)))
        return [p[:k+1],p[k:]] if 0<k<len(p)-1 else []
    return [p]

def contour_graph(b,q,n=FINE):
    z=np.linspace(0.,24.,n)
    xx,yy=np.meshgrid(z,z)
    pts=np.stack((xx,yy),axis=-1)
    f,gate,_=b.fields(q,pts)
    nodes=[];edges=[];handles=[];lookup={};chains=[];subvisual=[]
    def node(p):
        key=tuple(np.round(p,9))
        if key not in lookup:
            lookup[key]=len(nodes)
            nodes.append([*p,float(b.radius(q,p))])
        return lookup[key]
    for chain in find_contours(f,0.):
        p=chain[:,::-1]*24/(n-1)
        g=b.fields(q,p)[1]
        for clipped in clip_chain(p,g):
            length=float(np.linalg.norm(np.diff(clipped,axis=0),axis=1).sum())
            if length<.3:
                subvisual.append(length);continue
            chains.append(clipped)
            for section in sections(clipped):
                if len(section)<2:continue
                for cubic,controls in v.curves.fit_arc(section,FIT):
                    i,j=node(controls[0]),node(controls[-1])
                    if i==j:
                        raise ValueError("degenerate fitted closed segment")
                    edges.append((i,j));handles.append(a.as_handle(controls))
    g=a.Graph(np.asarray(nodes,float).reshape(-1,3),tuple(edges),
              np.asarray(handles,float).reshape(-1,2,2))
    return g,chains,subvisual

def signed_regions(b,q,mesh):
    points,tri=mesh
    z=b.fields(q,points)[2]
    add=b.mesh.region(points,tri,z,1.)
    cut=b.mesh.region(points,tri,-z,1.)
    return add,cut

def make_region(b,q,g,n=FINE,tol=v.TOL):
    if len(g.edges):
        base=a.region(g,tol,allow_disconnected=True)
    else:base=S.Polygon()
    add,cut=signed_regions(b,q,b.mesh_fine if n==FINE else b.mesh_coarse)
    region=v.polygonal(base.union(add).difference(cut))
    return region,{"add_area":float(add.area),"cut_area":float(cut.area),
                   "realized_add_area":float(region.difference(base).area),
                   "realized_cut_area":float(base.difference(region).area)}

def curvature(g):
    length=curved=0.;deviation=0.;count=0
    for p,r in a.curves(g):
        z=c.bezier(65)@p
        L=float(np.linalg.norm(np.diff(z,axis=0),axis=1).sum())
        d=float(v.curves.distances_to_chord(z,p[0],p[-1]).max())
        length+=L;deviation=max(deviation,d)
        if d>=.5:curved+=L;count+=1
    return {"maximum_chord_deviation":deviation,"broad_curved_edges":count,
            "broad_curved_arc_fraction":curved/max(length,1e-12)}

def exposure(chains):
    # Exclude adjacent arc samples, not all samples on the same curve:
    # folded-back/self-overlapping sections must also earn their exposure.
    records=[]
    for i,p in enumerate(chains):
        if len(p)<2:continue
        q=(p[:-1]+p[1:])/2
        w=np.linalg.norm(np.diff(p,axis=0),axis=1)
        arc=np.cumsum(w)-w/2
        sep=abs(arc[:,None]-arc[None,:])
        if np.linalg.norm(p[0]-p[-1])<1e-7:
            sep=np.minimum(sep,w.sum()-sep)
        distances=np.linalg.norm(q[:,None,:]-q[None,:,:],axis=2)
        distances[sep<physical.CLEAR*1.5]=np.inf
        dist=distances.min(1)
        other=[z for j,z in enumerate(chains) if j!=i]
        if other:dist=np.minimum(dist,cKDTree(np.concatenate(other)).query(q)[0])
        records.append(float(np.average(dist>=physical.CLEAR,weights=w)))
    return records

def export(b,x,label,out):
    gs=[];desc=[];paths=[];meta=[];errors=[]
    for i,q in enumerate(x):
        g,chains,short=contour_graph(b,q)
        region,edits=make_region(b,q,g)
        path=v.path(region)
        paths.append(path);gs.append(g)
        record={"curvature":curvature(g),"active_contours":len(chains),
                "subvisual_contour_lengths":short,"signed_edits":edits,
                "exposed_path_fractions":exposure(chains)}
        coarse,_,_=contour_graph(b,q,COARSE)
        cr,_=make_region(b,q,coarse,COARSE,v.FINE_TOL)
        record["mesh_parity"]={"difference":affine.distance(region,cr) if region.area+cr.area>0 else None,
                               "fine_topology":list(v.curves.topology(region)),
                               "coarse_topology":list(v.curves.topology(cr))}
        meta.append(record)
        try:
            if not len(g.edges) or region.is_empty:
                raise ValueError("no active generating curve or region")
            d=a.describe(g,allow_disconnected=True,region_override=region)
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            d={"ink":v.raster(path,112) if path else np.zeros((112,112)),"stages":[]}
            errors.append([i,str(exc)])
        desc.append(d)
    gs=tuple(gs)
    data={"label":label,"graphs":[g.serial() for g in gs],"paths":paths,
          "curve_fields":meta,"errors":errors,"structurally_feasible":False}
    if errors:return data,desc,None,None,gs
    rows=a.compare(desc)
    witnesses=sr.affine_audit([d["region"] for d in desc],a.LABELS)
    data.update(a.summary(desc,rows,witnesses))
    bad=a.geometry_failures(desc,LIMITS)
    for i,m in enumerate(meta):
        if any(f<=0. for f in m["exposed_path_fractions"]):
            bad.append([i,"nonlocal_exposure"])
        if m["subvisual_contour_lengths"]:
            bad.append([i,"subvisual_contour"])
    data["geometry_failures"]=bad
    data["structurally_feasible"]=bool(data["structurally_feasible"] and not bad)
    data["axis_survival"]=physical.survival(gs,desc)
    return data,desc,rows,witnesses,gs

def transport(b,x,gs,desc,rows):
    # Implicit-function transport of actual zero-set samples. Hold contour
    # correspondences fixed locally, then re-extract all actual geometry.
    base=[a.dense(g) for g in gs]
    designs=[];targets=[];tracks=[];arcs=[]
    for i,(g,d,p) in enumerate(zip(gs,desc,base)):
        B,G=b.design(p,True)
        designs.append((B,G));targets.append(B@x[i,:D])
        tree=cKDTree(p)
        tracks.append({k:(tree.query(q)[1],scale) for k,(q,scale) in d["physical"].items()})
        m,w=a.arc_data(g)
        arcs.append((m,w,tree.query(m)[1]))
    def move(coeff):
        dis=[]
        for i,p in enumerate(base):
            y=p.copy()
            for _ in range(3):
                B,G=b.design(y,True)
                f=B@coeff[i]-targets[i]
                grad=np.einsum("pdk,d->pk",G,coeff[i])
                den=np.sum(grad*grad,axis=1)
                if np.any(den<1e-9):
                    raise ValueError("singular local contour transport")
                y-=f[:,None]*grad/den[:,None]
            dis.append(y-p)
        return dis
    def predict(coeff):
        displacement=move(coeff);cache={}
        def feature(i,name,k):
            key=(i,name,k)
            if key not in cache:
                idx,scale=tracks[i][name]
                pts=desc[i]["points"][name]+displacement[i][idx]*scale
                cache[key]=a.old.point_vectors(pts,[ID if k<0 else a.old.FINE[k]])[0]
            return cache[key]
        pair=np.array([feature(r["target"],r["channel"],-1)@
                       feature(r["source"],r["channel"],r["transform"]) for r in rows])
        radial=np.array([sr.center_rows(m+displacement[i][idx],w,a.ADV)["peripheral_excess"]
                         for i,(m,w,idx) in enumerate(arcs)])
        return pair,radial
    return predict,move

def smooth(b,x,gs,desc,rows,radius):
    predict,move=transport(b,x,gs,desc,rows)
    base=x[:,:D].copy();flat=base.ravel()
    p=np.array([r["similarity"] for r in rows])
    fp,g=predict(base)
    if not np.allclose(fp,p,atol=3e-6):
        raise ValueError("actual witness base parity")
    J=np.empty((len(p),len(flat)));Kj=np.empty((N,len(flat)))
    for k in range(len(flat)):
        u=flat.copy();w=flat.copy();u[k]+=.025;w[k]-=.025
        a0,b0=predict(u.reshape(N,D));a1,b1=predict(w.reshape(N,D))
        J[:,k]=(a0-a1)/.05;Kj[:,k]=(b0-b1)/.05
    passing=p<=sr.LIMIT
    h=np.r_[g,p[passing]]
    L=np.vstack((Kj,J[passing]))
    # In an infeasible restoration state the proposal cannot worsen a
    # radial violation; exact original guard remains mandatory on export.
    ceilings=np.r_[np.maximum(g,LIMITS["generated_peripheral"]),np.full(int(passing.sum()),sr.LIMIT)]
    delta,lp=linear_step(p,h,J,L,ceilings,[(-radius,radius)]*len(flat),full=True)
    record={"lp":lp,"rows":len(p),"parameters":len(flat),"reason":"unavailable"}
    if delta is None:return None,record
    d=delta.reshape(N,D)
    pred=J@delta
    f,_=predict(base+.025*d)
    err=float(np.max(abs((f-p)/.025-pred)))
    gain=float(p.max()-(p+pred).max())
    record.update(predicted_gain=gain,directional_error=err,
                  changed_blocks=np.linalg.norm(d,axis=1).tolist())
    if gain<=1e-8 or (err>.02 and err>.35*max(float(np.max(abs(pred))),1e-12)):
        return None,{**record,"reason":"unreliable_or_no_gain"}
    # A field coefficient step is not a physical displacement bound.
    # Explicitly bound local axis motion before actual re-extraction.
    dis=move(base+d)
    max_motion=max(float(np.linalg.norm(z,axis=1).max()) for z in dis)
    record["maximum_physical_motion"]=max_motion
    if max_motion>1.5:
        return None,{**record,"reason":"outside_local_transport_radius"}
    result=x.copy();result[:,:D]+=d
    return result,{**record,"reason":"proposal"}

def skeleton_witness(desc,row):
    target,source=row["target"],row["source"]
    name=row["channel"]
    M=a.MATRICES[row["transform"]]
    P=desc[target]["points"][name];Q=desc[source]["points"][name]
    pp,sp=desc[target]["physical"][name];qq,sq=desc[source]["physical"][name]
    rp=np.linalg.norm(P-P.mean(0),axis=1).max()
    rq=np.linalg.norm((Q-Q.mean(0))@M.T,axis=1).max()
    M=np.diag(1/sp)@M@np.diag(sq)*(rp/rq)
    return M,pp.mean(0)-M@qq.mean(0)

def signed_proposal(b,x,desc,rows,w):
    # Actual skeleton witnesses guide new curve support; independent region
    # witnesses guide signed cuts/fills. Do not reward mere ink-mass change.
    points=b.xy.reshape(-1,2)
    B=b.B.reshape(-1,D)
    result=x.copy();details=[]
    for i,d in enumerate(desc):
        ink=d["ink"]
        def sample(ink,p):
            z=p[:,::-1]*len(ink)/24-.5
            return ndi.map_coordinates(ink,z.T,order=1,mode="constant",cval=0.,prefilter=False)
        own=sample(ink,points).reshape(48,48)
        rivals=[]
        for row in w["pairs"]:
            j,k=map(int,row["pair"])
            if i==j:other=k;witness=row["witnesses"]["b_to_a"]
            elif i==k:other=j;witness=row["witnesses"]["a_to_b"]
            else:continue
            M=np.asarray(witness["matrix"]);t=np.asarray(witness["offset"])
            rivals.append(sample(desc[other]["ink"],(points-t)@np.linalg.inv(M).T).reshape(48,48))
        rival=np.mean(rivals,axis=0)
        # Separate the generated and six actual skeleton channels. Every
        # incident pair contributes; no worst-rival-only construction.
        by_channel={name:[] for name in a.CHANNELS}
        for row in rows:
            if i not in row["pair"]:continue
            target,source=row["target"],row["source"]
            M,t=skeleton_witness(desc,row)
            name=row["channel"]
            if i==target:
                p=desc[source]["physical"][name][0]@M.T+t
            else:
                p=(desc[target]["physical"][name][0]-t)@np.linalg.inv(M).T
            dist=cKDTree(p).query(points)[0]
            by_channel[name].append(np.exp(-.5*(dist/.85)**2))
        # A proposed distinguishing region needs room under each abstraction,
        # not a benefit that disappears after simplification.
        density=np.stack([np.mean(z,axis=0) for z in by_channel.values()])
        rival_axis=density.max(0).reshape(48,48)
        own_axis=cKDTree(d["physical"]["axis"][0]).query(points)[0].reshape(48,48)
        f,g,_=b.fields(x[i],points)
        design,grad=b.design(points,True)
        df=np.einsum("pdk,d->pk",grad,x[i,:D])
        level_distance=(abs(f)/np.maximum(np.linalg.norm(df,axis=1),.08)).reshape(48,48)
        latent=np.exp(-.5*(level_distance/.85)**2)
        dist=ndi.distance_transform_edt(own<.35)*.5
        radial=np.linalg.norm(sr.radial_coordinates(points,a.ADV),axis=1).reshape(48,48)
        neighborhood=np.exp(-np.maximum(dist-1.8,0.)**2/3.)
        centered=np.clip((1.05-radial)/.35,0.,1.)
        gate_direction=(1-2*rival_axis)*latent*neighborhood*centered
        # Positive signed support should allocate a new latent path rather
        # than simply increase thickness of the existing axis. Negative
        # support cuts shared ink; it must survive the exact coverage guards.
        add=(1-own)*np.maximum(1-2*rival,0.)*(1-rival_axis)*latent
        add*=np.clip((own_axis-1.25)/1.25,0.,1.)
        cut=own*np.maximum(2*rival-1,0.)*rival_axis
        direction=(add-cut)*neighborhood*centered
        if d["quality"]["vector_topology"][0]>1:
            parts=list(S.get_parts(d["region"]))
            best=None
            from shapely.ops import nearest_points
            for u,z in combinations(parts,2):
                p,q=nearest_points(u,z)
                value=p.distance(q)
                if best is None or value<best[0]:best=(value,np.asarray(p.coords[0]),np.asarray(q.coords[0]))
            if best is not None:
                _,u,z=best
                v0=z-u
                t=np.clip((points-u)@v0/max(float(v0@v0),1e-9),0.,1.)
                bridge=np.exp(-np.sum((points-u-t[:,None]*v0)**2,axis=1)/2.).reshape(48,48)
                direction=np.maximum(direction,bridge)
        A=B.T@B+.25*np.eye(D)
        gate=np.linalg.solve(A,B.T@ndi.gaussian_filter(gate_direction,1.2).ravel())
        signed=np.linalg.solve(A,B.T@ndi.gaussian_filter(direction,1.2).ravel())
        result[i,D:2*D]+=1.6*gate
        result[i,2*D:3*D]+=2.4*signed
        details.append({"identity":i,"region_witnesses":len(rivals),
                        "structural_witnesses":sum(map(len,by_channel.values())),
                        "gate_change":float(np.linalg.norm(1.6*gate)),
                        "signed_change":float(np.linalg.norm(2.4*signed))})
    return result,{"reason":"joint_structural_topology_proposal","blocks":details}

def accept(base,new,rows,nr,w,nw):
    if nr is None:return False,"missing_extraction"
    if any(q["similarity"]<=sr.LIMIT<z["similarity"] for q,z in zip(rows,nr)):
        return False,"new_skeleton_violation"
    if any(not q["exact_control_tolerance_flag"] and z["exact_control_tolerance_flag"]
           for q,z in zip(w["pairs"],nw["pairs"])):
        return False,"new_exact_affine_duplicate"
    if min(q["residual"] for q in nw["pairs"])<min(q["residual"] for q in w["pairs"])-1e-8:
        return False,"worst_affine_regression"
    old={tuple(q) for q in base["geometry_failures"]}
    bad={tuple(q) for q in new["geometry_failures"]}
    if bad-old:return False,"new_geometry_failure"
    if a.rank(nr)>=a.rank(rows):return False,"no_exact_structural_gain"
    if bad and not bad<old:return False,"unrestored_geometry"
    return True,"restoration_progress" if bad else "accepted"

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=Basis();x,birth=activate(b,empty())
    data,desc,rows,w,gs=export(b,x,"Continuous curve birth",out)
    states=[("Continuous curve birth",gs,desc)]
    a.charts(states,out)
    result={"status":"IMPLICIT_CURVE_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":birth,"limits":LIMITS,
            "initial":data,"trace":[],"accepted_transactions":0}
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    seen=set()
    attempted=set()
    if rows is not None:
        for kind in ("continuous_field","signed_topology","continuous_field"):
            key=(kind,x.tobytes())
            if key in attempted:
                result["trace"].append({"kind":kind,"decision":"unchanged_state_not_repeated"})
                continue
            attempted.add(key)
            try:
                if kind=="continuous_field":trial,proposal=smooth(b,x,gs,desc,rows,.35)
                else:trial,proposal=signed_proposal(b,x,desc,rows,w)
            except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
                trial=None;proposal={"reason":"proposal_error","detail":str(exc)}
            rec={"kind":kind,"proposal":proposal}
            if trial is not None:
                signature=trial.tobytes()
                if signature in seen:
                    rec["decision"]="duplicate_proposal"
                else:
                    seen.add(signature)
                    dd,ds,nr,nw,gg=export(b,trial,kind,out)
                    states.append((kind,gg,ds))
                    rec["result"]=dd
                    ok,reason=accept(data,dd,rows,nr,w,nw)
                    rec["decision"]=reason
                    if ok:
                        x,data,desc,rows,w,gs=trial,dd,ds,nr,nw,gg
                        result["accepted_transactions"]+=1
            else:rec["decision"]="unavailable"
            result["trace"].append(rec)
            print(kind,rec["decision"],flush=True)
            a.charts(states,out)
            (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    result["final"]=data;result["final_coefficients"]=x.tolist()
    result["limitations"]=[
        "One free implicit level-set field per identity plus independent signed region edits; adaptive extra axis fields and local spline refinement remain open.",
        "Spline chart is finite numerical resolution, not fixed curve sites; local transport approximates actual extraction and can fail at topology changes.",
        "Curves are present during birth; contours fitted to actual cubic axes, independent signed addition/cut can modify regions.",
        "All exact legacy skeleton and affine guards retained; no calibrated near-equivalence, recognition or formal synthesis claim."
    ]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
