"""Coordinated path search inside the numerical worker. No challenge imports.

The primitive below joins arbitrary fixed endpoints using prescribed tangent
turns, free lengths and a minimum curvature radius. A zero turn is a line.
Closure belongs to the coordinate map, not to an acceptance penalty.
"""


def distribute(raw, total, lower):
    """Euclidean projection onto a simplex with component lower bounds."""
    free = total-float(np.sum(lower))
    if free<=0:
        raise ValueError("turn bounds")
    x = np.sort(raw-lower)[::-1]
    level = float(np.max((np.cumsum(x)-free)/np.arange(1,len(x)+1)))
    return lower+np.maximum(0.,raw-lower-level)


def close_lengths(vectors, goal, target, floor):
    """Small bounded displacement solve. Failure only declines this step.

    Start with the unconstrained projection. Clamp a violating length, project
    the remaining lengths, and decline rank loss. This active set need not
    find the global nearest feasible point.
    """
    free = np.ones(len(target),bool)
    result = floor.copy()
    while free.sum()>=2:
        rows = vectors[free]
        gram = rows.T@rows
        if np.linalg.det(gram)<1e-10:
            return None
        residual = goal-result[~free]@vectors[~free]-target[free]@rows
        result[free] = target[free]+rows@np.linalg.solve(gram,residual)
        gap = result-floor
        if gap.min()>=0:
            if np.max(np.abs(result@vectors-goal))<1e-11:
                return result
            return None
        k = int(gap.argmin())
        free[k] = False
        result[k] = floor[k]
    return None


def path_block(start,end,heading,turns,lengths,rho):
    """Chord displacement and circular Hermite handles with a straight limit."""
    angle = heading+np.r_[0.,np.cumsum(turns)]
    def unit(x):
        t = np.column_stack((np.cos(x),np.sin(x)))
        t[abs(t)<1e-14] = 0.
        return t
    tangent = unit(angle)
    mid = unit(angle[:-1]+turns/2)
    chord = mid*np.sinc(turns[:,None]/(2*math.pi))
    lower = np.maximum(1.51,rho*abs(turns))
    chosen = close_lengths(chord,end-start,lengths,lower)
    if chosen is None:
        return None
    pts = start+np.vstack((np.zeros(2),np.cumsum(chosen[:,None]*chord,axis=0)))
    pts[-1] = end
    factor = np.ones_like(turns)
    np.divide(4*np.tan(turns/4),turns,out=factor,where=turns!=0)
    size = (chosen*factor/3)[:,None]
    radii = np.full_like(turns,np.inf)
    np.divide(chosen,abs(turns),out=radii,where=turns!=0)
    return pts,tangent,size,radii


