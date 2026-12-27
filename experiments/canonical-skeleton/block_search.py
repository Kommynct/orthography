"""Incremental cycle insertion with a pressure-selected second member.

No imports, archive identities or answer data. A numerical search block can
propose only within the supported domain. Other programs remain in the state.
"""


def access(state):
    """Unbranched connected components. Return extreme attachments in their own frame."""
    g = state["graph"]
    nodes = np.asarray(g["nodes"],float)
    edges = np.asarray(g["edges"],int)
    if len(nodes)<2 or not len(edges):
        return None
    degree = np.bincount(edges.ravel(),minlength=len(nodes))
    if min(degree)==0 or max(degree)>2:
        return None
    seen = {0}
    while True:
        more = {int(k) for pair in edges if any(int(j) in seen for j in pair) for k in pair}
        if more<=seen:
            break
        seen |= more
    if len(seen)!=len(nodes):
        return None
    tips = np.flatnonzero(degree==1)
    if len(tips)==2:
        poles = nodes[tips]
        closed = False
    elif not len(tips):
        delta = nodes[:,None,:2]-nodes[None,:,:2]
        i,j = np.unravel_index(np.sum(delta**2,axis=2).argmax(),delta.shape[:2])
        poles = nodes[[i,j]]
        closed = True
    else:
        return None
    a,b = sorted(poles,key=lambda v:tuple(v[:2]))
    return closed,a,b


def pivot(pairs,available):
    """Prioritize total conflicts covered, then worst excess and pass exposure."""
    choices = []
    for i in available:
        incident = [r for r in pairs if i in r["pair"]]
        pressure = sum(z["failures"] for z in incident)
        if pressure:
            severity = max(max(z["peaks"]) for z in incident)
            choices.append(((pressure,severity,-sum(not r["failures"] for r in incident)),i))
    if not choices:
        return None
    choices.sort(reverse=True)
    if len(choices)>1 and choices[0][0]==choices[1][0]:
        return None
    return choices[0][1]


def frontier(pairs,available,first,estimated):
    """Visit the strongest residual rival, including a currently clear identity."""
    choices = []
    for k in available:
        if k==first:
            continue
        local = [z for z in pairs if k in z["pair"]]
        new = max([estimated[k]]+[max(z["peaks"]) for z in local if first not in z["pair"]])
        choices.append(((new,sum(z["failures"] for z in local)),k))
    choices.sort(reverse=True)
    if not choices or (len(choices)>1 and choices[0][0]==choices[1][0]):
        return None
    return choices[0][1]


