"""Fresh D7 replay. The verifier never imports the fixture or the decision."""
from hashlib import sha256
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import verify_joint_feasibility as prior
from feasibility_observations import a, b, d, extend, j, t
from fork_observations import guards
from response_audit import read, save
from verify_collision_attribution import compare

NAMES = ["start","end"]
PAIRS = list(combinations(range(4),2))
SIZES = (14,18,24)


def index(out,names=NAMES):
    spec = read(out/"index.json")
    views = ["axis"]+[f"{s}/{v}" for s in SIZES for v in ("raw","minimized")]
    rows = [[i,k,ch,p,q] for i,k in PAIRS for ch in views
            for p,q in product(range(1 if ch=="axis" else 33),repeat=2)]
    assert len(names)>=2 and len(set(names))==len(names)
    assert spec["arms"]==list(names) and spec["moves"]==[[names[0],n] for n in names[1:]]
    assert spec["directions"]==["right_to_left","left_to_right"]
    assert spec["ties"]==["exact","gap_at_most_1e-12"]
    assert len(rows)==39210 and spec["rows"]==rows
    old = read(Path(__file__).parent/"results/joint-response/response-audit-20261220-04/index.json")
    assert all(spec[k]==old[k] for k in ("rows","phases","transforms","layer"))
    assert np.array_equal(spec["transforms"],d.GRID) and np.array_equal(spec["phases"],t.PHASES)
    return rows


def view(g,i,row):
    double = g["axes"][0]["key"][0]==4
    sites = ([[9,12],[15,12]] if double else [[9,12]],[[12,12]],[],[])[i]
    count = (4 if double else 3,3,2,0)[i]
    want = (dict(hub=True,bridge=True,upper=double,lower=double),
            dict(hub=True),dict(center=True),{})[i]
    assert set(row["probes"])==set(want) and len(row["values"])==6
    for name,flag in want.items():
        rec = row["probes"][name]
        assert rec["expected"]==flag and len(rec["values"])==6
    if i==0:
        assert row["probes"]["upper"]["point"]==[16.0125,9.1875]
        assert row["probes"]["lower"]["point"]==[16.0125,14.8125]
    top = [1,int(i==3)]
    losses,kept = [],[]
    for h,name in enumerate(("ink","filtered","normalized","threshold","raw","minimized")):
        if row["values"][h]!=top:
            losses.append([name,"topology"])
        for key,w in want.items():
            if row["probes"][key]["values"][h]!=w:
                losses.append([name,key])
        if h==3:
            shared = list(losses)
        if h<4:
            continue
        e = row["extraction"][h-4]
        hubs = e["junction_pixels"]
        located = not sites and not hubs
        if sites and hubs:
            dist = np.linalg.norm(np.asarray(hubs)[:,None,:]-np.asarray(sites)[None,:,:],axis=2)
            located = (dist<=1.).any(1).all() and (dist<=1.).any(0).all()
        assert e["incidence"]==(e["terminal_pixels"]==count and not e["isolated"] and located)
        if not e["incidence"] or e["topology"]!=top:
            losses.append([name,"incidence"])
        if sites:
            link = e["link"]
            if not link["linked"]:
                losses.append([name,"link"])
            elif count==3:
                assert len(hubs)==1 and sorted(link["assignment"])==[0,1,2]
            else:
                assert len(hubs)==2
        if i==2 and not e["straddle"]:
            losses.append([name,"straddle"])
        relevant = shared+[r for r in losses if r[0]==name]
        assert e["loss"]==(relevant[0] if relevant else None)
        kept.append(not relevant)
    assert row["losses"]==losses and row["first_loss"]==(losses[0] if losses else None)
    return tuple(kept)


