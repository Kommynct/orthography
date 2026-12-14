"""Phase210 numerical core; not a qualified observer or synthesis protocol.

A signed continuous field for every identity, simultaneous tangent-space birth,
and one exact nonlinear all-identity trust-region transaction. Separate optical,
boundary, void-proximity, geometry and competing-position optical-strip rows.
No glyph catalog, random search, corpus fit, or protected data.
"""
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial.legendre import legvander
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase117"))
from trust_region import Snapshot, Linearization, step


class FieldBasis:
    """Continuous polynomial coefficients, independent of integration samples.

    A smooth compact boundary envelope enforces the common cell. The polynomial
    order is a numerical resolution parameter, not a topology or stroke catalog.
    """
    def __init__(self, advance=22, order=4, resolution=48, transition=.30):
        if advance <= 0 or order < 1 or resolution < 8 or transition <= 0 or transition >= 1:
            raise ValueError("invalid field basis")
        self.advance = float(advance)
        self.order = order
        self.transition = transition
        self.terms = [(i, k-i) for k in range(order+1) for i in range(k+1)]
        self.d = len(self.terms)
        self.ny = resolution
        self.nx = max(1, round(resolution*advance/24))
        self.pitch = (24/self.ny, advance/self.nx)
        y = (np.arange(self.ny)+.5)*self.pitch[0]-12
        x = (np.arange(self.nx)+.5)*self.pitch[1]-advance/2
        xx, yy = np.meshgrid(x,y)
        self.xy = np.stack((xx,yy),axis=-1)
        self.B = self.design(self.xy)

    def design(self, xy):
        p = np.asarray(xy,float)
        if p.shape[-1] != 2 or not np.isfinite(p).all():
            raise ValueError("invalid coordinates")
        u,v = p[...,0]/(self.advance/2),p[...,1]/12
        inside = (abs(u)<1)&(abs(v)<1)
        u,v = np.clip(u,-1,1),np.clip(v,-1,1)
        envelope = np.where(inside,(1-u*u)*(1-v*v),0.)
        x,y = legvander(u,self.order),legvander(v,self.order)
        return np.stack([envelope*x[...,i]*y[...,j] for i,j in self.terms],axis=-1)

    def field(self, coeff, xy=None):
        return (self.B if xy is None else self.design(xy)) @ np.asarray(coeff,float)-1.

    def ink(self, coeff, xy=None):
        B = self.B if xy is None else self.design(xy)
        field = B@np.asarray(coeff,float)-1.
        t = np.clip((field+self.transition)/(2*self.transition),0.,1.)
        value = t*t*(3-2*t)
        derivative = 6*t*(1-t)/(2*self.transition)
        return value, derivative[...,None]*B

    def optical(self, a, size, blur=.65):
        # Actual fixed physical pitch; parameter/identity axes are not blurred.
        sigma = (24*blur/size/self.pitch[0],24*blur/size/self.pitch[1])
        return ndi.gaussian_filter(a,(*sigma,*([0.]*(a.ndim-2))),mode="constant")

    def empty(self,n):
        if n < 2:
            raise ValueError("need at least two identities")
        return np.zeros((n,self.d))

    def lift(self,coeff,new_order):
        """Exact nested basis embedding; no resampling of accepted shape."""
        if new_order < self.order:
            raise ValueError("cannot discard active degrees of freedom")
        result = FieldBasis(self.advance,new_order,self.ny,self.transition)
        a = np.asarray(coeff,float)
        out = np.zeros((*a.shape[:-1],result.d))
        out[...,:self.d] = a
        return result,out


