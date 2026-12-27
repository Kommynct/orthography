"""Reconstruct the E8 contacts, cubic controls and physical cost from the record."""
import numpy as np


def check_change(before,after,r):
    from verify_collective_transaction import graph_counts
    tips,hubs,cycles = graph_counts(before)
    if not cycles:
        from verify_routing import intervention
        return intervention(before,after,r)
    from joint_axis_restoration import Graph,arc_data,axis_quality,curves
    assert r["action"]=="aperture flow"
    assert tips==hubs and tips in (0,1) and cycles==1
    assert graph_counts(after)==(0,2,2)
    v = list(r["vertices"])
    n = len(v)
    base = Graph(np.array(before["nodes"]),tuple(map(tuple,before["edges"])),
                 np.array(before["handles"]))
    lengths = arc_data(base)[1].reshape(-1,64).sum(1)
    old = {frozenset(p):d for p,d in zip(base.edges,lengths,strict=True)}
    cycle = {frozenset((v[i-1],v[i])) for i in range(n)}
    assert len(set(v))==n>=4 and cycle<=set(old)
    assert abs(r["retained"]-sum(old[k] for k in cycle))<1.e-10
    assert (tips==0)==(r["donor"]==0.)==(cycle==set(old))
    options = r["options"]
    assert len(options)==n*(n-3)
    assert {(z["i"],z["j"]) for z in options}=={
        (i,(i+h)%n) for i in range(n) for h in range(2,n-1)}
    assert max(options,key=lambda z:(z["merit"],z["i"],z["j"])) is options[0]
    for z in options:
        assert abs(sum(z["lengths"])-r["retained"])<=1.e-10 and min(z["lengths"])>0.
        frame = np.array([z["along"],z["normal"]])
        assert np.max(abs(frame@frame.T-np.eye(2)))<1.e-12 and min(z["clearance"])>=0.

    counts = r["counts"]
    new = Graph(np.array(after["nodes"]),tuple(map(tuple,after["edges"])),
                np.array(after["handles"]))
    assert min(counts)>=5 and len(counts)==2 and sum(counts)==len(new.nodes)
    i,j = r["contacts"]
    assert (i,j)==(0,counts[0])
    edges = []
    knots = np.asarray(r["knots"])
    first = np.asarray(r["initial_knots"])
    scale = r["factor"]
    assert knots.shape==first.shape==(sum(counts)+2,2)
    assert np.max(abs((knots-first).sum(0)))<=1.e-11
    assert np.max(np.linalg.norm(knots-first,axis=1))<=.52+1.e-12
    assert 0.<scale<=1.045 and .853<=r["width"]<=.873
    assert .85<=min(new.nodes[:,2])<=max(new.nodes[:,2])<=.90
    drift = new.nodes[:,:2]-scale*knots[:-2]
    assert np.max(abs(drift-drift[0]))<1.e-11
    assert abs(np.linalg.norm(first[i]-first[j])-r["gap"])<=1.e-12
    spans = list(curves(new))
    xy = new.nodes[:,:2]
    for a,b,count,flare in zip((i,j),(j,i),counts,r["flare"],strict=True):
        assert .15<flare<.37
        for k in range(count):
            left,start,end,right = [a+h%count for h in (k-1,k,k+1,k+2)]
            u,w = xy[start],xy[end]
            l = .55*(w-xy[left])+(flare*(u-xy[b]) if start==a else 0.)
            h = .55*(xy[right]-u)-(flare*(w-xy[b]) if end==a else 0.)
            c,_ = spans[len(edges)]
            assert np.max(abs(c-np.array([u,u+l/3.,w-h/3.,w])))<=1.e-11
            edges.append((start,end))
    assert new.edges==tuple(edges+[(i,j)])
    assert np.max(abs(new.handles[-1]))<1.e-11
    trace = r["trace"]
    objectives = trace["objectives"]
    assert 1<=len(objectives)<=29 and len(objectives)<=trace["calls"]<=197
    assert all(u>w>=0. for u,w in zip(objectives,objectives[1:]))
    for x,t,z in ((first,trace["initial"],objectives[0]),(knots,trace["final"],objectives[-1])):
        assert t["energy"]==z and abs(t["gap"]-np.linalg.norm(x[i]-x[j]))<1.e-12
        assert len(t["estimated"])==34 and np.isfinite(t["estimated"]).all()
        assert min(t["estimated"])>=0. and t["estimated_mass"]>0. and t["estimated_rim"]>=0.
    assert 0.<r["predicted_mass"]<=72. and r["predicted_peripheral"]>=0.
    assert abs(axis_quality(new)["ideal_area"]-r["predicted_mass"])<=1.e-10
    p,w = arc_data(new)
    xy = p-np.average(p,axis=0,weights=w)
    radial = np.maximum(np.hypot(xy[:,0]/9.,xy[:,1]/9.2)-.55,0.)**2
    assert abs(np.dot(w,radial)/w.sum()-r["predicted_peripheral"])<=1.e-12
