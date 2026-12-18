"""C1. Exposed opportunities with fixed references and no search."""
import math
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np
from shapely.geometry import box

import intervention_trace as b
from response_audit import check, read, save

a,d,f,j,q,v = b.a,b.d,b.f,b.j,b.q,b.v
WIDTH,HEIGHT,Y = 10.2,4.8,13.35
SHIFT = np.array([.31,-.22])
NAMES = ("base","bow","long","shift","shiftBow","shiftLong","micro","split",
         "extend","open","locks","left","right","both")
PRIMARY = ((0,1),(2,1),(3,4),(5,4))
CONTROLS = ((0,2),(0,3),(1,4),(2,5),(0,6),(0,7),(0,8),(0,9))
COUPLED = ((10,11),(10,12),(10,13),(11,13),(12,13))
MASKS = dict(all=np.ones(len(d.IDS),bool),visible=~d.AXIS,initial=d.FIRST,additional=~d.FIRST)


def bow_length():
    r = 3*HEIGHT/WIDTH
    return WIDTH*(math.hypot(1,r)+math.asinh(r)/r)/2


def straight(s,width=WIDTH):
    return b.stroke(s,[12-width/2,Y],[12+width/2,Y])


def bars(s):
    for x in (8.45,15.55):
        s = b.stroke(s,[x,8.],[x,16.])
    return s


def programs():
    empty,fork,ring,pair = q.joint_empty()
    bar = straight(empty)
    bow = b.alter(bar,handle=(0,1,-HEIGHT))
    long = straight(empty,bow_length())
    fork = b.stroke(fork,[10.6,6.9],[10.6,12.3])
    fork = b.stroke(fork,[10.6,12.3],[10.6,17.1],(1,None))
    fork = b.stroke(fork,[10.6,12.3],[16.,12.3],(1,None))
    ring,_ = ring.insert([[7.85,12],[7.85,6.4],[16.15,6.4],[16.15,12]],[b.R,b.R])
    ring,_ = ring.insert([[16.15,12],[16.15,17.6],[7.85,17.6],[7.85,12]],[b.R,b.R],(1,0))
    bridge = bars(pair).surgery(add=box(8.45,10.95,15.55,13.05))
    micro = b.alter(bar,node=(0,0,float(np.nextafter(bar.graph.nodes[0,0],np.inf))))
    split = f.replay(bar,[[0,.5]])[0]
    xs = [bar,bow,long]
    groups = [[s,fork,ring,bridge] for s in (*xs,*(q.translated(z,SHIFT) for z in xs),micro,split)]
    groups.append([bar,b.stroke(fork,[10.6,12.3],[7.2,12.3],(1,None)),ring,bridge])
    groups.append([bar,fork,ring.surgery(cut=box(14.2,9.65,18.5,14.35)),bridge])

    # Independent positive patches deliberately leave the two axis locks intact.
    _,stem,rails,_ = q.joint_empty()
    signed = straight(stem).surgery(add=box(10.95,7.65,13.05,Y))
    closed = bars(rails)
    for y in (8.,16.):
        closed = closed.surgery(add=box(8.45,y-1.05,15.55,y+1.05))
    curved = b.alter(b.alter(closed,handle=(0,0,-2.2)),handle=(1,0,2.2))
    groups.extend([[x,signed,y,bridge] for y in (closed,curved) for x in (bar,bow)])
    return groups


def prepare(out,groups):
    states = programs()
    for name,row in zip(NAMES,states,strict=True):
        canonical = [f.restore(q.serial(s)) for s in row]
        for s,z in zip(row,canonical,strict=True):
            check(s.region(.01).equals(z.region(.01)),"round trip "+name)
            check(all(b.pa.resolution(max(r))==9 for p,r in a.curves(z.graph)),"resolution")
        groups[name] = j.export(canonical,name,out)
    parent = q.serial(states[0][0])
    resolved,info = f.resolve(parent,dict(parent=f.digest(parent),steps=[[0,.5]],
                                      presented=q.serial(states[7][0])))
    check(info["unchanged"] and f.wire(parent)==f.wire(resolved),"refinement")
    grid = b.pa.clouds(states[7][0],info["segments"])[3]
    original = a.axis_points(states[0][0].graph)
    check(grid.shape==original.shape and abs(grid-original).max()<=1e-10,"refinement grid")
    check(f.wire(parent)!=f.wire(q.serial(states[6][0])),"micro")
    lengths = []
    for k in range(6):
        _,paths = d.independent_lengths(states[k][0].graph,"original",0)
        lengths.append(float(paths[0]))
        check(abs(paths[0]-(WIDTH if k%3==0 else bow_length()))<=1e-8,"arclength")
    for k in range(3):
        check(j.same_state(q.serial(q.translated(states[k][0],SHIFT)),q.serial(states[k+3][0])),
              "placement replay")
    save(out/"design.json",dict(arms=NAMES,primary=PRIMARY,controls=CONTROLS,coupled=COUPLED,
         analytic_length=bow_length(),measured_lengths=lengths,shift=SHIFT,split=info,
         split_grid_error=abs(grid-original).max()))


def evidence(full,out):
    midpoint = np.array([12.,Y-.75*HEIGHT])
    pair = (2,[])
    entries = [(u,k,0,tuple(midpoint+(SHIFT if k==4 else 0)),False,True,pair,pair)
               for u,k in PRIMARY]
    entries += [
        (0,8,1,(7.8,12.3),False,True,(3,[(10.6,12.3)]),(4,[(10.6,12.3)])),
        (0,9,2,"topology",(1,1),(1,0),(0,[]),pair),
        (10,11,0,tuple(midpoint),False,True,pair,pair),
        (10,12,2,(6.2,12.),False,True,(0,[]),(0,[]))]
    results = {}
    for u,k,i,feature,lo,hi,left,right in entries:
        name = NAMES[u]+"-"+NAMES[k]
        before,after = full[u][i],full[k][i]
        geometry = b.support(before,after,feature,lo,hi)
        x,y = b.trace(before,feature,left),b.trace(after,feature,right)
        retained = b.retention(x,y,feature,lo,hi,geometry)
        save(out/(name+"-trace.json"),dict(column=i,feature=feature,targets=[lo,hi],
             expected=[left,right],geometry=geometry,before=x,after=y,retention=retained))
        results[name] = retained
    return results


