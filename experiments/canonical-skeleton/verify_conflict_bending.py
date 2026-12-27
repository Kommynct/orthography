"""Reconstruct third-round interactions, knot displacements and angular limits."""
from itertools import combinations
import math

import numpy as np

from verify_open_sweep import same


def check_stress(signal,current,known,scores,edits):
    n = len(signal)
    assert len(edits)==n and len(current)==n
    cost = np.zeros((n,n))
    size = np.zeros((n,n),int)
    for i,j in combinations(range(n),2):
        options = {}
        for x,y in known:
            if sorted((x%n,y%n))==[i,j]:
                v = scores.edge(x,y,False)
                assert len(v)==7
                options[x,y] = math.fsum(float(s)**12 for s in v)
        direct = options[tuple(sorted((current[i],current[j])))]
        size[i,j] = size[j,i] = len(options)
        cost[i,j] = cost[j,i] = direct+math.fsum(options.values())/len(options)
    for i,e in enumerate(edits):
        same(e["weights"],cost[i],1.e-12)
        assert np.array_equal(e["samples"],size[i])
    # Scalar reconstruction of each Jacobi update from the preceding vector.
    start = [z+.21*x-.15*y for x,y,z in signal]
    prev = list(map(math.tanh,start))
    for step in range(7):
        same([r["history"][step] for r in edits],prev,1.e-12)
        nxt = []
        for i,v in enumerate(prev):
            push = math.fsum(cost[i,j]*(v-u)/(.09+(v-u)**2) for j,u in enumerate(prev))
            h = 1.45*start[i]+.95*push/max(1.e-12,math.fsum(cost[i]))
            nxt.append(.5*(v+math.tanh(h)))
        if step<6:
            prev = nxt
    assert all(len(r["history"])==7 for r in edits)
    same([r["amount"] for r in edits],[(1.+v)/2 for v in prev],1.e-12)


def check_bend(before,after,r,signal):
    import autonomous_free_geometry as model
    from joint_axis_restoration import Graph,arc_data,axis_quality,curves
    def graph(s):
        return Graph(np.array(s["nodes"]),tuple(map(tuple,s["edges"])),np.array(s["handles"]))
    original,new = graph(before),graph(after)
    assert r["mode"]=="joint bend" and original.edges==new.edges
    ids = list(r["vertices"])
    n = len(original.edges)
    assert n>=2 and len(ids)==n+1 and sorted(ids)==list(range(n+1))
    assert ids[0]<ids[-1]
    edge = {frozenset(p):k for k,p in enumerate(original.edges)}
    order = [edge[frozenset(p)] for p in zip(ids,ids[1:])]
    assert sorted(order)==list(range(n))
    amount = r["amount"]
    assert 0.<=amount<=1.
    radii = new.nodes[ids,2]
    old = arc_data(original)[1].reshape(n,64).sum(axis=1)[order]
    step = np.sqrt(old)/sum(np.sqrt(old))*sum(old)*(1.+.95*amount)
    scale = max(b*24./s for b,s in zip(model.c.CFG["simplification_blurs"],model.sr.SIZES,strict=True))
    radius = .955+.026*signal[0]+.042*(1.-amount)
    same([r["blur"],r["width"]],[scale,radius],1.e-12)
    same(r["old"],old)
    same(r["steps"],step)
    xy = original.nodes[ids,:2]
    dif = np.diff(xy,axis=0)
    vec = dif/np.hypot(*dif.T)[:,None]
    stiffness = []
    caps = []
    soft = []
    for i in range(n-1):
        space = min(step[i:i+2])
        caps.append(2*math.atan(space/(radius+scale)))
        stiffness.append(caps[-1]*(1.+.15*np.linalg.norm(vec[i]-vec[i+1])))
        soft.append(scale/(scale+space))
    weights = np.asarray(stiffness)/sum(stiffness)
    same(r["capacity"],caps)
    same(r["loads"],weights)
    same(r["soft"],soft)
    gap = min(.85*sum(step),2*(radius+1.+scale))
    loc = np.r_[0.,np.cumsum(weights)]-.5
    turn_limit = r["limit"]
    hi = min(2*math.pi,min(np.asarray(caps)/weights))
    delta = hi/(2**24)
    tick = round(turn_limit/delta)
    assert 0<tick<2**24 and abs(tick*delta-turn_limit)<1.e-12
    assert step@np.cos(turn_limit*loc)>=gap-1.e-10
    if tick<2**24-1:
        assert step@np.cos((tick+1)*delta*loc)<=gap+1.e-10
    same(r["gap"],gap)
    u = xy[-1]-xy[0]
    u /= np.linalg.norm(u)
    v = np.array([-u[1],u[0]])
    distance = (xy-xy[0])@v
    sign = -np.sign(distance[np.argmax(abs(distance))]) or (1. if signal[0]>=0. else -1.)
    angle = sign*amount*turn_limit
    same(r["turn"],angle)
    headings = loc*angle
    tangents = np.column_stack((np.cos(headings),np.sin(headings)))@np.stack([u,v])
    factor = r["factor"]
    expected = factor*step[:,None]*tangents
    same(np.diff(new.nodes[ids,:2],axis=0),expected)
    travel = expected.sum(0)
    same([r["travel"],r["separation"]],[travel@u,np.linalg.norm(travel)])
    assert r["travel"]>=factor*gap-1.e-10
    widths = radius+.041*signal[1]*(np.r_[0.,np.cumsum(step)]/sum(step)-.5)
    widths[1:-1] -= .055*amount*weights
    same(radii,widths)
    assert .85<=min(radii)<=max(radii)<=1.50
    controls = list(curves(new))
    for i,k in enumerate(order):
        curve = controls[k][0]
        if new.edges[k][0]!=ids[i]:
            curve = curve[::-1]
        a = headings[i] if i==0 else headings[i]-.5*angle*soft[i-1]*weights[i-1]
        b = headings[i] if i==n-1 else headings[i]+.5*angle*soft[i]*weights[i]
        for displacement,bearing in ((curve[1]-curve[0],a),(curve[3]-curve[2],b)):
            same(3.*displacement,factor*step[i]*(math.cos(bearing)*u+math.sin(bearing)*v))
    # Recover the common scale from measured lengths and the next tick.
    points,w = arc_data(new)
    center = points-np.average(points,axis=0,weights=w)
    radial = np.hypot(center[:,0]/9.,center[:,1]/9.2)
    mass = axis_quality(new)["ideal_area"]
    cap = .94*model.LIMITS["generated_peripheral"][0]
    same(mass,r["predicted_mass"])
    same(np.average(np.maximum(0.,radial-.55)**2,weights=w),r["predicted_peripheral"],1.e-12)
    assert 0.<factor<=1.045 and 0.<mass<=72.+1.e-10
    assert 0.<=r["predicted_peripheral"]<=cap
    unit = min(1.045,72.*factor/mass)/(2**18)
    index = round(factor/unit)
    assert 0<index<2**18 and abs(index*unit-factor)<=1.e-12
    if index<2**18-1:
        larger = np.maximum(0.,radial*((index+1)/index)-.55)**2
        assert np.average(larger,weights=w)>cap-1.e-13


def verify(reply,known,scores):
    journal = reply["journal"]
    signal = np.asarray(reply["activation"]["coefficients"])
    signal = signal/np.max(abs(signal),axis=0)
    event = journal["events"][2]
    edits = event["edits"]
    check_stress(signal,event["start"],known,scores,edits)
    for i,r in enumerate(edits):
        items = journal["items"]
        check_bend(items[i]["local"]["axis"],items[i+12]["local"]["axis"],r,signal[i])