def collective_birth(basis,state,target_mass=.18,field_radius=.28):
    """One simultaneous transaction from exactly empty signed fields.

    A local neutral activation reference computes a tangent metric; it is not
    an accepted identity. Project out first-order ink mass and both centroid
    numerators. Whiten the physical-response tangent subspace and allocate an
    equidistant simplex of directions to every identity at once. No candidate
    glyph pool or individually accepted initial shapes.
    """
    a = np.asarray(state,float)
    n = len(a)
    if a.shape != (n,basis.d) or n<2 or np.any(a!=0):
        raise ValueError("collective birth requires the exact all-empty state")
    if not 0<target_mass<.5 or field_radius<=0:
        raise ValueError("invalid numerical birth parameters")
    neutral = np.zeros(basis.d)
    lo,hi = 0.,12.
    neutral[0] = hi
    if basis.ink(neutral)[0].mean() < target_mass:
        raise ValueError("neutral activation unavailable")
    # Continuous scalar solve, not a shape search or repeated birth attempt.
    for _ in range(60):
        neutral[0]=(lo+hi)/2
        if basis.ink(neutral)[0].mean()<target_mass:
            lo=neutral[0]
        else:
            hi=neutral[0]
    neutral[0]=(lo+hi)/2
    _,J=basis.ink(neutral)
    flat=J.reshape(-1,basis.d)
    moments=np.column_stack((np.ones(len(flat)),basis.xy.reshape(-1,2)))
    nuisance=moments.T@flat/len(flat)
    _,singular,Vh=np.linalg.svd(nuisance,full_matrices=True)
    rank=int(np.sum(singular>max(singular[0],1.)*1e-10))
    Z=Vh[rank:].T
    response=basis.optical(J,18).reshape(-1,basis.d)@Z
    G=response.T@response/len(response)
    values,U=np.linalg.eigh(G)
    k=n-1
    if len(values)<k or values[-k]<=1e-10:
        raise ValueError("insufficient independent tangent directions; enlarge basis before birth")
    selected=values[-k:]
    W=(Z@U[:,-k:])/np.sqrt(selected)
    simplex=np.zeros((n,k))
    for i in range(k):
        q=np.sqrt((i+1)*(i+2))
        simplex[:i+1,i]=1/q
        simplex[i+1,i]=-(i+1)/q
    directions=simplex@W.T
    # Bound one simultaneous perturbation in physical field and coefficient space.
    field_change=directions@basis.B.reshape(-1,basis.d).T
    alpha=min(field_radius/max(float(np.max(abs(field_change))),1e-12),
              .75/max(float(np.max(abs(directions))),1e-12))
    delta=alpha*directions
    trial=neutral[None,:]+delta
    if not np.all(np.max(trial@basis.B.reshape(-1,basis.d).T-1,axis=1)>0):
        raise ValueError("joint birth did not activate every identity")
    tangent=delta@basis.optical(J,18).reshape(-1,basis.d).T
    tangent_distances=[float(np.mean((tangent[i]-tangent[j])**2)) for i,j in combinations(range(n),2)]
    return trial,{"empty_identities":n,"accepted_joint_transactions":1,
                  "neutral_soft_mass":float(basis.ink(neutral)[0].mean()),
                  "tangent_rank":int(np.sum(values>1e-10)),
                  "nuisance_rank":rank,"selected_eigenvalues":selected.tolist(),
                  "first_order_nuisance_max":float(np.max(abs(delta@nuisance.T))),
                  "tangent_pair_distances":tangent_distances,
                  "initial_soft_masses":[float(basis.ink(q)[0].mean()) for q in trial]}


@dataclass(frozen=True)
class Response:
    value: np.ndarray
    jac: dict


def negative_distance(a,b,n,d):
    """One commensurate negative squared distance; all derivatives named."""
    delta=a.value-b.value
    flat=delta.ravel()
    grad=np.zeros((n,d))
    for i in a.jac.keys()|b.jac.keys():
        if i in a.jac:
            grad[i]-=2*(flat@a.jac[i].reshape(-1,d))/len(flat)
        if i in b.jac:
            grad[i]+=2*(flat@b.jac[i].reshape(-1,d))/len(flat)
    return -float(np.mean(delta*delta)),grad.ravel()