def compose(paths):
    """Join successively opened subpaths by exposed variable-width bridges.

    Each input is a closed, anchored path from the right attachment round
    through the left. Preserve exact shared nodes. Paths are ordered in the
    line frame. No new endpoint is created at either end of a bridge.
    """
    nodes,curves,edges = [],[],[]
    last = None
    for polygon,knots,_ in paths:
        start = len(nodes)
        n = len(knots)
        entry = start+n//2
        if last is not None:
            p,r = np.asarray(nodes[last][:2]),knots[n//2,:2]
            curves.append(np.array([p,(2*p+r)/3,(p+2*r)/3,r]).tolist())
            edges.append([last,entry])
        nodes.extend(knots.tolist())
        curves.extend(polygon.tolist())
        edges.extend([[j+start,(j+1)%n+start] for j in range(n)])
        last = start
    return dict(nodes=nodes,edges=edges,controls=curves,added="",cut="")


def partition(a,b,distance,shift):
    """Carve an internal connector on the old span. Move both attachment knots."""
    span = b[:2]-a[:2]
    length = float(np.linalg.norm(span))
    def at(d):
        x = a+(b-a)*(d/length)
        x[:2] = np.ldexp(3*np.rint(np.ldexp(x[:2],32)/3),-32)
        return x
    mid = length/2+shift
    return (a,at(mid-distance/2)),(at(mid+distance/2),b)


def transversely(path,a,b,factor):
    p,nodes,r = path
    normal = np.array([a[1]-b[1],b[0]-a[0]])
    normal /= np.linalg.norm(normal)
    def move(points):
        offset = (points-a[:2])@normal
        y = points+(factor-1)*offset[...,None]*normal
        return np.ldexp(3*np.rint(np.ldexp(y,32)/3),-32)
    new = move(p)
    knots = nodes.copy()
    knots[:,:2] = move(nodes[:,:2])
    knots[[0,len(knots)//2]] = [b,a]
    new[:,0] = knots[:,:2]
    new[:,-1] = np.roll(knots[:,:2],-1,axis=0)
    return new,knots,r


def variation(info,area):
    """Increase cycle rank by one along a free span or divide a returning path.

    Solve anchored displacements on every exposed part. For a repartition
    leave a connector. Its center and length move independently. Initialize
    transverse growth from the available area slack, then poll differential
    growth on the two sides. Only the actual export decides eligibility.
    """
    closed,a,b = info
    w = (a[2]+b[2])/2
    length = np.linalg.norm(b[:2]-a[:2])
    if not closed:
        decode,dim,_,_ = coupled_chart(a,b)
        return lambda z:compose([decode(z)]),dim
    def split(z):
        gap = max(1.51,w*(3.+.5*z[0]))
        shift = w*z[1]/2
        spans = partition(a,b,gap,shift)
        target_length = (area+75.)/(4*w)
        bridge = max(0.,gap-2*w)
        initial_length = math.pi*(length-gap)
        stretch = 1.+2*max(0.,(target_length-bridge)/initial_length-1.)
        paths = []
        for k,(x,y) in enumerate(spans):
            decode,dim,r,rho = coupled_chart(x,y)
            base = decode(np.zeros(dim))
            scale = np.clip(stretch+(1-2*k)*z[2]*w/(2*r),1.,max(1.,r/rho))
            paths.append(transversely(base,x,y,float(scale)))
        return compose(paths)
    return split,3


def estimate(data,site,others):
    """Starting witnesses of fixed rivals. The moving pair is scored separately."""
    maps = np.asarray(data["maps"])
    eye = np.eye(2)[None]
    witnesses = {}
    for row in data["pairs"]:
        if site in row["pair"]:
            k = next(i for i in row["pair"] if i!=site)
            witnesses[k] = row["witnesses"][str(k)]
    points = [p for k in others for p in witnesses[k]]
    fixed = np.vstack([fields(p,eye) for p in points])
    transformed = np.vstack([fields(p,maps) for p in points])
    def evaluate(program):
        nodes = np.array(program["nodes"])
        edges = np.array(program["edges"])
        points,lengths = samples(np.array(program["controls"]))
        area = float(lengths@nodes[edges,2].sum(1))
        degree = np.bincount(edges.ravel(),minlength=len(nodes))
        area -= 2*float(np.sum(nodes[degree==3,2]**2))
        target = data["members"][site]["area"]
        size = np.maximum(0.,np.linalg.norm((points-12.)/[9.,9.2],axis=1)-.55)
        radial = float(np.mean(size**2))
        cost = (max(0.,max(12.,target)-area,area-75.)/75.+max(0.,radial-data["peripheral"])
                +max(0.,1.5-float(min(lengths))))
        plain,warped = fields(points,eye)[0],fields(points,maps)
        scores = np.stack((fixed@warped.T,(transformed@plain).reshape(-1,len(maps))),axis=1)
        return dict(area=area,peripheral=radial,cost=cost,
                    **reduce_scores(scores)),(plain,warped)
    return evaluate


def reduce_scores(forward_reverse):
    peak = forward_reverse.max(-1)
    return dict(directed=peak.tolist(),indices=forward_reverse.argmax(-1).tolist(),
                ties=((peak[...,None]-forward_reverse)<=1e-12).sum(-1).tolist())


def pair_scores(left,right):
    u,v = left
    x,y = right
    return reduce_scores(np.stack((u@y.T,x@v.T)))


def residue(row):
    return np.asarray(row["directed"]).max(1).reshape(-1,7)


def ordering(peaks,cost):
    """First reduce violations of support estimates, then worst risk and total excess."""
    values = np.asarray(peaks)
    return [float(cost),float(values.max()),float(np.maximum(0.,values-.74).sum()),float(values.sum())]


def symmetric(tape,dim):
    # Pair plus fixed-channel responses for this block only.
    xs = np.array([z["response"] for z in tape[1:1+2*dim]])
    diff = (xs[1::2]-xs[::2])/2
    singular = np.linalg.svd(diff,compute_uv=False)
    return dict(singular=singular.tolist(),rank=int((singular>1e-12).sum()),
                flat=np.flatnonzero(np.max(abs(diff),axis=1)<=1e-12).tolist())


def propose(data):
    """Release a second coordinate under rival pressure. Nominate two options on each."""
    members = data["members"]
    pairs = data["pairs"]
    access_map = {k:x for k,z in enumerate(members) if (x:=access(z["state"])) is not None}
    first = pivot(pairs,access_map)
    if first is None:
        return dict(abstain=True,reason="no unambiguous supported pressure")
    a,da = variation(access_map[first],members[first]["area"])
    others = [i for i in range(len(members)) if i!=first]
    zero = a(np.zeros(da))
    leader,field0 = estimate(data,first,others)(zero)
    pressure = dict(zip(others,residue(leader).max(1).tolist(),strict=True))
    second = frontier(pairs,access_map,first,pressure)
    if second is None:
        return dict(abstain=True,reason="no unambiguous block partner",probe=leader)
    b,db = variation(access_map[second],members[second]["area"])
    sites = [first,second]
    fixed = [i for i in others if i!=second]
    baseline = [max(z["peaks"]) for z in pairs if set(sites).isdisjoint(z["pair"])]
    work = (1+7*len(others)+(7*len(fixed)+1)*(1+2*db+6*da)
            +4*19*len(others)+4*55)
    if work>1314 or min(da,db)<1:
        return dict(abstain=True,reason="outside block work limit",probe=leader)
    seed = dict(leader)
    indices = [7*others.index(k)+j for k in fixed for j in range(7)]
    for key in ("directed","indices","ties"):
        seed[key] = [leader[key][j] for j in indices]

    def poll(site,decode,dim,old,old_field,scales,initial=None):
        scorer = estimate(data,site,fixed)
        constant = residue(old).max(1).tolist()+baseline
        tape,geometry = [],[]
        def inspect(step,known=None):
            program = decode(step)
            pred,field = known if known is not None else scorer(program)
            mixed = pair_scores(field,old_field)
            linked = max(mixed["directed"])
            response = residue(pred).ravel().tolist()+[linked]
            peaks = residue(pred).max(1).tolist()+[linked]+constant
            value = ordering(peaks,pred["cost"]+old["cost"])
            tape.append(dict(step=step.tolist(),evidence=pred,cross=mixed,
                             response=response,value=value))
            geometry.append(program)
            return len(tape)-1,field
        incumbent,champion = inspect(np.zeros(dim),initial)
        history = [incumbent]
        for scale in scales:
            base = np.array(tape[incumbent]["step"])
            for d in np.eye(dim):
                for sign in (-1,1):
                    h,field = inspect(base+sign*scale*d)
                    if tape[h]["value"]<tape[incumbent]["value"]:
                        incumbent,champion = h,field
            history.append(incumbent)
        order = sorted(range(len(tape)),key=lambda k:tape[k]["value"])
        def spread(k):
            points = np.array(geometry[k]["nodes"])[:,:2]
            root = np.array(geometry[incumbent]["nodes"])[:,:2]
            return float(np.linalg.norm(points-root)) if points.shape==root.shape else math.inf
        other = max(order[1:(len(tape)+1)//2],key=spread)
        pool = [dict(probe=k,program=geometry[k]) for k in (incumbent,other)]
        return dict(tape=tape,history=history,pool=pool,dimension=dim,
                    **symmetric(tape,dim)),tape[incumbent]["evidence"],champion

    right,pred,field = poll(second,b,db,seed,field0,(1.,))
    left,_,_ = poll(first,a,da,pred,field,(1.,.5,.25),(seed,field0))
    return dict(abstain=False,sites=sites,pressure=pressure,probe=leader,fixed=fixed,
                blocks=[left,right],units=work,transforms=len(data["maps"]))


def interaction_table(a,b,maps):
    """Every independent pair of the development offsets on the moving pair."""
    eye = np.eye(2)[None]
    cells = [[] for _ in range(4)]
    order = []
    for channel in range(7):
        n = 3 if channel else 1
        def batch(views):
            points = [cloud for item in views for cloud in item["clouds"][channel]]
            return (np.vstack([fields(p,eye) for p in points]),
                    np.vstack([fields(p,maps) for p in points]))
        x,u = batch(a)
        y,v = batch(b)
        forward = (x@v.T).reshape(len(x),len(y),-1)
        reverse = (y@u.T).reshape(len(y),len(x),-1).transpose(1,0,2)
        for k in range(n):
            for j in range(n):
                order.append([channel,k,j])
                for l in range(2):
                    for r in range(2):
                        ij = l*n+k,r*n+j
                        cells[2*l+r].append(np.stack((forward[ij],reverse[ij])))
    return dict(order=order,**reduce_scores(np.array(cells)))


def rank_block(data):
    sites,views = data["sites"],data["views"]
    rows = data["pairs"]
    singles = [choose(dict(site=k,maps=data["maps"],pairs=rows,views=group))
               for k,group in zip(sites,views,strict=True)]
    cross = interaction_table(*views,np.asarray(data["maps"]))
    options = []
    for i,j in ((0,None),(1,None),(None,0),(None,1),(0,0),(0,1),(1,0),(1,1)):
        use = {k:h for k,h in zip(sites,(i,j),strict=True) if h is not None}
        veto = any(views[sites.index(k)][h]["veto"] for k,h in use.items())
        peaks = []
        new = []
        for z in rows:
            a,b = z["pair"]
            if a in use and b in use:
                peak = float(np.max(cross["directed"][2*i+j]))
            elif a in use or b in use:
                site,other = (a,b) if a in use else (b,a)
                summary = singles[sites.index(site)]
                col = summary["others"].index(other)
                peak = max(max(record["directed"][col]) for record in summary["scores"][use[site]])
            else:
                peak = max(z["peaks"])
            if peak>.74 and not z["failures"]:
                new.append([a,b])
            peaks.append(peak)
        # Prefer keeping currently clear pairs clear. Among projected
        # feasible steps make the smallest intervention, then maximize slack.
        key = [veto,len(new),max(0.,max(peaks)-.74),len(use),max(peaks),sum(peaks)]
        options.append(dict(picks=[i,j],active=list(use),peaks=peaks,new=new,key=key))
    which = min(range(len(options)),key=lambda k:options[k]["key"])
    chosen = options[which]
    companions = [k for k,z in enumerate(options) if len(z["active"])==2 and
                  all(h is None or v==h for h,v in zip(chosen["picks"],z["picks"],strict=True))]
    pair = min(companions,key=lambda k:options[k]["key"])
    return dict(singles=singles,cross=cross,options=options,selected=which,
                pair=pair,picks=options[pair]["picks"],active=chosen["active"])