def prescribed(group,h):
    fork,fan,span,loop = [z["s"].graph for z in group]
    expected = [[9,12],[7.3125,7.3125],[7.3125,16.6875],[15,12]]
    if h:
        expected += [[16.6875,7.3125],[16.6875,16.6875]]
    assert fork.edges==((0,1),(0,2),(0,3),(3,4),(3,5))[:3+2*h]
    assert fan.edges==((0,1),(0,2),(0,3)) and span.edges==((0,1),)
    assert loop.edges==((0,1),(1,2),(2,3),(3,0))
    # The joint initializer fixes the overlay grid independently of signed ink.
    for i,z in enumerate(group):
        state = z["s"]
        assert state.added.is_empty and state.cut.is_empty, ("unexpected signed patch",i)
        assert state.precision==1e-9, ("overlay precision",i,state.precision)
    for g,nodes,r in ((fork,expected,1.0625),(fan,[[12,12],[12,5.8125],[16.875,15.5625],
                       [7.125,15.5625]],1.),(span,[[6.5625,12],[17.4375,12]],1.125),
                       (loop,[[12,7.875],[16.5,12],[12,16.125],[7.5,12]],1.0625)):
        assert np.array_equal(g.nodes[:,:2],nodes) and np.all(g.nodes[:,2]==r)
        if g is not loop:
            assert not g.handles.any()
    tangents = [[2.5,0],[0,2.25],[-2.5,0],[0,-2.25]]
    for k,(p,_) in enumerate(a.curves(loop)):
        assert np.array_equal(p[1]-p[0],tangents[k])
        assert np.array_equal(p[-1]-p[-2],tangents[(k+1)%4])