class Problem:
    """All-pair/all-variable numerical objective and separate guard families.

    Optical margins are mathematical distances, not a calibrated learned reader.
    Void response is a differentiable local surrounded-background proxy, not
    counter/negative-space recognition. Context rows compare competing positions,
    substitutions and omissions, not just identical flanker strips.
    """
    def __init__(self,basis,n,contexts=(),sizes=(14,18,24),attenuation=True):
        self.b=basis
        self.n=n
        self.d=basis.d
        self.contexts=tuple(tuple(t) for t in contexts)
        if n<2 or any(len(t)!=3 or any(i<0 or i>=n for i in t) for t in self.contexts):
            raise ValueError("invalid diagnostic contexts")
        self.sizes=tuple(sizes)
        self.windows={"clean":np.ones(basis.xy.shape[:2])}
        if attenuation:
            for i,p in enumerate(((-basis.advance/4,0),(basis.advance/4,0),(0,-5),(0,5))):
                r=np.sum((basis.xy-np.asarray(p))**2,axis=-1)
                self.windows[f"atten{i}"]=1-.65*np.exp(-r/18)

    def unpack(self,params):
        a=np.asarray(params,float)
        if a.size!=self.n*self.d or not np.isfinite(a).all():
            raise ValueError("malformed joint parameters")
        return a.reshape(self.n,self.d)

    def build(self,params):
        a=self.unpack(params)
        raw=[self.b.ink(q) for q in a]
        primary,guards,pjac,gjac={},{},{},{}
        n,d=self.n,self.d
        def put(family,key,value,gradient):
            rows,jac=(primary,pjac) if family=="primary" else (guards,gjac)
            rows[key]=float(value)
            jac[key]=np.asarray(gradient,float).reshape(n*d)
        def local(key,i,value,gradient):
            z=np.zeros((n,d));z[i]=gradient
            put("guard",f"{key}/{i}",value,z)
        def pair(family,key,p,q):
            val,grad=negative_distance(p,q,n,d)
            put(family,key,val,grad)
        # Same units for the primary rows (mean-square optical ink response).
        for size in self.sizes:
            for name,window in self.windows.items():
                response=[Response(self.b.optical(ink*window,size),
                                   {i:self.b.optical(J*window[...,None],size)})
                          for i,(ink,J) in enumerate(raw)]
                for i,k in combinations(range(n),2):
                    pair("primary",f"optical/{size}/{name}/{i}/{k}",response[i],response[k])
        contours=[]
        voids=[]
        for i,(ink,J) in enumerate(raw):
            mass=float(ink.mean())
            dm=J.mean(axis=(0,1))
            local("mass_upper",i,mass,dm)
            local("mass_lower",i,-mass,-dm)
            xy=self.b.xy/np.array([self.b.advance/2,12.])
            numerator=np.mean(ink[...,None]*xy,axis=(0,1))
            dn=np.einsum("hwd,hwk->kd",J,xy)/(ink.size)
            scale=max(mass,1e-9)
            center=numerator/scale
            dc=dn/scale-(numerator[:,None]*dm[None,:]/scale**2 if mass>1e-9 else 0.)
            local("center_squared",i,center@center,2*center@dc)
            filtered=self.b.optical(ink,18)
            F=self.b.optical(J,18)
            def gradient(z):
                return np.stack((np.diff(z,axis=0,append=z[-1:]),
                                 np.diff(z,axis=1,append=z[:,-1:])),axis=2)
            contour,derivative=gradient(filtered),gradient(F)
            contours.append(Response(contour,{i:derivative}))
            rough=gradient(ink)
            dr=gradient(J)
            local("ink_gradient_energy",i,np.mean(rough*rough),
                  2*rough.ravel()@dr.reshape(-1,d)/rough.size)
            surround=self.b.optical(ink,14,blur=2.)
            S=self.b.optical(J,14,blur=2.)
            voids.append(Response((1-ink)*surround,{i:(1-ink[...,None])*S-surround[...,None]*J}))
        for i,k in combinations(range(n),2):
            pair("guard",f"boundary/{i}/{k}",contours[i],contours[k])
            pair("guard",f"void_proxy/{i}/{k}",voids[i],voids[k])
        def strip(ids):
            # Full physical concatenated strip with actual competing positions.
            # Blank is -1, not a learned blank identity.
            zero=np.zeros_like(raw[0][0])
            value=np.concatenate([zero if i==-1 else raw[i][0] for i in ids],axis=1)
            jac={}
            for i in sorted(set(ids)-{-1}):
                z=np.zeros_like(raw[0][1])
                jac[i]=self.b.optical(np.concatenate([raw[i][1] if k==i else z for k in ids],axis=1),18)
            return Response(self.b.optical(value,18),jac)
        for index,(l,m,r) in enumerate(self.contexts):
            reference=strip((l,m,r))
            alternatives={f"substitute/{k}":(l,k,r) for k in range(n) if k!=m}
            if l!=m:
                alternatives["swap_left"]=(m,l,r)
            if r!=m:
                alternatives["swap_right"]=(l,r,m)
            alternatives["omit_center"]=(l,-1,r)
            for name,ids in alternatives.items():
                pair("guard",f"context/{index}/{name}",reference,strip(ids))
        return Linearization(Snapshot(primary,guards),pjac,gjac)

    def evaluate(self,params):
        return self.build(params).value

    def linearize(self,params):
        return self.build(params)

    def transaction(self,params,radius,ceilings,bound=8.):
        p=self.unpack(params).ravel()
        if set(ceilings)!=set(self.evaluate(p).guards):
            raise ValueError("every named guard needs a ceiling")
        return step(p,radius,np.full_like(p,-bound),np.full_like(p,bound),
                    np.ones_like(p),self.linearize,self.evaluate,ceilings,full=True)


