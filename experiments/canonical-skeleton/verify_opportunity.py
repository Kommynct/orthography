"""Independent decoding, physical replay and decision from the frozen experiment."""
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import a, b
import opportunity_observations as obs
from opportunity_program import specification
from response_audit import read, save
from verify_counter_repair import check_view
import verify_fork_repair as audit
from verify_joint_feasibility import ARMS, MOVES

prior = audit.prior


def prescribed(state,commands,curvature=False):
    """Decode the tape directly. Never invoke the edit or scoring implementation."""
    assert state.precision==1e-9 and state.added.is_empty and state.cut.is_empty
    g = state.graph
    points = {}
    for cmd,(i,j),(p,r) in zip(commands,g.edges,a.curves(g),strict=True):
        x,y = np.asarray(cmd["ends"])+12.
        assert np.array_equal(p[[0,3]],[x,y]) and np.array_equal(r[[0,3]],cmd["radii"])
        for site,index in ((x,i),(y,j)):
            assert points.setdefault(tuple(site),index)==index
        if cmd["handles"] is None:
            assert np.array_equal(3*p[1:3],[2*x+y,x+2*y])
        else:
            assert np.array_equal(p[1:3],np.array(cmd["handles"])+12.)
            if "turn_radius" in cmd:
                # Check each corner from its physical tangents and radii.
                # The allowed absolute errors follow from rounding one point
                # and one handle to the nearest grid coordinates.
                radius = cmd["turn_radius"]
                vector = p[[0,3]]-(12.+np.array(cmd["radius_center"]))
                tangent = np.diff(p,axis=0)[[0,2]]
                grid = 3/2**19
                assert max(abs(np.linalg.norm(vector,axis=1)-radius))<=grid
                assert max(abs((vector*tangent).sum(1)))<=grid*(radius+np.linalg.norm(tangent,axis=1).max())
                assert np.all(vector[:,0]*tangent[:,1]>vector[:,1]*tangent[:,0])
            elif curvature:
                # Decode the actual horizontal extremum tangent in either order.
                u,v,w,z = p if p[1,1]==p[0,1] else p[::-1]
                assert u[1]==v[1] and w[0]==z[0]
                hx = abs(v[0]-u[0])
                depth = abs(z[1]-u[1])
                # All operands are short dyadics. Cross multiplication is exact.
                assert 0<hx<abs(z[0]-u[0]) and 3*hx*hx>=2*depth*abs(w[1]-u[1])
    assert len(points)==len(g.nodes) and sorted(points.values())==list(range(len(g.nodes)))


def intended(group,plan):
    name = group[0]["record"]["operation"]
    answer = []
    for i,(item,slot) in enumerate(zip(group,plan["slots"],strict=True)):
        assert item["record"]["identity"]==i and item["record"]["operation"]==name
        active = slot["action"] is not None
        second = active and (name=="end" or name in ARMS and name[i]=="1")
        prescribed(item["s"],slot["after" if second else "before"],plan["spec"]["revision"]>=2)
        answer.append([[list(12.+np.array(p)),bool(flag==second)] for p,flag in slot["switches"]])
    return answer


def inspect(g):
    holes = []
    for ax in g["axes"]:
        d = ax["incidence"]["degrees"]
        count = sum(d)//2-len(d)+1
        assert sum(d)%2==0 and ax["incidence"]["components"]==1
        assert ax["key"][:2]==[d.count(1),count] and d.count(3)==len(ax["sites"])
        holes.append(count)
    def view(group,i,row):
        ax = group["axes"][i]
        probes = {**ax["probes"]}
        for h,probe in enumerate(group["switches"][i]):
            probes["switch_"+str(h)] = probe
        return check_view(row,ax["sites"],probes,[1,holes[i]],ax["key"][0])
    return prior.inspect_guard(g,view_check=view,holes=holes)


