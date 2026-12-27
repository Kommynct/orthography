"""D4 observations shared by the first export and the clean interpreter restart."""
from fractions import Fraction

import numpy as np

import placement_transfer as t
from response_audit import PAIRS, check

a,b,d,j,q = t.a,t.b,t.d,t.j,t.q
NAMES = ("00","10","01","11")
EDGES = (("00","10"),("00","01"),("10","11"),("01","11"),("00","11"))
STAGES = ("ink","filtered","normalized","threshold","raw","minimized")


def region_invariant(region):
    """Exact necessary conditions for affine copies of these exported polygons."""
    check(region.geom_type=="Polygon" and region.is_valid,"unsupported export")
    orbit = j.foundation.orbit
    points = orbit.integers([tuple(map(Fraction,p)) for p in list(region.exterior.coords)[:-1]])
    # Retain the middle vertex of each non-collinear triple.
    p = [points[i-1] for i in range(len(points)) if orbit.turn(points[i-2],points[i-1],points[i])]
    area = abs(sum(orbit.det(p[i-1],v) for i,v in enumerate(p)))
    check(len(p)>=3 and area>0,"degenerate shell")
    turns = [abs(orbit.turn(p[i-2],p[i-1],v)) for i,v in enumerate(p)]
    return [len(region.interiors),len(p),str(Fraction(max(turns),area))]


def axis_facts(state,slot):
    """Restricted proof for these simple arcs, tripod and closed oval only."""
    g = state.graph
    controls = [p for p,_ in a.curves(g)]
    info = b.incidence(g)
    ends = int(info["terminals"])
    check(info["components"]==1 and ends==(2,2,3,0)[slot] and
          info["cycles"]==int(slot==3) and info["junctions"]==int(slot==2),"axis incidence")
    key = [ends,False]
    parallel = None
    if slot<2:
        check(g.edges==(((0,1),(1,2),(2,3)) if slot==0 else ((0,1),)),"arc order")
        p = controls[1-slot]
        check(np.all(np.diff(p[:,0])>=0) and p[0,0]<p[-1,0] and
              p[0,1]==p[-1,1] and p[1,1]==p[2,1]<p[0,1],"nonlinear monotone span")
        if slot==0:
            check(not g.handles[[0,2]].any() and g.nodes[0,0]<=p[0,0] and
                  g.nodes[-1,0]>=p[-1,0] and g.nodes[0,1]>p[0,1] and
                  g.nodes[-1,1]>p[-1,1],"straight extensions")
            key[1] = True
        x,y = controls[0][1]-controls[0][0],controls[-1][-1]-controls[-1][-2]
        parallel = Fraction(x[0])*Fraction(y[1])==Fraction(x[1])*Fraction(y[0])
    elif slot==2:
        check(g.edges==((0,1),(0,2),(0,3)) and not g.handles.any(),"straight rays")
        rays = g.nodes[1:,:2]-g.nodes[0,:2]
        check(all(j.foundation.orbit.det(rays[i-1],rays[i])>0 for i in range(3)),"distinct rays")
    else:
        check(g.edges==((0,1),(1,2),(2,3),(3,0)),"loop order")
        for p in controls:
            lo,hi = np.minimum(p[0],p[-1]),np.maximum(p[0],p[-1])
            check(np.all((lo<=p)&(p<=hi)) and np.all((hi-lo)>0) and
                  np.all(np.diff(p,axis=0)*(p[-1]-p[0])>=0),"loop quadrant")
        x,y = (g.nodes[:,:2]-12).T
        check(x[0]==x[2]==y[1]==y[3]==0 and x[3]<0<x[1] and y[0]<0<y[2],"loop axes")
    return dict(key=key,parallel=parallel,incidence=info)


def extend(group):
    for z in group:
        check(len(z["phases"])==5,"initial positions")
        z["phases"].extend(j.r.phase_descriptions(z,t.PHASES[:1]+t.PHASES[5:])[1:])


def depth(mask,frame,midpoint):
    pixels = set(map(tuple,np.argwhere(mask)))
    ends = sorted((frame(p) for p in pixels if len(q.sr.sk._neighbors(p,pixels))==1),
                  key=lambda p:p[0])
    if len(ends)!=2 or not ends[0][0]<midpoint[0]<ends[1][0]:
        return None
    left,right = ends
    # Depth in cell units relative to the observed terminal chord.
    xy = frame(np.argwhere(mask))
    chord = left[1]+(right[1]-left[1])*(xy[:,0]-left[0])/(right[0]-left[0])
    use = (xy[:,0]>left[0]) & (xy[:,0]<right[0])
    return float((chord-xy[:,1])[use].max()) if use.any() else None