def numerical_controls():
    """Anonymous mathematical three-field control, no alphabet synthesis."""
    basis=FieldBasis(advance=22,order=3,resolution=24)
    empty=basis.empty(3)
    coeff,birth=collective_birth(basis,empty)
    problem=Problem(basis,3,contexts=((0,1,2),(2,0,1)),sizes=(14,18,24))
    base=problem.evaluate(coeff.ravel())
    # Explicit numerical proof bounds, not evidence-derived design or admission
    # thresholds. Preserve every named guard and exact trial verification.
    ceilings={}
    for key,value in base.guards.items():
        family=key.split("/")[0]
        if family=="mass_upper":
            ceilings[key]=.40
        elif family=="mass_lower":
            ceilings[key]=-.07
        elif family=="center_squared":
            ceilings[key]=.12
        elif family=="ink_gradient_energy":
            ceilings[key]=.10
        else:
            ceilings[key]=value+.01
    result=problem.transaction(coeff,.12,ceilings)
    after=problem.evaluate(result.x)
    return {"status":"NUMERICAL_CORE_UNQUALIFIED","alphabet_generated":False,
            "protected_outcomes_read":False,"historical_seed_used":False,
            "formal_synthesis_authorized":False,"birth":birth,
            "primary_rows":len(base.primary),"guard_rows":len(base.guards),
            "guard_families":sorted(set(k.split("/")[0] for k in base.guards)),
            "accepted":result.accepted,"reason":result.reason,"trace":result.trace,
            "worst_primary_before":max(base.primary.values()),
            "worst_primary_after":max(after.primary.values()),
            "identity_parameter_changes":np.linalg.norm(result.x.reshape(coeff.shape)-coeff,axis=1).tolist(),
            "guard_violations_after":[k for k,v in after.guards.items() if v>ceilings[k]],
            "limitations":["engineering optical distances only","no human calibration",
              "no affine witness exchange yet","no skeleton/configural guard integration yet",
              "no exact continuous vector export or adaptive topology transactions yet",
              "context optical strips not human context recognition","small numerical control only"]}


if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(numerical_controls(),indent=2,allow_nan=False)+"\n")
