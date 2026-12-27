"""Rebuild the centered proposals and integrate signed triangle fans independently."""
from math import fsum,hypot,sqrt

import numpy as np
from scipy.integrate import quad

import autonomous_free_geometry as q
from verify_open_sweep import same


def fan(region):
    # The origin is the centroid of the signed polygon union. Integrate the
    # area in a fan triangle along rays, then adaptively along its outer edge.
    cx,cy = region.centroid.coords[0]
    parts = [region] if region.geom_type=="Polygon" else region.geoms
    area,totals = [],[]
    for part in parts:
        for idx,ring in enumerate([part.exterior,*part.interiors]):
            vertices = [complex((x-cx)/9.,(y-cy)/9.2) for x,y in ring.coords]
            pieces,base = [],[]
            for a,b in zip(vertices,vertices[1:]):
                delta = b-a
                det = (a.conjugate()*b).imag
                if not det:
                    continue
                base.append(det/2.)
                # Independent ray primitive, expanded before evaluation.
                def along(t):
                    r = abs(a+t*delta)
                    if r<=.55:
                        return 0.
                    return r*r/4.-1.10*r/3.+.55**2/2.-.55**4/(12.*r*r)
                u = a/delta
                h = sqrt(max(0.,(.55/abs(delta))**2-u.imag**2))
                cuts = sorted({t for t in (-u.real-h,-u.real+h) if 0.<t<1.})
                v,err = quad(along,0.,1.,points=cuts,epsabs=2.e-14,epsrel=2.e-14)
                assert err<1.e-11
                pieces.append(det*v)
            signed = fsum(base)
            direction = (-1. if idx else 1.)*(1. if signed>0 else -1.)
            area.append(direction*signed)
            totals.append(direction*fsum(pieces))
    whole = fsum(area)
    assert whole>0. and abs(whole*9.*9.2-region.area)<1.e-10
    return fsum(totals)/whole


def reconstruct(proof,after):
    """Check every visited size, the selected graph, radii, handles and centering."""
    g = proof["before"]
    x = np.asarray(g["nodes"],float)
    links = tuple(map(tuple,g["edges"]))
    assert after["edges"]==g["edges"] and np.array_equal(np.asarray(after["nodes"])[:,2],x[:,2])
    rows = iter(proof["trials"])
    tested = {}
    def evaluate(k):
        row = next(rows,None)
        assert row is not None and row["tick"]==k
        nodes = x.copy()
        nodes[:,:2] = (nodes[:,:2]-12.)*k/256.+12.
        graph = q.a.Graph(nodes,links,np.asarray(g["handles"])*k/256.)
        trial = q.joint_empty()[0].replace_graph(graph)
        z = trial.region(q.v.FINE_TOL)
        offset = np.array([12.-z.centroid.x,12.-z.centroid.y])
        if k==256:
            assert hypot(*offset)<1.e-7
        result = q.translated(trial,offset)
        axes = q.a.axis_quality(result.graph)["center"]["peripheral_excess"]
        ink = fan(z)
        same(z.area,row["area"],1.e-10)
        same([ink,axes],[row["ink"],row["axis"]],1.e-12)
        fits = bool(axes<=.94*q.LIMITS["generated_peripheral"][0] and
                    ink<=.94*q.LIMITS["peripheral"])
        assert fits is row["fits"]
        tested[k] = result.graph
        return fits
    chosen = 256
    if not evaluate(256) and evaluate(192):
        chosen = 192
        for stride in (32,16,8,4,2,1):
            if evaluate(chosen+stride):
                chosen += stride
    assert next(rows,None) is None and chosen==proof["chosen"]
    graph = tested[chosen]
    same(after["nodes"],x if chosen==256 else graph.nodes,1.e-10)
    same(after["handles"],graph.handles,1.e-10)
    return next(r for r in proof["trials"] if r["tick"]==chosen)


def verify(log,trace):
    family = set(trace["expansion"]["family"]["tags"])
    front = set(trace["expansion"]["direct"]["tags"])
    rotated = set(trace.get("torque",{}).get("tags",[]))
    assert rotated<=set(range(16,20))
    assert len(front)<=2
    empty = q.serial(q.joint_empty()[0])
    records = []
    for first,event in ((12,log["events"][2]),(16,log["events"][-1])):
        for i,edit in enumerate(event["edits"]):
            k = first+i
            required = (k in front if first==12 else
                        edit["action"]=="terminal reserve" and edit["source"] in front)
            assert required==(k in family)
            assert ("area_fit" in edit)==(required or k in rotated)
            if not required and k not in rotated:
                continue
            item = log["items"][k]
            state = item["export"]["state"]
            assert all(state[key]==empty[key] for key in ("precision","added","cut"))
            proof = edit["area_fit"]
            chosen = reconstruct(proof,state["graph"])
            quality = item["export"]["quality"]
            observed = dict(ink=quality["ink_center"]["peripheral_excess"],
                            axis=quality["generated_axis"]["center"]["peripheral_excess"],
                            paths={p:z["peripheral_excess"] for p,z in quality["axes"].items()})
            assert abs(observed["axis"]-chosen["axis"])<1.e-8
            radial = (observed["axis"]>q.LIMITS["generated_peripheral"][0]+1.e-10 or
                      max(observed["ink"],*observed["paths"].values())>q.LIMITS["peripheral"]+1.e-10)
            local = item["local"]
            assert radial==("radial_center" in local["bad"])
            records.append(dict(tag=k,initial=proof["trials"][0],chosen=chosen,observed=observed,
                         radial_veto=radial,local=local["score"],trials=len(proof["trials"])))
    assert len(family)<=4 and len(records)==len(family|rotated)<=6
    return records
