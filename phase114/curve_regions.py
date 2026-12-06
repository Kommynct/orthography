"""Adaptive continuous filled line/cubic rings; polygonal forward integration."""
import numpy as np
import shapely as S
from shapely.geometry import Polygon, MultiPolygon


def basis(t):
    t=np.asarray(t);u=1-t
    return np.stack((u**3,3*u*u*t,3*u*t*t,t**3),axis=-1)


def line_controls(a,b):
    return np.stack((a,(2*a+b)/3,(a+2*b)/3,b))


def distances_to_chord(p,a,b):
    d=b-a;den=d@d
    t=np.clip((p-a)@d/den,0,1) if den else np.zeros(len(p))
    return np.linalg.norm(p-a-t[:,None]*d,axis=-1)


def split(c):
    a=(c[:-1]+c[1:])*.5;b=(a[:-1]+a[1:])*.5;m=(b[0]+b[1])*.5
    return np.stack((c[0],a[0],b[0],m)),np.stack((m,b[1],a[2],c[3]))


def parameters(c,tol):
    pending=[(np.asarray(c),0.,1.)];out=[0.]
    while pending:
        q,a,b=pending.pop()
        if distances_to_chord(q[1:3],q[0],q[3]).max()<=tol:
            out.append(b)
        else:
            m=(a+b)*.5
            if m==a or m==b:raise ValueError('subdivision precision exhausted')
            l,r=split(q);pending.extend(((r,m,b),(l,a,m)))
    return np.array(out)


def flatten(c,tol):
    return basis(parameters(c,tol))@c


def fit_arc(p,tol):
    """Recursive arc-local line or cubic alternatives. No fixed control count."""
    stack=[p];out=[]
    while stack:
        q=stack.pop();a,b=q[0],q[-1]
        chord=distances_to_chord(q,a,b)
        if len(q)==2 or (chord.max()<=tol*.5 and S.LineString(q).hausdorff_distance(S.LineString([a,b]))<=tol*.5):
            out.append((False,line_controls(a,b)));continue
        arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        t=arc/arc[-1];B=basis(t)
        c=np.empty((4,2));c[0]=a;c[-1]=b
        c[1:3]=np.linalg.lstsq(B[:,1:3],q-B[:,0,None]*a-B[:,3,None]*b,rcond=None)[0]
        residual=np.linalg.norm(B@c-q,axis=1)
        # The bidirectional chord-path test also catches excursions between data points.
        if np.isfinite(c).all() and residual.max()<=tol*.5:
            flat=flatten(c,tol/8)
            if S.LineString(flat).hausdorff_distance(S.LineString(q))<=tol*.5:
                out.append((True,c));continue
        k=int(np.argmax(residual[1:-1]))+1
        stack.extend((q[k:],q[:k+1]))
    return out


def fit_ring(p,tol):
    # Two arcs split at distant positions, then independently refine as needed.
    p=np.asarray(p);p=np.roll(p,-int(np.argmin(p[:,0])),axis=0)
    k=int(np.argmax(np.linalg.norm(p-p[0],axis=1)))
    ring=fit_arc(p[:k+1],tol)+fit_arc(np.vstack((p[k:],p[0])),tol)
    # A loose approximation can collapse a tiny closed ring to two chords.
    # Preserve its original boundary rather than deleting the feature.
    if len(ring)<3:
        ring=[(False,line_controls(a,b)) for a,b in zip(p,np.roll(p,-1,axis=0))]
    return ring


def fit_region(g,tol):
    return [[fit_ring(np.asarray(r.coords)[:-1],tol) for r in (p.exterior,*p.interiors)] for p in S.get_parts(S.orient_polygons(g)) if not p.is_empty]


