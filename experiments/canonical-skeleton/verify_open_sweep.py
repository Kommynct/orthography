"""Check the proposed path against its ancestor without importing the proposer."""
from math import floor

import numpy as np


def same(actual,expected,tol=1.e-10):
    a,b = np.asarray(actual),np.asarray(expected)
    assert a.shape==b.shape and np.isfinite(a).all()
    assert np.max(np.abs(a-b))<=tol


def check_change(before,after,r,signal,*,adjust=None):
    from verify_collective_transaction import graph_counts
    tips,hubs,cycles = graph_counts(before)
    if not cycles:
        from verify_routing import intervention
        return intervention(before,after,r)
    from joint_axis_restoration import Graph,arc_data,axis_quality,curves
    import autonomous_free_geometry as geometry
    assert tips==hubs and tips in (0,1) and cycles==1
    assert r["action"]=="open sweep" and graph_counts(after)==(2,0,0)
    def graph(z):
        return Graph(np.asarray(z["nodes"]),tuple(map(tuple,z["edges"])),np.asarray(z["handles"]))
    base,new = graph(before),graph(after)
    vertices = list(r["vertices"])
    n = len(vertices)
    assert n==len(set(vertices))>=4
    # Reconstruct the original path from the incident controls in either direction.
    pool = {}
    for (i,j),(p,_) in zip(base.edges,curves(base),strict=True):
        pool[i,j] = p
        pool[j,i] = p[::-1]
    s = np.arange(64)[:,None]/64.
    def samples(p):
        a,b,c,d = p
        return a+s*(3*(b-a)+s*(3*(a-2*b+c)+s*(d-a+3*(b-c))))
    points = np.vstack([samples(pool[i,j]) for i,j in
                        zip(vertices,vertices[1:]+vertices[:1],strict=True)])
    total = arc_data(base)[1].sum()
    perimeter = np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1).sum()
    same([r["total"],r["donor"]],[total,total-perimeter])
    assert (r["donor"]>0)==bool(tips)
    x,y,z = signal
    pressure,peak = r["load"]["pressure"],r["load"]["peak"]
    force = np.tanh(3.*(pressure-.25)+peak-.74+.5*bool(r["missing"]))
    blur = max(b*24./size for b,size in zip(geometry.c.CFG["simplification_blurs"],geometry.sr.SIZES,strict=True))
    width = .95+.025*z-.02*force
    room = width+1.+blur
    reach,depth = 4*room+.36*blur*x,2*room-width+blur*(.22*force+.19*y)
    same([r["blur"],r["width"]],[blur,width],1.e-12)
    options = r["options"]
    assert len(options)==n*(n-3)
    assert {(o["i"],o["j"]) for o in options}=={
           (i,(i+d)%n) for i in range(n) for d in range(2,n-1)}
    assert max(options,key=lambda v:(v["merit"],v["i"],v["j"])) is options[0]
    for o in reversed(options):
        i,j = o["i"],o["j"]
        start,stop = 64*i,64*i+64*((j-i)%n)
        v = np.take(points,np.arange(start,stop+1),axis=0,mode="wrap")
        frame = np.array([o["along"],o["side"]])
        same(frame@frame.T,np.eye(2),1.e-12)
        chord = np.linalg.norm(v[-1]-v[0])
        horizontal,vertical = ((v-v[0])@frame.T).T
        length = np.linalg.norm(np.diff(v,axis=0),axis=1)
        forward = np.min(np.diff(horizontal)/length)
        height = max(vertical)
        same([horizontal[-1],height,min(vertical),length.sum(),forward],
             [o["chord"],o["depth"],o["low"],o["length"],o["advance"]])
        assert abs(vertical[-1])<1.e-11 and abs(min(vertical))<=height+1.e-11
        a,b = chord/reach,height/depth
        value = min(a,b)-(.21+pressure)*abs(a-b)+.34*min(0.,forward)+.2*min(vertical)/depth
        value += np.dot([x,y],.11*frame[1]+.04*z*frame[0])
        same(o["merit"],value)
    # The final iteration above is the selected arc.
    saved = total-length.sum()
    same([r["released"],r["retained"]],[saved,length.sum()])
    scale = 1.+.08*np.tanh((saved-length.sum())/room)
    span = scale*(reach+.45*np.tanh((chord-reach)/room))
    rise = scale*(depth+.32*np.tanh((height-depth)/room))
    reserve = .36+.14*np.tanh(force+(total-perimeter)/room+.6*x)
    skew = .067*np.tanh(y+.5*force-.25*x)
    t = np.r_[0.,np.cumsum(length)]
    t /= t[-1]
    minimum = min(0.,forward*length.sum()/chord)
    blend = (.18-minimum)/(1.-minimum)
    same([r["span"],r["rise"],r["reserve"],r["skew"],r["blend"]],
         [span,rise,reserve,skew,blend])
    u = (1.-blend)*horizontal/chord+blend*t
    assert np.min(np.diff(u)/np.diff(t))>=.18-1.e-9
    y0 = vertical/height
    offset = y0*(1.+reserve*(1.-np.abs(y0)))*(1.+skew*(2*u-1.))
    xy = np.column_stack([span*(u-.5),rise*offset])
    walk = np.r_[0.,np.cumsum(np.hypot(*np.diff(xy,axis=0).T))]
    same(r["remeshed_length"],walk[-1])
    count = max(2,floor(walk[-1]/(2.73*width)))
    at = np.linspace(0.,walk[-1],count+1)
    knots = np.stack([np.interp(at,walk,v) for v in xy.T],axis=1)
    progress = np.interp(at,walk,t)
    if adjust is not None:
        knots = adjust(knots,r["relaxation"])
    else:
        assert "relaxation" not in r
    same(r["knots"],knots)
    same(r["progress"],progress)
    assert new.edges==tuple((k,k+1) for k in range(count))
    radii = width+.028*x*(progress-.5)+.024*np.sin(np.pi*progress)*force
    same(new.nodes[:,2],radii)
    factor = r["factor"]
    assert 0.<factor<=1.045 and np.min(radii)>.85
    drift = new.nodes[:,:2]-factor*knots@frame
    assert np.max(abs(drift-drift[0]))<=1.e-10
    diff = np.diff(knots,axis=0)
    slopes = [diff[0]]
    for a,b in zip(diff[:-1],diff[1:],strict=True):
        mid = []
        for left,right in zip(a,b,strict=True):
            slope = 0.
            if left*right>0.:
                mean = abs(2./(1./left+1./right))
                slope = np.sign(left)*min(mean,1.45*abs(left),1.45*abs(right))
            mid.append(slope)
        slopes.append(mid)
    slopes = factor*np.asarray([*slopes,diff[-1]])@frame
    for i,(p,_) in enumerate(curves(new)):
        same(3.*(p[1]-p[0]),slopes[i])
        same(3.*(p[3]-p[2]),slopes[i+1])
        assert (np.diff(p,axis=0)@frame[0]>0.).all()
    p,w = arc_data(new)
    centered = p-np.average(p,axis=0,weights=w)
    cost = np.maximum(np.hypot(centered[:,0]/9.,centered[:,1]/9.2)-.55,0.)**2
    mass = axis_quality(new)["ideal_area"]
    # Verify the lower feasible endpoint of the eighteen bisections
    # independently from the materialized path, recovering its old scale.
    cap = .94*geometry.LIMITS["generated_peripheral"][0]
    hi = min(1.045,72.*factor/mass)
    unit = hi/(2**18)
    tick = round(factor/unit)
    assert 0<tick<2**18 and abs(factor-tick*unit)<1.e-12
    if tick<2**18-1:
        upper = np.maximum(np.hypot(centered[:,0]/9.,centered[:,1]/9.2)*(tick+1)/tick-.55,0.)**2
        assert np.average(upper,weights=w)>cap-1.e-13,"next scale is also feasible"
    same(mass,r["predicted_mass"])
    same(np.dot(w,cost)/w.sum(),r["predicted_peripheral"],1.e-12)
    assert 0.<r["predicted_mass"]<=72. and 0.<=r["predicted_peripheral"]<=cap