def confirm(i,left,right,start,end):
    """Reconstruct the intervention from observed ends, including the switch sites."""
    before,after = left["s"].graph,right["s"].graph
    old,new = [g["axes"][i]["key"][:2] for g in (start,end)]
    assert (old,new) in (([0,1],[0,2]),([2,0],[0,1]))
    def anchors(g):
        x = g.nodes[:,0]
        return g.nodes[[x.argmin(),x.argmax()]]
    roots = anchors(before)
    assert np.array_equal(roots,anchors(after))
    loop = before if old[1] else after
    y = loop.nodes[:,1]
    features = [loop.nodes[y==z,:2].mean(0).tolist() for z in (min(y),max(y))]
    features.append(roots[:,:2].mean(0).tolist())
    wants = [not old[1],not old[1],bool(old[1])]
    assert start["switches"][i]==[[p,not flag] for p,flag in zip(features,wants,strict=True)]
    assert end["switches"][i]==[[p,flag] for p,flag in zip(features,wants,strict=True)]
    lt,rt = (1,old[1]),(1,new[1])
    results = [b.support(left,right,"topology",lt,rt),b.support(left,right,"area",None,None)]
    results.extend(b.support(left,right,p,not flag,flag) for p,flag in zip(features,wants,strict=True))
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in results)
    confirmed &= start["regions"][i]!=end["regions"][i]
    missing = []
    for h,(x,y) in enumerate(zip(start["traces"][i],end["traces"][i],strict=True)):
        for k,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or u["terminal_pixels"]!=old[0] or v["terminal_pixels"]!=new[0]
                or tuple(u["topology"])!=lt or tuple(v["topology"])!=rt or
                len(v["junction_pixels"])-len(u["junction_pixels"])!=2*old[1]):
                missing.append([h//3,h%3,k])
    return dict(physical=results,missing=missing,direction_confirmed=bool(confirmed and not missing))


def edge_check(groups,checks):
    data = confirm(0,*audit.untouched(groups),*checks)
    return dict(confirmed=data.pop("direction_confirmed"),**data)


def restart(out,plan):
    def observe(group):
        return obs.guards(group,intended(group,plan))
    if len(plan["spec"]["operations"])==1:
        audit.restart(out,program=lambda group,h:intended(group,plan),
                      observe=observe,validate=inspect,edit_check=edge_check)
    else:
        prior.restart(out,measure_guards=observe,inspect=inspect,confirm=confirm)


def directional(out,one,*,variants=None):
    names = variants if variants is not None else audit.NAMES if one else ARMS
    moves = [(names[0],n) for n in names[1:]] if one else MOVES
    width = len(names)
    if one and width==2:
        record = read(out/"control.json")["witness"]
    else:
        record = read(out/"turnover.json")
    proof = read(out/"restart.json")["independent"]
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as v:
        z = f["directed"]
        assert z.shape==(6*width,6535,2)
        for key,field in (("maxima","direction_error"),("selected","selected_error")):
            assert audit.compare(z,v[key])==proof[field]
        ties = f["tie_counts"]
        assert ties.shape==z.shape+(2,) and ties.min()>=1 and ties.max()<=1200
        assert np.all(ties[...,1]>=ties[...,0])
        assert (ties>1).sum((0,1,2)).tolist()==record["directional_ties"]
        assert (np.abs(z[...,0]-z[...,1])<=1e-12).sum()==record["direction_gap_ties"]
        for u,w in moves:
            i,j = names.index(u),names.index(w)
            changed = {0} if one else {k for k in range(2) if u[k]!=w[k]}
            fixed = [h for h,pair in enumerate(audit.PAIRS) if not changed.intersection(pair)]
            for arr in (z,v["maxima"]):
                audit.compare(arr[i::width][fixed],arr[j::width][fixed])
            flip,win = [f[key][i::width]!=f[key][j::width] for key in ("reverse","transform")]
            item = record if one and width==2 else record["changes"][u+"-"+w]
            assert item["winner_changes"]==np.flatnonzero(flip|win).tolist()
            assert item["direction_changes"]==flip.sum()


def verify(out,plan):
    one = len(plan["spec"]["operations"])==1
    directional(out,one)
    if one:
        audit.verify(out,validate=inspect)
    else:
        prior.verify(out,inspect=inspect,require_direction=True,protect_source=True)
        record = read(out/"verification.json")
        record.update(directional_maxima=2*record["rows"],confirmed_winners=2*record["rows"])
        save(out/"verification.json",record)


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("verification mode")
    out = Path(sys.argv[1])
    plan = read(out/"draw.json")
    assert plan==specification()
    (restart if sys.argv[2]=="restart" else verify)(out,plan)
