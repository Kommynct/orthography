"""Generate a single exposed physical problem before any observations.

Only the calibrator has an incidence design. Neither geometry access nor
construction is restricted to this domain. There is no objective query here.
"""
from math import atan2, ceil, cos, floor, pi, sin, sqrt, tan
from pathlib import Path
import os
import struct

import numpy as np
from scipy.spatial import ConvexHull

from feasibility_observations import q, t
from response_audit import check, read

ROOT = Path(__file__).parent


def specification():
    spec = read(ROOT/"opportunity_spec.json")
    request = read(ROOT/"response-audit-request.json")
    check(spec["mode"]==request["mode"] and spec["id"]==request["id"] and
          spec["revision"]==3, "experiment binding")
    return design(os.environ["GITHUB_SHA"],spec)


def design(seed,spec):
    """Each request determines one realization, including the nuisance order."""
    words = struct.unpack(">10H",bytes.fromhex(seed))
    u = [(w+.5)/65536 for w in words]
    def length(value):
        # Dyadic endpoints divisible by three also give exact straight controls.
        return 3*round(value*2**19/3)/2**19
    reach = length(6.20+.08*u[0])
    gap = reach-2*length(2.35+.045*u[1])
    aperture = length(reach/2+.10*(u[2]-.5))
    breadth = length(reach/sqrt(2)+.20*(u[3]-.5))
    height = length(reach/sqrt(2)+.22*(u[4]-.5))
    lean = length((.24+.16*u[5])*(1 if words[9]&1 else -1))
    thin = length(.89+.018*u[6])
    weight = length(1.04+.06*u[7])
    taper = length(weight/12)
    half = length(reach/2)
    lateral = length(reach*sqrt(3)/2+.12*(u[8]-.5))
    k = 4*tan(pi/8)/3

    # Each command is a cubic with end radii. Coordinate origin is the cell center.
    def line(p,r,x,y):
        return dict(ends=[p,x],radii=[r,y],handles=None)

    def open_span(west,east,b,r,shift=0.):
        mid = (west+east)/2+shift
        poles = [[east,0],[mid,-b],[west,0],[mid,b]]
        dirs = [(0,-1),(-1,0),(0,1),(1,0)]
        result = []
        for j,p in enumerate(poles):
            h = (j+1)%4
            x = poles[h]
            size = [length(abs(m-n)*k) for m,n in zip(p,x,strict=True)]
            if spec.get("revision",1)>=2:
                # At a horizontal tangent rho = 3 h_x^2 / (2 (b - h_y)).
                # Keep the vertical span and both poles. Broaden the shoulder
                # just enough to put the center of curvature across the chord.
                step = 3/2**19
                if 3*size[0]**2 < 2*b*(b-size[1]):
                    size[0] = ceil(sqrt(2*b*(b-size[1])/3)/step)*step
                check(size[0]<abs(x[0]-p[0]),"incompatible shoulder")
            handles = [[a+d*s for a,d,s in zip(p,dirs[j],size,strict=True)],
                       [a-d*s for a,d,s in zip(x,dirs[h],size,strict=True)]]
            # Use the same radial taper at both anchors, before and after opening.
            widths = r if isinstance(r,list) else [r]*4
            result.append(dict(ends=[p,x],radii=[widths[j],widths[h]],handles=handles))
        return result

    # The two interventions are defined on shared extremes. The first retains
    # the outer poles. The second preserves both endpoints of the full chord.
    joined = (open_span(-reach,-gap,aperture,thin)
              + [line([-gap,0],thin,[gap,0],thin)]
              + open_span(gap,reach,aperture,thin))
    broad = open_span(-reach,reach,height,thin,lean)
    full = open_span(-breadth,breadth,height,[weight-taper,weight,weight+taper,weight])
    chord = [line([-breadth,0],weight+taper,[breadth,0],weight-taper)]
    root = length(gap/2)
    extension = (open_span(-reach,root,length((reach+aperture)/2**1.5),weight)
                 + [line([root,0],weight,[reach,0],weight-taper)])
    balanced = [line([0,0],weight,tip,weight) for tip in
                ([0,-2*half],[-lateral,half],[lateral,half])]

    if spec.get("revision",1)>=3:
        # Offset the convex hull of the shared rays. Split arcs at axial
        # extrema and straight exposed faces at their vertical extrema.
        rho = length(breadth/sqrt(2))
        factor = (sqrt(reach*breadth)-rho)/reach
        tips = [v["ends"][1] for v in balanced]
        full,chord = surround(tips,factor,rho,weight,taper,length,line)

    definitions = {
        "divide":(broad,joined),
        "open":(chord,full),
        "extend":(extension,extension),
        "balance":(balanced,balanced)
    }
    ops = spec["operations"]
    check(ops in (["divide"],["open"],["divide","open"],["open","divide"]), "edit domain")
    fixed = [key for key in definitions if key not in ops]
    # Canonicalize the edited block for the existing row and transaction tooling.
    # Order within the fixed block is independent of every measurement.
    offset = (words[9]//2)%len(fixed)
    order = ops+fixed[offset:]+fixed[:offset]
    slots = []
    for key in order:
        old,new = definitions[key]
        varying = key in ops
        switches = []
        if varying:
            target = old if key=="divide" else new
            points = [v["ends"][0] for v in target]
            for which in (min,max):
                y = which(p[1] for p in points)
                row = [p for p in points if p[1]==y]
                switches.append([min(row,key=lambda p:abs(p[0])),key=="open"])
            extremes = [which(points,key=lambda p:p[0]) for which in (min,max)]
            switches.append([[sum(pair)/2 for pair in zip(*extremes,strict=True)],key=="divide"])
        slots.append(dict(action=key if varying else None,description=key,
                          before=old if varying else new,after=new,switches=switches))
    return dict(seed=seed,words=list(words),spec=spec,slots=slots)


def surround(tips,factor,rho,weight,taper,quantize,line):
    """One outer parallel curve from a point set. No stored shape coordinates."""
    points = np.array(tips)*factor
    hull = points[ConvexHull(points).vertices]
    def normal(edge):
        return atan2(edge[1],edge[0])-pi/2
    def point(origin,angle):
        return [quantize(x+rho*d) for x,d in zip(origin,[cos(angle),sin(angle)],strict=True)]
    def tangent(endpoint,angle,h):
        return [x+quantize(h*d) for x,d in zip(endpoint,[-sin(angle),cos(angle)],strict=True)]
    arcs = []
    for i,center in enumerate(hull):
        center = list(map(quantize,center))
        low = normal(hull[i]-hull[i-1])
        high = normal(hull[(i+1)%len(hull)]-hull[i])
        high = low+(high-low)%(2*pi)
        angles = [low]+[k*pi/2 for k in range(floor(2*low/pi)+1,ceil(2*high/pi))
                        if low+1e-12<k*pi/2<high-1e-12]+[high]
        for u,v in zip(angles,angles[1:]):
            x,y = point(center,u),point(center,v)
            h = rho*4*tan((v-u)/4)/3
            arcs.append(dict(ends=[x,y],handles=[tangent(x,u,h),tangent(y,v,-h)],
                             radius_center=center,turn_radius=rho))
    knots = [p for arc in arcs for p in arc["ends"]]
    lo,hi = [f(knots,key=lambda p:p[0]) for f in (min,max)]
    check(lo[0]==-hi[0] and lo[1]==hi[1],"carrier alignment")
    def width(p):
        return weight-quantize(taper*p[0]/hi[0])
    def connector(x,y):
        return line(x,width(x),y,width(y))
    paths = []
    for i,arc in enumerate(arcs):
        x,y = arcs[i-1]["ends"][1],arc["ends"][0]
        if x!=y:
            if x[1]==y[1]:
                mid = [(x[0]+y[0])/2,y[1]]
                paths.extend((connector(x,mid),connector(mid,y)))
            else:
                paths.append(connector(x,y))
        paths.append(dict(arc,radii=list(map(width,arc["ends"]))))
    return paths,[connector(lo,hi)]


def draw(empty,commands):
    check(not empty.graph.edges, "expected empty graph")
    state = empty
    nodes = {}
    for edge in commands:
        x,y = [np.asarray(p)+12. for p in edge["ends"]]
        handles = edge["handles"]
        path = q.c.line(x,y) if handles is None else [x,*(np.asarray(handles)+12.),y]
        active = tuple(nodes.get(tuple(p)) for p in (x,y))
        state,assigned = state.insert(path,edge["radii"],active)
        for p,index in zip((x,y),assigned,strict=True):
            nodes[tuple(p)] = index
    return state


def endpoint(plan):
    return tuple(draw(s,row["after"]) for s,row in zip(q.joint_empty(),plan["slots"],strict=True))


def change(plan,states,*indices,reverse=False):
    """One joint change, from exact old paths, retaining all unedited programs."""
    check(indices and len(set(indices))==len(indices) and
          set(indices)<=set(range(len(plan["spec"]["operations"]))), "inactive coordinate")
    old,new = ("after","before") if reverse else ("before","after")
    trial = list(states)
    for i in indices:
        entry,state = plan["slots"][i],states[i]
        blank = state.delete(range(len(state.graph.edges)))
        source = draw(blank,entry[old])
        check(t.f.wire(q.serial(source))==t.f.wire(q.serial(state)), "stale command")
        trial[i] = draw(blank,entry[new])
    return tuple(trial)


def switches(plan,name):
    bits = {"start":"0","end":"1"}.get(name,name)
    check(len(bits)==len(plan["spec"]["operations"]) and set(bits)<={"0","1"},"arm")
    return [[[[x+12.,y+12.],present if bits[i]=="1" else not present]
             for (x,y),present in slot["switches"]] for i,slot in enumerate(plan["slots"])]
