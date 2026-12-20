"""D3. Verified scoring and joint restoration before an independent edit control."""
from itertools import combinations
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import joint_repair as repair
import placement_transfer as t
import score_disagreement as audit
from response_audit import PAIRS, ROOT, VIEWS, check, read, save

a,d,j,q = t.a,t.d,t.j,t.q
D2 = ROOT/"response-audit-20261220-02"
D3 = ROOT/"response-audit-20261220-03"
PARTS = dict(axis=t.LAYER==0,original=(t.LAYER>0)&(t.LAYER<=2),additional=t.LAYER>2)
NAMES = ("start","rigid","split","deform","signed","link")


def numerical():
    # Non-raster point sets with uneven sampling, curvature and asymmetric support.
    u = np.linspace(-1.,1.,67)
    clouds = [np.column_stack((u, np.sin(u*k)+u*u/(k+1))) for k in (1.,2.7,4.2)]
    clouds.append(np.vstack([clouds[1],clouds[1][::3]+[.07,-.12]]))
    fields = {}
    for bits,kind in ((32,np.float32),(64,np.float64)):
        fields[bits] = ([a.old.point_vectors(p,[a.ID],dtype=kind)[0] for p in clouds],
                        [a.old.point_vectors(p,a.old.FINE,dtype=kind) for p in clouds])
    refs = np.stack([d.fields(p,d.IDENTITY)[0] for p in clouds])
    oracle = np.stack([refs@d.fields(p,d.GRID).T for p in clouds],axis=1)
    errors = {}
    for bits,(targets,sources) in fields.items():
        for accum,kind in ((32,np.float32),(64,np.float64)):
            left = np.asarray(targets,dtype=kind)
            test = np.stack([left@right.astype(kind,copy=False).T for right in sources],axis=1)
            errors[f"{bits}_{accum}"] = float(abs(test-oracle).max())
    score,win,idx,n = j.r.directional_scores(clouds+clouds[:1])
    check(score.dtype==np.float64 and n==4 and idx.tolist()==[0,1,2,3,0],"scorer storage")
    actual = np.take_along_axis(oracle,win[...,None],axis=2)[...,0]
    batch = j.r.directional_scores(clouds[::-1])[0][::-1,::-1]
    check(errors["64_64"]<=1e-12 and all(j.jr.parity(score.ravel(),z.ravel())<=1e-12
          for z in (oracle.max(axis=2),actual,batch)), "numerical controls")
    return dict(max_errors=errors,directed_scores=7*16*1200,requests=9,hits=1)


def decide(x,y,rx,ry,valid,retained):
    return j.jr.restoration(x,y,rx,ry,PARTS,base_ok=valid[0],trial_ok=valid[1],retained=retained)


def logic():
    controls = read(D2/"scope.json")
    clear = np.full(len(t.IDS),.5)
    cases = {}
    for key,row in controls.items():
        x = clear.copy()
        if row["row"] is not None:
            x[row["row"]] = .8
        result = decide(x,clear,x,clear,[True,True],True)
        check(result["feasible"] and result["replace"]==(key!="clean"),"repair scope "+key)
        cases[key] = result
    # Two disjoint collisions tie for the worst residual. Only a joint change can clear it.
    x = clear.copy()
    x[[1,-1]] = .88
    corners = {}
    for i,k in ((0,0),(1,0),(0,1),(1,1)):
        y = x.copy()
        if i:
            y[1] = .5
        if k:
            y[-1] = .5
        result = decide(x,y,x,y,[True,True],True)
        check(result["replace"]==bool(i and k),"simultaneous decision")
        corners[str(i)+str(k)] = result
    return dict(scope=cases,corners=corners)


