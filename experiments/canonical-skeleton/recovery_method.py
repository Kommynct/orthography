"""Numerical source for the isolated worker. No project imports or reference programs.

One chart for lifting a rank-one collision. Opening a loop replaces the
collapsed component in the editable program. No acceptance test lives here.
"""


def fields(cloud,maps):
    # Same optical comparison field. Uses the proposed axis as a predictor
    # for the new extractions. No claim about the derivative of thinning.
    u = np.asarray(cloud,float)
    xy = (u-u.mean(0))@maps.transpose(0,2,1)
    radius = np.sqrt((xy**2).sum(2).max(1))
    xy = xy*(11.75/radius[:,None,None])+15.75
    ij = xy.astype(int)
    ox,oy = (xy-ij).transpose(2,0,1)
    pixel = 1024*np.arange(len(maps))[:,None]+32*ij[:,:,1]+ij[:,:,0]
    a = np.zeros(len(maps)*1024)
    for k,w in ((0,(1-ox)*(1-oy)),(1,ox*(1-oy)),(32,(1-ox)*oy),(33,ox*oy)):
        a += np.bincount((pixel+k).ravel(),w.ravel(),minlength=a.size)
    z = nd.gaussian_filter1d(a.reshape(-1,32,32),1.15,axis=1)
    z = nd.gaussian_filter1d(z,1.15,axis=2).reshape(len(maps),-1)
    return z/np.linalg.norm(z,axis=1)[:,None]


def span(program):
    """Is the entire axis collinear and the component an interval?"""
    graph = program["graph"]
    nodes = np.asarray(graph["nodes"])
    links = np.asarray(graph["edges"])
    degree = np.bincount(links.ravel(),minlength=len(nodes))
    tips = np.flatnonzero(degree==1)
    if len(tips)!=2 or max(degree)>2:
        return None
    a,b = nodes[tips]
    if tuple(a[:2])>tuple(b[:2]):
        a,b = b,a
    tangent = b[:2]-a[:2]
    normal = np.array([-tangent[1],tangent[0]])
    if (np.any((nodes[:,:2]-a[:2])@normal) or
        np.any(np.asarray(graph["handles"]).reshape(-1,2)@normal)):
        return None
    return a,b