def confirm(groups,checks):
    left,right = [group[0] for group in groups]
    raster = [j.raster_arrays(group) for group in groups]
    for k,old in raster[0].items():
        new = raster[1][k]
        assert old[1:].tobytes()==new[1:].tobytes()
        assert old[0].tobytes()!=new[0].tobytes()
    assert all(not np.array_equal(u,v) for u,v in zip(raster[0]["ink"][0],raster[1]["ink"][0],strict=True))
    assert prior.saved([z["record"] for z in groups[0][1:]])==prior.saved([z["record"] for z in groups[1][1:]])
    assert np.array_equal(left["s"].graph.nodes,right["s"].graph.nodes[:4])
    probes = [b.support(left,right,xy,False,True) for xy in ((16.0125,9.1875),(16.0125,14.8125))]
    probes.append(b.support(left,right,"area",None,None))
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    assert checks[0]["axes"][0]["key"]!=checks[0]["axes"][1]["key"]
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for h,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for r,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or v["terminal_pixels"]-u["terminal_pixels"]!=1 or
                len(v["junction_pixels"])-len(u["junction_pixels"])!=1):
                missing.append([h//3,h%3,r])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


def untouched(groups):
    """Check fixed rivals and the edited ink independently of the intervention."""
    left,right = [group[0] for group in groups]
    old,new = [j.raster_arrays(group) for group in groups]
    for key in old:
        assert old[key][1:].tobytes()==new[key][1:].tobytes()
        assert old[key][0].tobytes()!=new[key][0].tobytes()
    assert all(not np.array_equal(x,y) for x,y in zip(old["ink"][0],new["ink"][0],strict=True))
    assert prior.saved([z["record"] for z in groups[0][1:]])==prior.saved(
           [z["record"] for z in groups[1][1:]])
    return left,right


def extension(groups,checks,site,earlier,removed,added):
    """One additional counter, preserving every old node and span in order."""
    left,right = untouched(groups)
    g,h = left["s"].graph,right["s"].graph
    assert np.array_equal(g.nodes,h.nodes[:len(g.nodes)]) and np.array_equal(g.handles,h.handles[:len(g.edges)])
    assert g.edges==h.edges[:len(g.edges)]
    old_top,new_top = (1,earlier),(1,earlier+1)
    probes = [b.support(left,right,"topology",old_top,new_top),
              b.support(left,right,site,False,True),b.support(left,right,"area",None,None)]
    confirmed = all(z["envelopes_agree"] and z["export_agrees"] and z["area_delta"]>0 for z in probes)
    confirmed &= checks[0]["regions"][0]!=checks[1]["regions"][0]
    missing = []
    for k,(x,y) in enumerate(zip(checks[0]["traces"][0],checks[1]["traces"][0],strict=True)):
        for m,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if (u["loss"] or v["loss"] or u["terminal_pixels"]-v["terminal_pixels"]!=removed or
                tuple(u["topology"])!=old_top or tuple(v["topology"])!=new_top or
                len(v["junction_pixels"])-len(u["junction_pixels"])!=added):
                missing.append([k//3,k%3,m])
    return dict(physical=probes,missing=missing,confirmed=bool(confirmed and not missing))


def inspect(g):
    return prior.inspect_guard(g,view_check=view)


def restart(out,*,program=prescribed,observe=guards,validate=inspect,edit_check=confirm,names=NAMES):
    begin = perf_counter()
    rows = index(out,names)
    groups,checks = [],[]
    rendering = 0.
    for h,name in enumerate(names):
        records = read(out/(name+".json"))
        assert [r["identity"] for r in records]==list(range(4)) and all(r["operation"]==name for r in records)
        t.reload_bytes(prior.saved(records))
        start = perf_counter()
        group = [j.w.materialize(t.f.restore(r["state"]),i,0,name) for i,r in enumerate(records)]
        assert prior.saved([z["record"] for z in group])==prior.saved(records)
        program(group,h)
        extend(group)
        arrays = j.raster_arrays(group)
        rendering += perf_counter()-start
        assert arrays["ink"].shape==(4,33,112,112)
        assert all(arrays[f"masks_{s}"].shape==(4,33,2,64,64) for s in SIZES)
        for suffix,n in (("",5),("-audit",33)):
            with np.load(out/f"{name}{suffix}-pixels.npz",allow_pickle=False) as archive:
                assert set(archive.files)==set(arrays)
                for k,data in arrays.items():
                    u,v = data[:,:n],archive[k]
                    assert u.shape==v.shape and u.dtype==v.dtype and u.tobytes()==v.tobytes()
        check = read(out/(name+"-guards.json"))
        assert json.loads(json.dumps(observe(group),default=lambda x:x.tolist(),allow_nan=False))==check
        validate(check)
        for i,z in enumerate(group):
            assert records[i]["physical"]==json.loads(json.dumps(z["record"]["physical"],default=lambda x:x.tolist()))
        groups.append(group)
        checks.append(check)
    edit = edit_check(groups,checks)
    audited = perf_counter()
    proof = d.verify(groups,out,expected_groups=len(names),within=True,phase_count=33,filename="full.npz")
    cost = read(out/"measurement.json")["work"]
    assert proof["requests"]==cost["point_requests"]==len(names)*796
    assert proof["transforms"]==cost["directed_transform_scores"]>0
    assert proof["hits"]==cost["cache_hits"]
    assert max(proof[k] for k in ("dense_error","winner_error","direction_error","selected_error"))<=1e-12
    save(out/"restart.json",dict(verified=True,rows=len(names)*len(rows),edit=edit,independent=proof,
         render_extract_seconds=rendering,guard_and_integrity_seconds=audited-begin-rendering,
         seconds=perf_counter()-begin,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def tables(out,width=2):
    keys = [[i,k,h,h] for i,k in PAIRS for h in range(width)]
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as v:
        assert f["keys"].tolist()==v["keys"].tolist()==keys
        x,y = f["values"],v["dense"]
        assert x.shape==(6*width,6535) and f["directed"].shape==(6*width,6535,2)
        compare(x,y)
        compare(x,v["winner"])
        for other in ("maxima","selected"):
            compare(f["directed"],v[other])
        ties = f["tie_counts"]
        assert ties.shape==(6*width,6535,2,2) and 1<=ties.min()<=ties.max()<=1200
        assert (ties[:,:,:,0]<=ties[:,:,:,1]).all()
        for z in (f["directed"],v["maxima"]):
            for h in range(1,width):
                compare(z[3*width::width],z[3*width+h::width])
        return tuple(np.stack([z[h::width].ravel() for h in range(width)]) for z in (x,y))


def transition(out,rows,x,y,eligible,feasible,data,m,confirmed,tag):
    risk = sum(0 in row[:2] and score<=.74 for row,score in zip(rows,y[0],strict=True))
    assert m["at_risk"]==risk and m["incident_failures"]==19605-risk
    assert m["covered"]==(y[0,19605:].max()<=.74)
    assert m["new"]==np.flatnonzero((y[0]<=.74)&(y[1]>.74)).tolist()
    assert m["repaired"]==np.flatnonzero((y[0]>.74)&(y[1]<=.74)).tolist()
    family = np.array([0 if ch=="axis" else 1 if max(p,q)<9 else 2 for _,_,ch,p,q in rows])
    assert np.bincount(family).tolist()==[6,2916,36288]
    stable,gain = not m["new"],True
    for z in (x,y):
        compare(z[0,19605:],z[1,19605:])
        def excess(u):
            return max(0.,u.max()-.74)
        stable &= all(excess(z[0,family==k])>=excess(z[1,family==k]) for k in range(3))
        gain &= excess(z[0])-excess(z[1])>1e-6
    assert m["edit_confirmed"]==confirmed and m["preserved"]==stable
    progress = bool(all(eligible) and 0<risk<19605 and m["edit_confirmed"] and stable and gain)
    replace = progress and feasible[1]
    assert m["progress"]==progress and m["replace"]==replace and m["feasible"]==feasible[1]
    assert not replace or m["covered"]
    installed = (out/("state"+tag+".json")).read_bytes()
    assert m["checkpoint"]["file"]=="state"+tag+".json"
    assert installed==data[int(replace)] and not list(out.glob("*.stage"))
    for k,v in zip(("original","trial","result"),[*data,installed],strict=True):
        assert m["checkpoint"][k]==sha256(v).hexdigest()
    assert (out/("lost"+tag+".png")).exists()==bool(m["new"])
    assert (out/("repaired"+tag+".png")).exists()==bool(m["repaired"])
    return dict(start_feasible=feasible[0],end_feasible=feasible[1],progress=progress,replace=replace)


def verify(out,*,validate=inspect,names=NAMES,conclude=None,reuse=0):
    start = perf_counter()
    n = len(names)
    rows = index(out,names)
    x,y = tables(out,n)
    result,control = read(out/"summary.json"),read(out/"control.json")
    proof = read(out/"restart.json")
    assert result["request"]==os.environ["GITHUB_SHA"] and result["restart"]==proof and proof["verified"]
    assert (out/"provenance.txt").read_text().splitlines()[:2]==[result["request"],result["source"]]
    assert result["rows"]==x.size==39210*n and result["status"]=="DIAGNOSTIC_ONLY"
    assert result.get("reused_placements",0)==read(out/"measurement.json").get("reused_placements",0)==reuse
    assert result["observation_renders"]==264*n-reuse
    assert result["raw_masks"]==result["minimized_masks"]==3*(264*n-reuse)
    eligible,feasible,data = [],[],[]
    for h,name in enumerate(names):
        g = read(out/(name+"-guards.json"))
        ok,kept = validate(g)
        arm = control["arms"][name]
        assert arm["valid"]==ok and arm["retained"]==kept and arm["misses"]==g["misses"]
        eligible.append(ok and kept)
        feasible.append(bool(ok and kept and y[h].max()<=.74))
        data.append(prior.saved(read(out/(name+".json"))))
        counts = (y[h].reshape(6,-1)>.74).sum(1)
        failed = [list(pair) for pair,n in zip(PAIRS,counts,strict=True) if n]
        assert arm["failed"]==failed and arm["uncovered"]==[p for p in failed if 0 not in p]
        assert arm["feasible"]==feasible[-1] and arm["worst"][0]==x[h].argmax()
        assert [p["flags"] for p in arm["by_pair"]]==counts.tolist()
        for key in ("filled","raw","minimized"):
            assert (out/f"{name}-audit-{key}.png").stat().st_size
    for label in ("controls","generated-axes","raw-controls","minimized-controls","witnesses",
                  *(f"pair-{i}-{k}" for i,k in PAIRS)):
        assert (out/(label+".png")).stat().st_size
    answers = {}
    single = n==2
    if not single:
        assert set(control["moves"])==set(names[1:])
    for h,name in enumerate(names[1:],1):
        tag = "" if single else "-"+name
        move = control["move"] if single else control["moves"][name]
        edit = proof["edit"] if single else proof["edit"][name]
        selected = [[z[0],z[h]] for z in (eligible,feasible,data)]
        answers[name] = transition(out,rows,x[[0,h]],y[[0,h]],*selected,move,edit["confirmed"],tag)
    expected = (answers[names[1]] if single else conclude(out,answers,proof,control,x,y))
    assert result["decision"]==expected
    save(out/"verification.json",dict(verified=True,rows=x.size,directional_maxima=x.size*2,
         confirmed_winners=x.size*2,decision=result["decision"],seconds=perf_counter()-start,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D7 verification mode")
    (restart if sys.argv[2]=="restart" else verify)(Path(sys.argv[1]))