def coupled_chart(a,b):
    """Coordinate both anchored subpaths with smooth modes of curvature change."""
    vector = b[:2]-a[:2]
    radius = np.linalg.norm(vector)/2
    width = (a[2]+b[2])/2
    m = 2*max(2,math.ceil(math.pi*radius/(6*width)))
    half = m//2
    rho = 2*width
    dt = math.pi/m
    theta = np.arange(m+1)*dt
    base = np.column_stack((np.cos(theta),np.sin(theta)))
    null = np.linalg.qr(np.diff(base,axis=0),mode="complete")[0][:,2:]
    basis = np.kron(np.eye(2),null)
    # No preferred wavelength. Diagonalize the complete cyclic first
    # difference energy in the admissible displacement tangent space.
    diff = basis-np.roll(basis,1,axis=0)
    _,rotation = np.linalg.eigh(diff.T@diff)
    modes = basis@rotation
    modes /= np.max(abs(modes),axis=0)
    direction = vector/(2*radius)
    frame = np.stack((direction,[-direction[1],direction[0]]))
    ends = [np.zeros(2),np.array([-2*radius,0.])]
    def store(x):
        return np.ldexp(3*np.rint(np.ldexp(x,32)/3),-32)
    def decode(z):
        load = modes@z
        load /= max(1.,np.max(abs(load)))
        spans = []
        for side in range(2):
            w = load[m*side:m*(side+1)]
            lower = np.zeros(m)
            # Retain unique attachment poles. Interior spans can straighten.
            lower[[0,-1]]=dt/4
            for fraction in (1.,.5,.25,.125,0.):
                desired = dt*(1.-2*fraction*w)
                lengths = radius*dt*(1.+.5*fraction*w)
                turns = np.concatenate([distribute(desired[h:h+half],math.pi/2,
                                         lower[h:h+half]) for h in (0,half)])
                part = path_block(ends[side],ends[1-side],math.pi*(side+.5),
                                  turns,lengths,rho)
                if part is not None:
                    break
            if part is None:
                raise ValueError("unsupported anchor separation")
            spans.append(part)
        # One common knot for each incidence. Rebuild handles about the
        # stored knots so cardinal tangents are exact, including shared poles.
        pts = np.vstack([u[0][:-1] for u in spans])
        knots = store(b[:2]+pts@frame)
        knots[[0,m]] = [b[:2],a[:2]]
        tangent = np.vstack([u[1][:-1] for u in spans])@frame
        size = np.vstack([u[2] for u in spans])
        r = np.concatenate([u[3] for u in spans])
        following = np.roll(knots,-1,axis=0)
        end_tan = np.roll(tangent,-1,axis=0)
        left = np.where(tangent==0,knots,store(knots+size*tangent))
        right = np.where(end_tan==0,following,store(following-size*end_tan))
        flat = np.isinf(r)
        left[flat] = ((2*knots+following)/3)[flat]
        right[flat] = ((knots+2*following)/3)[flat]
        factor = np.clip((knots-a[:2])@direction/(2*radius),0.,1.)
        nodes = np.column_stack((knots,a[2]+factor*(b[2]-a[2])))
        nodes[[0,m]] = [b,a]
        return np.stack((knots,left,right,following),axis=1),nodes,r
    return decode,2*(m-2),radius,rho


def shortlist(tape,selected,decode):
    """Include the best model step, then spread the near leaders in physical space."""
    order = sorted(range(len(tape)),key=lambda k:tape[k]["value"])[:(len(tape)+1)//2]
    paths = {k:decode(np.array(tape[k]["step"])) for k in order}
    chosen = [selected]
    def distance(k):
        return min(np.linalg.norm(paths[k][1][:,:2]-paths[j][1][:,:2]) for j in chosen)
    while len(chosen)<5:
        chosen.append(max((k for k in order if k not in chosen),key=distance))
    return [dict(probe=k,program=public_state(*paths[k][:2]),
                 curvature=(1./paths[k][2]).tolist()) for k in chosen]


def propose(data):
    if data["policy"] not in ("fixed","coupled"):
        raise ValueError("unknown chart")
    chart_fn = chart if data["policy"]=="fixed" else coupled_chart
    return search(data,chart_fn,(1.,.5,.25),screen=True)


def choose(data):
    """Re-rank from public construction observations only. No new candidate."""
    slot = data["site"]
    maps = np.asarray(data["maps"])
    eye = np.eye(2)[None]
    others = []
    for row in data["pairs"]:
        if slot in row["pair"]:
            k = next(j for j in row["pair"] if j!=slot)
            others.append((k,row["witnesses"][str(k)]))
    order = [(c,j) for c in range(7) for j in range(1 if not c else 3)]
    scores = [[] for item in data["views"]]
    for c in range(7):
        anchors = [w[c] for k,w in others]
        plain = np.vstack([fields(w,eye) for w in anchors])
        warped = np.vstack([fields(w,maps) for w in anchors])
        for rows,view in zip(scores,data["views"],strict=True):
            for xy in view["clouds"][c]:
                forward = plain@fields(xy,maps).T
                reverse = (warped@fields(xy,eye)[0]).reshape(len(others),-1)
                sim = np.stack((forward,reverse),axis=1)
                maximum = sim.max(axis=2)
                rows.append(dict(directed=maximum.tolist(),indices=sim.argmax(axis=2).tolist(),
                    ties=(maximum[:,:,None]-sim<=1e-12).sum(2).tolist()))
    ranks = []
    for rows,view in zip(scores,data["views"],strict=True):
        if len(rows)!=len(order):
            raise ValueError("missing construction exposure")
        peak = float(np.max([r["directed"] for r in rows]))
        ranks.append((bool(view["veto"]),peak))
    return dict(selected=min(range(len(ranks)),key=lambda h:ranks[h]),
                order=order,others=[k for k,_ in others],ranks=ranks,scores=scores)
