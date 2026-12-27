"""Full support for connected embedded programs. No prescribed orientation or sites."""
import numpy as np
import shapely as S

from adaptive_axes import certificate, chains
import support_kernel as b
from support_kernel import a, check, diagnose, q
import structural_path_correspondence as paths


def geometry(g,n=16):
    """Dense chords for physical tracking only, never to decide affine identity."""
    coords = list(g.nodes[:,:2])
    edges = []
    t = np.arange(1,n,dtype=float)[:,None]/n
    bound = 0.
    for (start,end),(p,_) in zip(g.edges,a.curves(g),strict=True):
        values = (1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t**2*(1-t)*p[2]+t**3*p[3]
        ids = [start,*range(len(coords),len(coords)+len(values)),end]
        edges.extend(zip(ids,ids[1:]))
        coords.extend(values)
        bound = max(bound,6*np.linalg.norm(np.diff(p,n=2,axis=0),axis=1).max()/(8*n*n))
    return chains(coords,edges),float(bound)


def locus(p,u):
    return paths.points_at(p,np.asarray(u))


def height(x,ends):
    a,c = ends
    dx,dy = c-a
    return ((x[...,1]-a[1])*dx-(x[...,0]-a[0])*dy)/np.linalg.norm(c-a)


def targets(s,bound):
    probes = {}
    signs = []
    for i,p in enumerate(s.paths):
        # Requiring support at a path's interior avoids using end-cap length as identity.
        for k,x in enumerate(locus(p,[.25,.50,.75])):
            probes[f"link{i}.{k}"] = [x.tolist(),True]
        if p.vertices[0]==p.vertices[-1]:
            continue
        y = height(p.points,p.points[[0,-1]])
        for mult in (-1,1):
            k = int((mult*y).argmax())
            if mult*y[k]>1.+bound:
                probes[f"depth{i}.{mult}"] = [p.points[k].tolist(),True]
                signs.append([i,mult,float(p.knots[k]),float(mult*y[k])])
    return probes,signs


def facts(z,dual):
    graph = z["s"].graph
    key,issues = certificate(graph,dual)
    structure,bound = geometry(graph)
    probes,signs = targets(structure,bound)
    info = b.incidence(graph)
    degree = info["degrees"]
    sites = graph.nodes[degree>=3,:2].tolist()
    for i in np.flatnonzero(degree>=2):
        probes[f"node{i}"] = [graph.nodes[i,:2].tolist(),True]
    holes = []
    for i,h in enumerate(z["d"]["region"].interiors):
        cell = S.Polygon(h)
        center = S.Point(S.maximum_inscribed_circle(cell,tolerance=.01).coords[0])
        clearance = center.distance(cell.boundary)
        if not cell.contains(center) or clearance<=1.:
            issues.append(["unresolved cavity",i])
        point = [center.x,center.y]
        holes.append([point,clearance])
        probes[f"space{i}"] = [point,False]
    if info["components"]!=1 or len(holes)!=info["cycles"]:
        issues.append(["incidence and ink"])
    return structure,dict(key=key,uncertified=issues,incidence=info,sites=sites,holes=holes,
                          probes=probes,signs=signs,chord_error=bound)


def skeleton(mask,frame,delta):
    px = sorted(map(tuple,np.argwhere(mask)))
    ids = {p:i for i,p in enumerate(px)}
    edges = [(i,ids[v]) for p,i in ids.items() for v in q.sr.sk._neighbors(p,ids) if p<v]
    return chains(frame(np.array(px))-delta,edges)


def relation(source,view,signs):
    w = paths.match(source,view)
    if w["status"]!="matched":
        return dict(linked=False,**w)
    ends,depths = [],[]
    inverse = paths.inverse_map(source,view,w)
    for i,(j,sign,shift) in enumerate(w["path_map"]):
        p,u = source.paths[i],view.paths[j]
        h,d,r = inverse["path_map"][j]
        check(h==i,"path reversal")
        values = paths.path_cost(u,p,d,[r])
        check(values[0]<=w["position"]+paths.TOL,"path inverse")
        if p.vertices[0]==p.vertices[-1]:
            continue
        mapped = locus(u,paths.parameter(sign,shift,False,[0.,1.]))
        mid = locus(p,.5)
        ends.extend(((mapped-mid)*(p.points[[0,-1]]-mid)).sum(axis=1).tolist())
        for h,d,k,_ in signs:
            if h==i:
                x = locus(u,paths.parameter(sign,shift,False,k))
                depths.append(float(d*height(x,mapped)))
    return dict(linked=all(v>0 for v in ends+depths),**w,end_dots=ends,depths=depths)


def observe(z,structure,ax,phases,*,spans=None,images=None):
    info = ax["incidence"]
    expect = (int(info["terminals"]),ax["sites"])
    kept = np.empty((len(phases),3,2),bool)
    rows = []
    for p,(delta,desc) in enumerate(zip(phases,z["phases"],strict=True)):
        ink = desc["ink"]
        for k,(size,stages) in enumerate(zip(q.sr.SIZES,b.optical(desc),strict=True)):
            if images is not None:
                images.append((ink,stages[0],stages[1]))
            if spans is not None:
                pixels = np.argwhere(stages[0]>q.c.CFG["threshold"])
                spans.append(int(np.max(np.ptp(pixels,axis=0)+1)))
            frame = a.vc.inverse_frame(ink,size)
            def values(feature):
                return [b.observe(img,None if h<2 else frame,feature) for h,img in enumerate((ink,*stages))]
            result = {name:dict(point=x,expected=v,values=values(np.asarray(x)+delta))
                      for name,(x,v) in ax["probes"].items()}
            extraction = []
            for mask in stages[-2:]:
                e = b.extracted(mask,frame,delta,expect)
                try:
                    view = skeleton(mask,frame,delta)
                except ValueError:
                    e["link"] = dict(linked=False,status="degenerate")
                else:
                    e["link"] = relation(structure,view,ax["signs"])
                extraction.append(e)
            row = dict(offset=delta,size=size,values=values("topology"),probes=result,extraction=extraction)
            kept[p,k] = diagnose(row,(1,int(info["cycles"])))
            rows.append(row)
    return rows,kept


def guards(group,dual=False):
    import feasibility_observations as base
    from feasibility_observations import t
    structures,axes = zip(*(facts(z,dual) for z in group))
    result = base.guards(group,describe_axis=lambda s,i:axes[i],
           observe=lambda z,i:observe(z,structures[i],axes[i],t.PHASES),
           holes=tuple(x["incidence"]["cycles"] for x in axes))
    for i,x in enumerate(axes):
        if x["uncertified"]:
            result["unresolved"].append([i,"axis"])
            result["passed"] = False
    return result