def change(x,y,reference_x,reference_y,valid):
    check(x.shape==y.shape==reference_x.shape==reference_y.shape==(2922,),"rows")
    result = {}
    for name,mask in MASKS.items():
        u,k = x[mask],y[mask]
        p,r = reference_x[mask],reference_y[mask]
        new = np.flatnonzero(mask & (x<=.74) & (y>.74))
        repaired = np.flatnonzero(mask & (x>.74) & (y<=.74))
        gain,ref = float(u.max()-k.max()),float(p.max()-r.max())
        primary = gain>1e-6 and not len(new)
        verified = ref>1e-6 and not np.any((p<=.74)&(r>.74))
        result[name] = dict(rows=len(u),peak_before=u.max(),peak_after=k.max(),gain=gain,
            ref_gain=ref,new=new,repaired=repaired,agreement=bool(primary==verified),
            protected=bool(valid and primary and verified))
    return result


def evaluate(full,guards,table,traces,out):
    with np.load(out/"verified.npz",allow_pickle=False) as archive:
        verified = {tuple(key):row for key,row in zip(archive["keys"],archive["dense"],strict=True)}
    def collect(t,k):
        return np.concatenate([t[i,l,k,k] for i,l in d.PAIRS])
    data,refs,arms = [],[],{}
    for k,name in enumerate(NAMES):
        x,y = collect(table,k),collect(verified,k)
        data.append(x)
        refs.append(y)
        arms[name] = dict(guards=guards[k]["passed"],summary=j.describe(x,d.IDS),
                          verification_error=j.jr.parity(x,y))
    locks = []
    for i,l in ((0,1),(2,3)):
        p,r = [d.points(full[10][k],"axis",0) for k in (i,l)]
        check(np.array_equal(p,r),"source axes")
        check(not full[10][i]["d"]["region"].equals(full[10][l]["d"]["region"]),"identical ink")
        fixed = 12 if i==0 else 11
        check(np.array_equal(table[i,l,10,10],table[i,l,fixed,fixed]),"fixed comparison")
        score = verified[i,l,10,10][0]
        check(abs(score-1.)<=1e-10,"identity score")
        locks.append(dict(pair=[i,l],unchanged_in=NAMES[fixed],score=score))
    contrasts = {}
    for u,k in PRIMARY+CONTROLS+COUPLED:
        name = NAMES[u]+"-"+NAMES[k]
        valid = guards[u]["passed"] and guards[k]["passed"]
        result = change(data[u],data[k],refs[u],refs[k],valid)
        if (u,k) in ((10,11),(10,12)):
            check(result["all"]["ref_gain"]<=1e-6,"single-slot obstruction")
        retained = traces.get(name)
        contrasts[name] = dict(both_guards=bool(valid),rows=result,
            measurements_retained=None if retained is None else bool(retained["retained"] and
                retained["incidence_counts"]==[27,27]))
    save(out/"contrasts.json",contrasts)
    def positive(item):
        return item["rows"]["all"]["protected"] and item["rows"]["visible"]["protected"]
    transfer = all(positive(contrasts[k]) and contrasts[k]["measurements_retained"]
                   for k in (NAMES[u]+"-"+NAMES[v] for u,v in PRIMARY))
    joint = contrasts["locks-both"]
    return dict(arms=arms,locks=locks,matched_transfer=transfer,
                joint_protected=joint["rows"]["all"]["protected"],
                joint_visible_and_all=positive(joint),
                contrasts={k:{view:dict(new=len(z["new"]),repaired=len(z["repaired"]),
                   protected=z["protected"],agreement=z["agreement"],gain=z["gain"])
                   for view,z in rec["rows"].items()} for k,rec in contrasts.items()})


def run(out,groups):
    start = perf_counter()
    check(len(d.GRID)==1200 and j.jr.LIMIT==.74 and len(d.IDS)==2922 and
          [z for z,keep in zip(d.IDS,d.FIRST,strict=True) if keep]==j.index(5),"configuration")
    prepare(out,groups)
    full,guards,table,overlap,verification,peaks,first,restarted,scored = d.measure_panel(
        groups,out,expected_groups=len(NAMES))
    traces = evidence(full,out)
    report = evaluate(full,guards,table,traces,out)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        **report,traces=traces,verification=verification,winners=peaks,overlap_error=overlap,
        work=[d.work(list(groups.values())),d.work(full)],observation_renders=784,
        raw_masks=2352,minimized_masks=2352,initial_seconds=first-start,
        restart_and_guards_seconds=restarted-first,full_seconds=scored-restarted,
        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                d.gallery(groups,out,["# C1 controlled opportunities","",
                    "Rows include rejected controls. The first six compare chord, bend and equal length at "
                    "two placements. Micro, split, extend and open are controls. The last four show the two "
                    "axis conflicts, each individual edit and both edits. Signed patches appear only in ink. "
                    "Triplets are 14, 18 and 24 px. Blue source is transformed onto orange target.","",
                    "[Protocol](../../../CONTROLLED_OPPORTUNITIES.md) · [Contrasts](contrasts.json) · "
                    "[Full evidence](summary.json)",""])
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Opportunities {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(15)