def chart(a,b):
    """Integrate curvature radii. Constrain only the two half displacements.

    Approximate constant curvature pieces by cubics. Each side has a full
    orthonormal basis of admissible variations in the chosen resolution.
    """
    radius = np.linalg.norm(b[:2]-a[:2])/2
    scale = (a[2]+b[2])/2
    m = 2*max(2,math.ceil(math.pi*radius/(6*scale)))
    u = (b[:2]-a[:2])/(2*radius)
    frame = np.stack((u,[-u[1],u[0]]))
    t = np.arange(m+1)*math.pi/m
    normals = np.column_stack((np.cos(t),np.sin(t)))
    normals[[0,m//2,m]] = [[1,0],[0,1],[-1,0]]
    normals = np.concatenate((normals,-normals[1:]))@frame
    delta = np.diff(normals,axis=0)
    tangent = normals[:,::-1]*[-1.,1.]
    kernel = np.linalg.qr(delta[:m],mode="complete")[0][:,2:]
    lower = max(2*scale,1.51/(2*math.sin(math.pi/(2*m))))
    if radius<=lower:
        raise ValueError("chart cannot preserve span regularity")
    # The maximum step is set by the physical length and overlap constraints.
    def decode(z):
        movement = (z.reshape(2,-1)@kernel.T).ravel()
        step = (radius-lower)/max(1.,np.max(-movement))
        r = radius+step*movement
        arc = np.vstack([b[:2],b[:2]+np.cumsum(delta*r[:,None],axis=0)])
        arc[[m,2*m]] = [a[:2],b[:2]]
        h = r[:,None]*(4*math.tan(math.pi/(4*m))/3)
        left,right = arc[:-1]+h*tangent[:-1],arc[1:]-h*tangent[1:]
        # Keep axis-aligned extreme tangents after converting absolute handles
        # to offsets. Numerical grid finer than the overlay precision.
        def store(x):
            return np.ldexp(3*np.rint(np.ldexp(x,32)/3),-32)
        # Quantize each free knot once. Both incident spans must refer to
        # the exact input pole even when it lies off the numerical grid.
        knots = store(arc[:-1])
        knots[[0,m]] = [b[:2],a[:2]]
        arc = np.vstack((knots,knots[0]))
        left,right = store(left),store(right)
        for coord in range(2):
            if tangent[0,coord]==0:
                left[[0,m],coord] = [b[coord],a[coord]]
                right[[m-1,-1],coord] = [a[coord],b[coord]]
        # Keep the old radii. Interpolate by projection along the old chord.
        factor = np.clip((arc[:-1]-a[:2])@u/(2*radius),0.,1.)
        widths = a[2]+factor*(b[2]-a[2])
        nodes = np.column_stack((arc[:-1],widths))
        nodes[[0,m]] = [b,a]
        return np.stack((arc[:-1],left,right,arc[1:]),axis=1),nodes,r
    return decode,2*(m-2),radius,lower


def samples(p):
    t = np.linspace(0.,1.,97)
    u = 1-t
    basis = np.stack((u**3,3*t*u*u,3*t*t*u,t**3),axis=1)
    clouds = []
    lengths = []
    for path in basis@p:
        lengths.append(np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()])
        s = lengths[-1]
        t = np.linspace(0.,s[-1],max(3,math.ceil(s[-1]/.35)+1))
        clouds.append(np.column_stack([np.interp(t,s,c) for c in path.T]))
    return np.vstack(clouds),np.array([l[-1] for l in lengths])


def public_state(p,nodes):
    n = len(nodes)
    edges = [[i,(i+1)%n] for i in range(n)]
    return dict(nodes=nodes.tolist(),edges=edges,controls=p.tolist(),added="",cut="")


def propose(data):
    return search(data,chart,(1.,.5,.25,.125))


def search(data,coordinates,scales,*,screen=False):
    members,pairs = data["members"],data["pairs"]
    bad = [set(z["pair"]) for z in pairs if z["failures"]]
    choices = [(i,span(m["state"])) for i,m in enumerate(members)
               if bad and all(i in edge for edge in bad)]
    choices = [(i,ends) for i,ends in choices if ends is not None]
    if len(choices)!=1:
        return dict(reason="no unique covering interval",attempt=None)
    i,(a,b) = choices[0]
    decode,dim,radius,minimum = coordinates(a,b)
    maps = np.array(data["maps"])
    identity = np.eye(2)[None]
    worst = max(max(z["peaks"]) for z in pairs)
    rivals = []
    for z in pairs:
        if i not in z["pair"]:
            continue
        other = next(k for k in z["pair"] if k!=i)
        witnesses = z["witnesses"][str(other)]
        for channel,xy in enumerate(witnesses):
            rivals.append((other,channel,xy,max(z["peaks"])>=worst-1e-12))
    fixed = np.vstack([fields(z[2],identity) for z in rivals])
    transformed = np.vstack([fields(z[2],maps) for z in rivals])
    count = len(maps)
    use = np.array([z[3] or screen or data["policy"]=="all" for z in rivals])
    tape = []
    if not use.any():
        raise ValueError("no incident rival")
    def evaluate(z):
        p,nodes,r = decode(z)
        points,lengths = samples(p)
        weights = nodes[:,2]+np.roll(nodes[:,2],-1)
        area = float(lengths@weights)
        normalized = (points-12.)/[9.,9.2]
        outer = np.mean(np.maximum(0.,np.linalg.norm(normalized,axis=1)-.55)**2)
        forward = fixed@fields(points,maps).T
        reverse = (transformed@fields(points,identity)[0]).reshape(-1,count)
        scores = np.stack((forward,reverse),axis=1).reshape(len(rivals),-1)
        peak = scores.max(axis=1)
        idx = scores.argmax(axis=1)
        # Physical screening cost is shared across both information policies.
        budget = max(0.,area-75.)/75 + max(0.,12.-area)/12
        concentration = max(0.,outer-data["peripheral"])
        value = float(peak[use].max()+budget+concentration)
        tape.append(dict(step=z.tolist(),predicted=peak.tolist(),winners=idx.tolist(),
                         ties=((peak[:,None]-scores)<=1e-12).sum(1).tolist(),
                         value=value,area=area,peripheral=float(outer)))
        return len(tape)-1
    zero = np.zeros(dim)
    selected = evaluate(zero)
    history = [selected]
    for scale in scales:
        u = np.array(tape[selected]["step"])
        candidates = [selected]
        for direction in np.eye(dim):
            for sign in (-1,1):
                candidates.append(evaluate(u+sign*scale*direction))
        selected = min(candidates,key=lambda k:tape[k]["value"])
        history.append(selected)
    controls,nodes,r = decode(np.array(tape[selected]["step"]))
    # Log the numerical rank of the first symmetric differences for this
    # predictor only. Do not infer a gradient through the optical pipeline.
    responses = np.array([q["predicted"] for q in tape[1:2*dim+1]])
    diff = (responses[1::2]-responses[::2])/2
    singular = np.linalg.svd(diff,compute_uv=False)
    result = dict(slot=i,attempt=public_state(controls,nodes),policy=data["policy"],
                radius=radius,minimum_radius=minimum,curvatures=(1./r).tolist(),rank=dim,
                order=[[k,c] for k,c,_,_ in rivals],history=history,tape=tape,
                included=use.tolist(),singular=singular.tolist(),
                symmetric_rank=int((singular>1e-12).sum()),
                transforms=count,screened=len(tape))
    if screen:
        result["pool"] = shortlist(tape,selected,decode)
        del result["attempt"],result["curvatures"]
    return result
