"""Generate a single exposed physical problem before any observations.

Only the calibrator has an incidence design. Neither geometry access nor
construction is restricted to this domain. There is no objective query here.
"""
from math import ceil, pi, sqrt, tan
from pathlib import Path
import os
import struct

import numpy as np

from feasibility_observations import q, t
from response_audit import check, read

ROOT = Path(__file__).parent


def specification():
    spec = read(ROOT/"opportunity_spec.json")
    request = read(ROOT/"response-audit-request.json")
    check(spec["mode"]==request["mode"] and spec["id"]==request["id"] and
          spec["revision"]==2, "experiment binding")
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
            if spec.get("revision",1)==2:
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
            # Follow the two displaced extrema and the midpoint of their chord.
            for j in (1,3):
                switches.append([target[j]["ends"][0],key=="open"])
            switches.append([[0,0],key=="divide"])
        slots.append(dict(action=key if varying else None,description=key,
                          before=old if varying else new,after=new,switches=switches))
    return dict(seed=seed,words=list(words),spec=spec,slots=slots)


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