def safe_fit(g,tol,flat_tol=.005):
    """Try progressively finer geometric fits; exact polygon is the fallback."""
    attempts=[]
    for j in range(8):
        t=tol/2**j;curves=fit_region(g,t)
        q=region(curves,flat_tol);fine=region(curves,flat_tol/4)
        ok=q.is_valid and fine.is_valid and topology(q)==topology(g)==topology(fine)
        attempts.append({'fit_tol':t,'valid_topology':bool(ok)})
        if ok:return curves,attempts
    curves=[[[ (False,line_controls(a,b)) for a,b in zip(p,np.roll(p,-1,axis=0)) ] for p in [np.asarray(r.coords)[:-1] for r in (part.exterior,*part.interiors)]] for part in S.get_parts(S.orient_polygons(g)) if not part.is_empty]
    if not region(curves,flat_tol).equals(g):raise ValueError('exact fallback mismatch')
    attempts.append({'fit_tol':0.,'valid_topology':True});return curves,attempts

def tessellate(curves,tol):
    return [[[parameters(c,tol)[:-1] if cubic else np.array([0.]) for cubic,c in ring] for ring in part] for part in curves]


def sampled(curves,ts):
    return [[np.concatenate([basis(t)@c for (_,c),t in zip(ring,s)]) for ring,s in zip(part,ss)] for part,ss in zip(curves,ts)]


def region(curves,tol=.005,ts=None):
    pts=sampled(curves,tessellate(curves,tol) if ts is None else ts)
    parts=[Polygon(r[0],r[1:]) for r in pts]
    return MultiPolygon(parts) if len(parts)>1 else parts[0] if parts else Polygon()


def topology(g):
    parts=[p for p in S.get_parts(g) if not p.is_empty]
    return len(parts),sum(len(p.interiors) for p in parts)


def gradient(native,curves,ts,weight):
    """Derivative on frozen tessellation. Each knot belongs to its next segment."""
    pts=sampled(curves,ts);out=[]
    for part,params,points in zip(curves,ts,pts):
        gs=[]
        for ring,s,p in zip(part,params,points):
            d=native.gradient(p,weight);off=0
            local=[]
            for (cubic,c),t in zip(ring,s):
                g=basis(t).T@d[off:off+len(t)];off+=len(t);local.append(g)
            # Free endpoints are shared; line segments have no independent handles.
            for i,(cubic,c) in enumerate(ring):
                if not cubic:
                    local[i][0]+=2*local[i][1]/3+local[i][2]/3
                    local[i][3]+=local[i][1]/3+2*local[i][2]/3
                    local[i][1:3]=0
            for i,g in enumerate(local):
                local[(i+1)%len(local)][0]+=g[3];g[3]=0
            gs.append(local)
        out.append(gs)
    return out


def displaced(curves,delta,step):
    result=[]
    for part,dp in zip(curves,delta):
        result.append([])
        for ring,dr in zip(part,dp):
            moved=[]
            for i,((cubic,c),d) in enumerate(zip(ring,dr)):
                a=c[0]+step*d[0];b=c[3]+step*dr[(i+1)%len(dr)][0]
                q=np.stack((a,c[1]+step*d[1],c[2]+step*d[2],b)) if cubic else line_controls(a,b)
                moved.append((cubic,q))
            result[-1].append(moved)
    return result


def curve_step(native,curves,objective,weight,admissible,tol=.005):
    """Accept only fresh adaptive coverage, never the frozen-tessellation derivative."""
    ts=tessellate(curves,tol);g=region(curves,ts=ts);base=objective(g)
    d=gradient(native,curves,ts,weight)
    scale=max((float(np.linalg.norm(v,axis=1).max()) for part in d for ring in part for v in ring),default=0.)
    if scale==0:return curves,base,False
    for j in range(8):
        q=displaced(curves,d,-.5/(scale*2**j));z=region(q,tol)
        if not z.is_valid or z.is_empty or not admissible(g,z):continue
        v=objective(z)
        if v<base:return q,v,True
    return curves,base,False


def path_data(curves):
    def pt(p):return ' '.join(format(float(x),'.17g') for x in p)
    out=[]
    for part in curves:
        for ring in part:
            out.append('M '+pt(ring[0][1][0]))
            for cubic,c in ring:
                out.append(('C '+' '.join(pt(p) for p in c[1:])) if cubic else ('L '+pt(c[3])))
            out.append('Z')
    return ' '.join(out)


def svg(curves,w,h):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><path fill="black" fill-rule="nonzero" d="{path_data(curves)}"/></svg>'