def observation(z,i):
    g = z["s"].graph
    target = (1,int(i==3))
    site = g.nodes[0,:2]
    expect = ((2,2,3,0)[i],[site] if i==2 else [])
    rows = b.trace(z,"topology",expect,phases=t.PHASES)
    if i<2:
        p = list(a.curves(g))[1-i][0]
        apex = np.array([1.,3.,3.,1.])@p/8
        apex_rows = b.trace(z,apex,expect,phases=t.PHASES)
    if i==2:
        rays = g.nodes[1:,:2]-site
        rays /= np.linalg.norm(rays,axis=1)[:,None]
    kept = np.zeros((33,3,2),bool)
    for h,row in enumerate(rows):
        phase,k = divmod(h,3)
        offset = t.PHASES[phase]
        desc = z["phases"][phase]
        check(row["offset"]==offset and row["size"]==q.sr.SIZES[k],"view order")
        frame = a.vc.inverse_frame(desc["ink"],row["size"])
        if i<2:
            row["apex"] = apex_rows[h]["values"]
        stage_ok = [value==target and (i>=2 or row["apex"][s])
                    for s,value in enumerate(row["values"])]
        row["first_loss"] = next((label for label,ok in zip(STAGES,stage_ok,strict=True)
                                  if not ok),None)
        for m,mask in enumerate(desc["stages"][k]):
            e = row["extraction"][m]
            valid = all(stage_ok) and e["incidence"] and tuple(e["topology"])==target
            if i==2:
                e["link"] = t.c3.terminal_view(mask,frame,site+offset,rays)
                valid = valid and e["link"]["linked"]
            if i<2:
                e["depth"] = depth(mask,frame,apex+offset)
                valid = valid and e["depth"] is not None and e["depth"]>0
            kept[phase,k,m] = valid
    check(len(rows)==99,"trace coverage")
    return rows,kept


def guards(group,*,describe_axis=axis_facts,observe=observation,holes=(0,0,0,1)):
    check(len(holes)==len(group)==4, "topology declaration")
    nine = j.guards([dict(z,phases=z["phases"][:9]) for z in group])
    top = [j.r.topology_profile(z["phases"]) for z in group]
    views,count = j.foundation.orbit_views(group)
    copies = [dict(pair=[i,k],**hit) for i,k in PAIRS
              for hit in j.foundation.pair_orbits(views[i],views[k])]
    check(nine["affine"]["tested"]==6 and all(z["tested"]==198 for z in top),"guards incomplete")
    axes,regions,traces,kept,export = [],[],[],[],[]
    for i,z in enumerate(group):
        path = j.foundation.archived.read_path(z["record"]["path"])
        check(path.equals(z["d"]["region"]) and path.is_valid,"export path")
        fine = z["s"].region(.0025)
        export.append(dict(fine_delta=fine.symmetric_difference(path).area,
                           fine_topology=q.v.curves.topology(fine),topology=q.v.curves.topology(path)))
        axes.append(describe_axis(z["s"],i))
        regions.append(region_invariant(path))
        rows,mask = observe(z,i)
        traces.append(rows)
        kept.append(mask)
    unresolved = [[i,k] for i,k in PAIRS if regions[i]==regions[k] or axes[i]["key"]==axes[k]["key"]]
    bad = []
    for i,(item,record) in enumerate(zip(nine["local"],export,strict=True)):
        if record["topology"]!=(1,holes[i]) or record["fine_topology"]!=record["topology"]:
            bad.append([i,"export topology"])
        for family in ("bad","legacy"):
            bad.extend([i,family,flag] for flag in item["physical"][family])
        if not item["passed"] or top[i]["mismatches"]:
            bad.append([i,"local or optical topology"])
    if not j.w.h.valid_audit(nine["affine"]):
        bad.append(["affine region"])
    if copies or nine["exact_PL_copies"]:
        bad.append(["PL copy"])
    kept = np.stack(kept)
    return dict(nine=nine,topology=top,unique_masks=count,copies=copies,axes=axes,
                regions=regions,export=export,unresolved=unresolved,violations=bad,
                passed=bool(nine["passed"] and not bad and not unresolved),
                kept=kept,misses=np.argwhere(~kept),traces=traces)