def score(groups,out):
    full = list(groups.values())
    begin = perf_counter()
    table = j.measure(full,t.PHASES,out/"full.npz",within=True)
    primary = perf_counter()-begin
    opts = dict(phase_count=33,filename="full.npz")
    proof = d.verify(full,out,within=True,expected_groups=len(full),**opts)
    check(max(proof["dense_error"],proof["winner_error"])<=1e-12,"float64 replay")
    reference = t.c3.diagonal(out/"verified.npz","dense")
    x = np.stack([t.vector(table,h) for h in range(len(full))])
    y = np.stack([t.vector(reference,h) for h in range(len(full))])
    work = d.work(full)
    check(work["directed_transform_scores"]==proof["transforms"],"score work")
    peaks = d.witness_chart(full,out,tuple(groups),**opts)
    return x,y,dict(work=work,primary_seconds=primary,independent=proof,winners=peaks)


def archived_group(name,root=audit.D1,*,count=33):
    check(count in (5,33),"archive phase count")
    records = read(root/(name+".json"))
    check([rec["identity"] for rec in records]==list(range(4)),"archived group order")
    t.reload_bytes(t.wire(records))
    group = []
    suffix = "-audit-pixels.npz" if count==33 else "-pixels.npz"
    with np.load(root/(name+suffix),allow_pickle=False) as z:
        ink = z["ink"]
        masks = [z["masks_"+str(size)] for size in q.sr.SIZES]
    check(ink.shape==(4,count,112,112) and all(m.shape[:3]==(4,count,2) for m in masks),"pixel coverage")
    for i,rec in enumerate(records):
        s = t.f.restore(rec["state"])
        phases = []
        for p in range(count):
            stages = [m[i,p] for m in masks]
            cloud = {ch:np.argwhere(stages[h//2][h%2])[:,::-1].astype(float)
                     for h,ch in enumerate(VIEWS[1:])}
            phases.append(dict(ink=ink[i,p],stages=stages,points=cloud))
        phases[0]["points"]["axis"] = a.axis_points(s.graph)
        group.append(dict(s=s,record=rec,phases=phases,d=phases[0]))
    return group


def commit(out,key,source,trial,result):
    before,after = t.snapshot(source),t.snapshot(trial)
    result["checkpoint"] = t.transaction(out/(key+"-state.json"),before,after,result["replace"])
    check(before==t.snapshot(source) and after==t.snapshot(trial),"mutation")


def replay(out):
    out.mkdir()
    groups = {n:archived_group(n) for n in t.NAMES}
    x,y,info = score(groups,out)
    old,_,_,dense,_,five = audit.tables()
    check(j.jr.parity(y.ravel(),dense.ravel())<=1e-12,"archived independent replay")
    old_diff = abs(old-x)
    with np.load(D2/"disagreements.npz") as bad:
        ids = bad["dense"]
        check(len(ids)==6 and np.array_equal(old>.74,x>.74) and
              set(map(tuple,np.argwhere(old_diff>1e-6)))==set(map(tuple,ids)), "D2 attribution")
    first = j.jr.parity(x[:,t.LAYER<=1].ravel(),five.ravel())
    centers = t.replay_centers(groups,dict(zip(t.NAMES,x,strict=True)))
    prior = read(D2/"impact.json")
    moves,arms = {},{}
    for h,name in enumerate(t.NAMES):
        support = np.asarray(read(audit.D1/(name+"-support.json"))["kept"])
        arms[name] = dict(valid=read(audit.D1/(name+"-guards.json"))["passed"],
            retained=bool(support.all()),misses=np.argwhere(~support),
            parts={key:j.jr.statistics(x[h,m]) for key,m in t.CUTS.items()})
    for u,v in t.MOVES:
        i,k = t.NAMES.index(u),t.NAMES.index(v)
        key = u+"-"+v
        row = decide(x[i],x[k],y[i],y[k],[arms[n]["valid"] for n in (u,v)],arms[v]["retained"])
        before = prior["moves"][key]["dense"]
        check(row["new"]==before["lost"] and row["repaired"]==before["repaired"]
              and not row["replace"],"archived adverse decision")
        commit(out,key,groups[u],groups[v],row)
        moves[key] = row
    save(out/"replay.json",dict(**info,arms=arms,centers=centers,moves=moves,
        initial_error=first,old_peak=float(old_diff.max()),original_disagreements=ids,
        original_error=old_diff[tuple(ids.T)],new_error=abs(x-y)[tuple(ids.T)]))


def fixture():
    # Anonymous analytic controls. No measurements, target or archived state as input.
    left,right,fork,stroke = q.joint_empty()
    left,_ = left.insert([[7.45,12.2],[7.45,6.48],[16.55,6.15],[16.55,12.2]],[1.02,1.10])
    right,_ = right.insert([[6.9,12.8],[7.15,7.75],[16.15,7.],[17.1,12.8]],[1.12,1.02])
    site = np.array([12.,12.])
    hub = None
    for angle,length,radius in ((7,5.15,1.10),(128,5.45,1.14),(250,5.10,1.08)):
        alpha = np.radians(angle)
        tip = site+length*np.array([np.cos(alpha),np.sin(alpha)])
        fork,(hub,_) = fork.insert(q.c.line(site,tip),[1.09,radius],(hub,None))
    stroke,_ = stroke.insert(q.c.line([6.8,11.4],[17.2,12.6]),[1.03,1.18])
    return left,right,fork,stroke


def experiments(states,table):
    measured = np.stack([table[i,k,0,0] for i,k in PAIRS])
    trial,record = repair.propose(states,measured,5)
    check(len(record["changed"])==1,"fixture has no unique directed edit")
    slot, = record["changed"]
    state = states[slot]
    g = state.graph
    split,record["restriction"] = t.f.replay(state,[[0,.5]])
    deform = state.replace_graph(a.Graph(g.nodes.copy(),g.edges,g.handles*.72))
    p,radius = list(a.curves(trial[slot].graph))[-1]
    signed = state.surgery(add=q.v.sweep(p,radius,q.v.FINE_TOL))
    other = dict(rigid=q.translated(state,np.array([.071,-.043])),split=split,
                 deform=deform,signed=signed)
    controls = {key:tuple(item if i==slot else s for i,s in enumerate(states))
                for key,item in other.items()}
    controls["link"] = trial
    return controls,record


def support(group,slot,closed):
    kept = np.ones((4,33,3,2),bool)
    traces = []
    for i,z in enumerate(group):
        g = z["s"].graph
        loop = closed and slot==i
        if i==2:
            hub = g.nodes[0,:2]
            delta = g.nodes[1:,:2]-hub
            rays = delta/np.linalg.norm(delta,axis=1)[:,None]
            feature,expect = "topology",(3,[hub])
        elif i<2 and not loop:
            curve = a.dense(g)
            feature,expect = curve[curve[:,1].argmin()],(2,[])
        else:
            feature,expect = "topology",(0 if loop else 2,[])
        rows = t.b.trace(z,feature,expect,phases=t.PHASES)
        check(len(rows)==99,"relationship coverage")
        traces.append(rows)
        for p,(offset,desc) in enumerate(zip(t.PHASES,z["phases"],strict=True)):
            for h,(size,stages) in enumerate(zip(q.sr.SIZES,desc["stages"],strict=True)):
                row = rows[3*p+h]
                check(row["offset"]==offset and row["size"]==size,"support order")
                target = (1,int(loop)) if isinstance(feature,str) else True
                ok = all(v==target for v in row["values"])
                for kind,mask in enumerate(stages):
                    e = row["extraction"][kind]
                    valid = ok and e["incidence"] and tuple(e["topology"])==(1,int(loop))
                    if i==2:
                        link = t.c3.terminal_view(mask,a.vc.inverse_frame(desc["ink"],size),hub+offset,rays)
                        e["link"] = link
                        valid = valid and link["linked"]
                    kept[i,p,h,kind] = valid
    return dict(kept=kept,misses=np.argwhere(~kept),traces=traces)


def audit_group(group,name,slot,out,origin):
    full = j.restart(group,name,origin)
    for z in full:
        z["phases"].extend(j.r.phase_descriptions(z,t.PHASES[:1]+t.PHASES[5:])[1:])
    check(t.snapshot(group)==t.snapshot(full),"state restart")
    path = name+"-audit-pixels.npz"
    arrays = j.raster_arrays(full)
    if origin==D3 and name=="start":
        with np.load(origin/path,allow_pickle=False) as prior:
            check(set(prior.files)==set(arrays) and all(np.array_equal(prior[k],v)
                  for k,v in arrays.items()),"33-position start restart")
    np.savez_compressed(out/path,**arrays)
    j.r.phase_charts(full,out,name+"-audit",range(33))
    nine = j.guards([dict(z,phases=z["phases"][:9]) for z in full])
    top = [j.r.topology_profile(z["phases"]) for z in full]
    views,count = j.foundation.orbit_views(full)
    copies = [dict(pair=[i,k],**hit) for i,k in PAIRS
              for hit in j.foundation.pair_orbits(views[i],views[k])]
    check(nine["affine"]["tested"]==6 and all(z["tested"]==198 for z in top),"guards incomplete")
    valid = bool(nine["passed"] and not any(z["mismatches"] for z in top) and not copies)
    trace = support(full,slot,name in ("link","signed"))
    save(out/(name+"-guards.json"),dict(nine=nine,topology=top,unique=count,copies=copies,
        passed=valid,**trace))
    return full,dict(valid=valid,misses=trace["misses"],retained=bool(trace["kept"].all()))


def fresh(out,groups):
    states = fixture()
    start = groups["start"] = j.export(states,"start",out)
    original = t.snapshot(start)
    initial = j.measure([start],j.r.PHASES,out/"input.npz",within=True)
    trials,proposal = experiments(states,initial)
    save(out/"proposal.json",proposal)
    slot, = proposal["changed"]
    for name,trial in trials.items():
        groups[name] = j.export(trial,name,out)
    check(tuple(groups)==NAMES and t.snapshot(start)==original,"trial lineage")
    five = j.measure(list(groups.values()),j.r.PHASES,out/"five.npz",within=True)
    j.jr.parity(t.vector(initial,0),t.vector(five,0))
    return slot,five


def resume(groups):
    proposal = read(D3/"proposal.json")
    check(proposal["changed"]==[0],"frozen proposal")
    for name in NAMES:
        group = archived_group(name,D3,count=5)
        if name!="start":
            check(t.snapshot(group[1:])==t.snapshot(groups["start"][1:]),"changed rival")
        groups[name] = group
    initial = t.c3.diagonal(D3/"input.npz","values")
    five = t.c3.diagonal(D3/"five.npz","values")
    check(len(initial)==6 and len(five)==36,"initial pair coverage")
    j.jr.parity(t.vector(initial,0),t.vector(five,0))
    return proposal["changed"][0],five


def coverage(scores,slot):
    # Necessary edit sets for four identities. Touching an edge does not resolve it.
    values = np.asarray(scores).reshape(len(PAIRS),-1)
    counts = (values>j.jr.LIMIT).sum(axis=1)
    edges = [p for p,n in zip(PAIRS,counts,strict=True) if n]
    fixed = np.array([slot not in p for p in PAIRS])
    for size in range(5):
        covers = [c for c in combinations(range(4),size) if all(set(c).intersection(p) for p in edges)]
        if covers:
            return dict(flags=counts,minimum_covers=covers,fixed_flags=int(counts[fixed].sum()),
                        fixed_peak=float(values[fixed].max()))


def evaluate(out,groups,origin,slot,five):
    start = groups["start"]
    original = t.snapshot(start)
    full,arms = {},{}
    for name,group in groups.items():
        full[name],arms[name] = audit_group(group,name,slot,out,origin)
    x,y,info = score(full,out)
    fixed = np.array([slot not in (i,k) for i,k,*_ in t.IDS])
    info["initial_coverage"] = coverage(t.vector(five,0),slot)
    for i,name in enumerate(NAMES):
        row = arms[name]
        row["coverage"] = coverage(x[i],slot)
        row["fixed_error"] = max(j.jr.parity(z[0,fixed],z[i,fixed]) for z in (x,y))
        check(row["fixed_error"]<=1e-12,"unchanged pair drift")
        row["overlap"] = j.jr.parity(x[i,t.LAYER<=1],t.vector(five,i))
        row["parts"] = {key:j.jr.statistics(x[i,m]) for key,m in t.CUTS.items()}
        row["worst"] = t.IDS[x[i].argmax()]
        row["holes"] = int(full[name][slot]["d"]["quality"]["vector_topology"][1])
        row["axis_flags"] = int((x[i,t.CUTS["axis"]]>.74).sum())
    moves = {}
    for k,name in enumerate(NAMES[1:],1):
        row = decide(x[0],x[k],y[0],y[k],[arms["start"]["valid"],arms[name]["valid"]],
                     arms[name]["retained"])
        # Nuisance, representation and alternative physical controls are read-only.
        row["would_replace"] = row["replace"]
        row["replace"] = bool(name=="link" and row["replace"] and arms[name]["holes"]==1
                              and arms["start"]["holes"]==0)
        commit(out,name,full["start"],full[name],row)
        moves[name] = row
    check(t.snapshot(start)==original,"changed start")
    s,l = full["signed"][slot],full["link"][slot]
    difference = s["d"]["region"].symmetric_difference(l["d"]["region"]).area
    link_arrays = j.raster_arrays(full["link"])
    agreement = {key:bool(np.array_equal(v[slot],link_arrays[key][slot]))
                 for key,v in j.raster_arrays(full["signed"]).items()}
    construction = dict(accepted=moves["link"]["replace"],progress=moves["link"]["progress"],
        signed_region_difference=difference,same_observations=agreement,
        contrast=bool(moves["link"]["replace"] and
                      not any(v["would_replace"] for k,v in moves.items() if k!="link")))
    save(out/"index.json",dict(arms=NAMES,rows=t.IDS,phases=t.PHASES,transforms=d.GRID,layer=t.LAYER))
    work = [d.work([start]),d.work(list(groups.values()))]
    save(out/"control.json",dict(**info,arms=arms,moves=moves,construction=construction,initial_work=work))
    return construction


def run(out,*,recover=False):
    start = perf_counter()
    origin = D3 if recover else out
    if not recover:
        save(out/"numerical.json",numerical())
        save(out/"logic.json",logic())
        replay(out/"archive")
    rechecked = perf_counter()
    groups = {}
    try:
        slot,five = resume(groups) if recover else fresh(out,groups)
        construction = evaluate(out,groups,origin,slot,five)
    finally:
        if groups:
            d.gallery(groups,out,["# D3. Joint repair controls","",
                "Rows show the start, translation, exact subdivision, continuous deformation, signed ink "
                "and the proposed link. Includes rejected states. The signed control leaves generating axes "
                "unchanged. Triplets show 14, 18 and 24 px. Blue is transformed onto orange.","",
                "[Protocol](../../../JOINT_REPAIR_CHECK.md) · [Rows and offsets](index.json) · "
                "[D1 controls](../response-audit-20261220-01/GALLERY.md) · "
                f"[D1 recomputed witnesses](../{origin.name}/archive/witnesses.png)","",
                f"[Five-position controls](../{origin.name}/GALLERY.md) · "
                "[Recovery protocol](../../../JOINT_REPAIR_RECOVERY.md)" if recover else "",""])
    renders = len(groups)*4*(33 if recover else 38)
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         construction=construction,archive_rows=470520,fresh_rows=len(groups)*len(t.IDS),
         observation_renders=renders,raw_masks=3*renders,minimized_masks=3*renders,
         reused_archive=origin.name if recover else None,
         numeric_and_archive_seconds=None if recover else rechecked-start,seconds=perf_counter()-start,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        check(sys.argv[2:] in ([],["--resume"]),"unexpected arguments")
        run(Path(sys.argv[1]),recover=bool(sys.argv[2:]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D3 {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:190]}",file=sys.stderr)
        sys.exit(21)
