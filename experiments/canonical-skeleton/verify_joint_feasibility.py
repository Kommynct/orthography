"""Independent D4 restart and decision audit. Never import the fixture or proposer."""
from hashlib import sha256
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from feasibility_observations import d, extend, guards, j, t
from response_audit import read, save

ARMS = ["00","10","01","11"]
PAIRS = list(combinations(range(4),2))
MOVES = [("00","10"),("00","01"),("10","11"),("01","11"),("00","11")]


def index(out):
    idx = read(out/"index.json")
    views = ["axis"]+[f"{s}/{v}" for s in (14,18,24) for v in ("raw","minimized")]
    rows = [[i,k,ch,u,v] for i,k in PAIRS for ch in views
            for u,v in product(range(1 if ch=="axis" else 33),repeat=2)]
    assert idx["arms"]==ARMS and list(map(tuple,idx["moves"]))==MOVES
    assert rows==idx["rows"] and len(rows)==39210
    prior = read(Path(__file__).parent/"results/joint-response/response-audit-20261220-04/index.json")
    assert all(idx[k]==prior[k] for k in ("rows","phases","transforms","layer"))
    assert np.array_equal(idx["transforms"],d.GRID) and np.array_equal(idx["phases"],t.PHASES)
    return rows


def saved(records):
    data = [dict(state=z["state"],path=z["path"]) for z in records]
    return json.dumps(data,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def inspect_guard(g,*,view_check=None,holes=(0,0,0,1)):
    assert len(holes)==4
    yes = True
    assert len(g["nine"]["local"])==len(g["topology"])==len(g["axes"])==len(g["regions"])==4
    for i,(z,top,export) in enumerate(zip(g["nine"]["local"],g["topology"],g["export"],strict=True)):
        physical = z["physical"]
        assert z["topology"]["tested"]==54 and top["tested"]==198
        passes = (physical["generated_axis_present"] and physical["legacy"]==[]
                  and physical["bad"]==[] and z["topology"]["mismatches"]==0)
        assert z["passed"]==passes
        yes &= passes and top["mismatches"]==0 and export["fine_topology"]==export["topology"]==[1,holes[i]]
    affine = g["nine"]["affine"]
    assert affine["tested"]==affine["expected"]==len(affine["pairs"])==6
    assert sorted(tuple(z["pair"]) for z in affine["pairs"])==PAIRS
    for z in affine["pairs"]:
        assert set(z["witnesses"])=={"a_to_b","b_to_a"}
        r = [w["residual"] for w in z["witnesses"].values()]
        assert min(r)==z["residual"] and 0<=min(r)<=max(r)<=1
        assert z["exact_control_tolerance_flag"]==(min(r)<=2e-6)
        yes &= min(r)>2e-6
    unresolved = [[i,k] for i,k in PAIRS if g["axes"][i]["key"]==g["axes"][k]["key"]
                  or g["regions"][i]==g["regions"][k]]
    unresolved.extend([i,"axis"] for i,ax in enumerate(g["axes"]) if ax.get("uncertified"))
    assert g["unresolved"]==unresolved
    yes = yes and not (unresolved or g["copies"] or g["nine"]["exact_PL_copies"])
    assert yes==g["passed"]
    mask = np.asarray(g["kept"])
    assert mask.dtype==bool and mask.shape==(4,33,3,2) and len(g["traces"])==4
    for i,seq in enumerate(g["traces"]):
        assert len(seq)==99
        for h,row in enumerate(seq):
            p,k = divmod(h,3)
            assert row["size"]==(14,18,24)[k] and tuple(row["offset"])==t.PHASES[p]
            top = [1,holes[i]]
            if view_check is not None:
                assert tuple(mask[i,p,k])==view_check(g,i,row)
                continue
            ok = row["values"]==[top]*6 and (i>=2 or row["apex"]==[True]*6)
            assert len(row["extraction"])==2
            for u,e in enumerate(row["extraction"]):
                valid = ok and e["incidence"] and e["topology"]==top
                if i==2:
                    valid = valid and e["link"]["linked"]
                if i<2:
                    valid = valid and e["depth"] is not None and e["depth"]>0
                assert mask[i,p,k,u]==valid
    assert np.argwhere(~mask).tolist()==g["misses"]
    return yes,bool(mask.all())


def rebuild(out,name,measure_guards):
    """Independent uncached render, extraction, physical audit and bit checks."""
    records = read(out/(name+".json"))
    assert [r["identity"] for r in records]==list(range(4)) and all(r["operation"]==name for r in records)
    t.reload_bytes(saved(records))
    before = perf_counter()
    group = [j.w.materialize(t.f.restore(z["state"]),i,0,name) for i,z in enumerate(records)]
    assert saved([z["record"] for z in group])==saved(records)
    extend(group)
    arrays = j.raster_arrays(group)
    rendering = perf_counter()-before
    for suffix,n in (("",5),("-audit",33)):
        with np.load(out/(name+suffix+"-pixels.npz"),allow_pickle=False) as old:
            assert set(old.files)==set(arrays)=={"ink","masks_14","masks_18","masks_24"}
            assert all(np.array_equal(v[:,:n],old[k]) for k,v in arrays.items())
    assert arrays["ink"].shape==(4,33,112,112)
    for k in (14,18,24):
        assert arrays[f"masks_{k}"].shape==(4,33,2,64,64)
    archive = read(out/(name+"-guards.json"))
    new = measure_guards(group)
    assert json.loads(json.dumps(new,allow_nan=False,default=lambda v:v.tolist()))==archive
    return records,group,archive,rendering


def replay_arms(out,measure_guards,parallel):
    if not parallel:
        return {name:rebuild(out,name,measure_guards) for name in ARMS}
    # Same two CPU lanes as the dense reduction. No state or score cache
    # shared with primary measurement or between independently rebuilt arms.
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    env = {k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")}
    try:
        os.environ.update({k:"1" for k in env})
        with ProcessPoolExecutor(max_workers=2,mp_context=mp.get_context("spawn")) as pool:
            jobs = {name:pool.submit(rebuild,out,name,measure_guards) for name in ARMS}
            return {k:v.result() for k,v in jobs.items()}
    finally:
        for k,v in env.items():
            if v is None:
                os.environ.pop(k,None)
            else:
                os.environ[k] = v


def restart(out,*,measure_guards=guards,inspect=inspect_guard,confirm=None,parallel=False):
    start = perf_counter()
    rows = index(out)
    full,unique,edits = [],{},{}
    rendering = 0.
    materialized = replay_arms(out,measure_guards,parallel)
    for name in ARMS:
        records,group,archive,seconds = materialized[name]
        rendering += seconds
        arrays = j.raster_arrays(group)
        inspect(archive)
        for i,z in enumerate(group):
            physical = json.dumps(z["record"]["physical"],default=lambda v:v.tolist())
            assert json.loads(physical)==records[i]["physical"]
            key = (i,name[i] if i<2 else "-")
            signature = (saved([records[i]]),[sha256(v[i].tobytes()).hexdigest() for v in arrays.values()])
            assert unique.setdefault(key,signature)==signature
        full.append(group)
    assert len(unique)==6
    for i,name in enumerate(("10","01")):
        a,b = [read(out/(arm+"-guards.json")) for arm in ("00",name)]
        assert unique[i,"0"][0]!=unique[i,"1"][0]
        assert all(x!=y for x,y in zip(unique[i,"0"][1],unique[i,"1"][1],strict=True))
        u,v = full[0][i],full[i+1][i]
        delta = u["d"]["region"].symmetric_difference(v["d"]["region"]).area
        assert delta>0 and all(not np.array_equal(x["ink"],y["ink"])
                               for x,y in zip(u["phases"],v["phases"],strict=True))
        if confirm is not None:
            edits[name] = dict(area_delta=delta,**confirm(i,u,v,a,b))
            continue
        assert a["axes"][i]["parallel"]==bool(i) and b["axes"][i]["parallel"]!=bool(i)
        g,h = u["s"].graph,v["s"].graph
        assert g.edges==h.edges and np.array_equal(g.nodes[:,2],h.nodes[:,2])
        shifts,missing = [],[]
        for p,(x,y) in enumerate(zip(a["traces"][i],b["traces"][i],strict=True)):
            for k,(left,right) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
                l,r = left["depth"],right["depth"]
                if l is None or r is None:
                    missing.append([p//3,p%3,k])
                else:
                    shifts.append((r-l)*(1-2*i))
        edits[name] = dict(area_delta=delta,depth_gain=shifts,missing=missing,
                           direction_confirmed=len(shifts)==198 and min(shifts)>0)
    audited = perf_counter()
    proof = d.verify(full,out,expected_groups=4,within=True,phase_count=33,filename="full.npz")
    work = read(out/"measurement.json")["work"]
    assert proof["requests"]==work["point_requests"]==3184
    assert proof["transforms"]==work["directed_transform_scores"]>0
    assert proof["hits"]==work["cache_hits"]
    assert max(proof["dense_error"],proof["winner_error"])<=1e-12
    save(out/"restart.json",dict(verified=True,rows=len(rows)*4,edits=edits,independent=proof,
         replay_wall_seconds=audited-start,parallel=parallel,
         **(dict(render_extract_seconds_sum=rendering,
                 child_peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
            if parallel else dict(render_extract_seconds=rendering,
                                  guard_and_integrity_seconds=audited-start-rendering)),
         seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def tables(out):
    keys = [[i,k,h,h] for i,k in PAIRS for h in range(4)]
    def order(a):
        assert a.shape==(24,6535) and a.dtype==np.float64 and np.isfinite(a).all()
        return a.reshape(6,4,6535).transpose(1,0,2).reshape(4,-1)
    with np.load(out/"full.npz",allow_pickle=False) as f,np.load(out/"verified.npz",allow_pickle=False) as v:
        assert np.array_equal(f["keys"],keys) and np.array_equal(v["keys"],keys)
        x,y,w = map(order,(f["values"],v["dense"],v["winner"]))
        tr,rev = f["transform"],f["reverse"]
        assert tr.shape==rev.shape==(24,6535) and rev.dtype==bool
        assert tr.dtype.kind in "iu" and 0<=tr.min() and tr.max()<1200
        for ref in (y,w):
            assert abs(x-ref).max()<=1e-12 and np.array_equal(x>.74,ref>.74)
    return x,y


def verify(out,*,inspect=inspect_guard,require_direction=False,protect_source=False,reuse=0):
    start = perf_counter()
    rows = index(out)
    x,y = tables(out)
    control = read(out/"control.json")
    result = read(out/"summary.json")
    proof = read(out/"restart.json")
    assert proof["verified"] and result["restart"]==proof and result["status"]=="DIAGNOSTIC_ONLY"
    assert result["request"]==os.environ["GITHUB_SHA"] and result["rows"]==x.size==156840
    assert (out/"provenance.txt").read_text().splitlines()[:2]==[result["request"],result["source"]]
    assert read(out/"measurement.json").get("reused_placements",0)==reuse
    assert reuse in (0,10*28,12*33,14*33) and result["observation_renders"]==1056-reuse
    assert result["raw_masks"]==result["minimized_masks"]==3*(1056-reuse)
    family = np.array([0 if c=="axis" else 1 if max(p,q)<9 else 2 for _,_,c,p,q in rows])
    allowed,retained,feasible,payload = {},{},{},{}
    for h,name in enumerate(ARMS):
        allowed[name],retained[name] = inspect(read(out/(name+"-guards.json")))
        payload[name] = saved(read(out/(name+".json")))
        arm = control["arms"][name]
        assert arm["valid"]==allowed[name] and arm["retained"]==retained[name]
        counts = (x[h].reshape(6,6535)>.74).sum(1)
        uncovered = [list(pair) for pair,n in zip(PAIRS,counts,strict=True) if n and min(pair)>=2]
        assert arm["coverage"]["flags"]==counts.tolist() and arm["coverage"]["uncovered"]==uncovered
        assert arm["coverage"]["cover"]==(not uncovered) and arm["worst"]==x[h].argmax()
        feasible[name] = bool(allowed[name] and retained[name] and not counts.any())
        assert arm["feasible"]==feasible[name]
        assert bool(arm["obstructions"])!=feasible[name]
        for label in ("filled","raw","minimized"):
            assert (out/f"{name}-audit-{label}.png").stat().st_size
    progress,replace = {},{}
    assert len(control["moves"])==5
    for a,b in MOVES:
        i,k = ARMS.index(a),ARMS.index(b)
        m = control["moves"][a+"-"+b]
        change = {s for s in (0,1) if a[s]!=b[s]}
        fixed = np.array([p not in change and q not in change for p,q,*_ in rows])
        lost = np.flatnonzero((x[i]<=.74)&(x[k]>.74)).tolist()
        won = np.flatnonzero((x[i]>.74)&(x[k]<=.74)).tolist()
        assert m["new"]==lost and m["repaired"]==won
        assert m["at_risk"]==((x[i]<=.74)&~fixed).sum()
        def excess(z):
            return np.maximum(z-.74,0.).max()
        stable = not lost
        improves = True
        for z in (x,y):
            assert abs(z[i,fixed]-z[k,fixed]).max()<=1e-12
            assert np.array_equal(z[i,fixed]>.74,z[k,fixed]>.74)
            stable &= all(excess(z[i,family==f])>=excess(z[k,family==f]) for f in range(3))
            improves &= excess(z[i])-excess(z[k])>1e-6
        if require_direction:
            verified = all(proof["edits"][key]["direction_confirmed"]
                           for slot,key in enumerate(("10","01")) if a[slot]!=b[slot])
            assert m["edits_verified"]==verified
            improves &= verified
        if protect_source:
            improves &= retained[a] and 0<m["at_risk"]<int((~fixed).sum())
            assert m["incident_failures"]==int((~fixed).sum())-m["at_risk"]
        progress[a,b] = bool(allowed[a] and allowed[b] and retained[b] and stable and improves)
        replace[a,b] = progress[a,b] and feasible[b]
        assert m["preserved"]==stable and m["progress"]==progress[a,b]
        assert m["feasible"]==feasible[b] and m["replace"]==replace[a,b]
        data = (out/f"{a}-{b}-state.json").read_bytes()
        assert data==payload[b if replace[a,b] else a]
        for label,value in (("original",payload[a]),("trial",payload[b]),("result",data)):
            assert m["checkpoint"][label]==sha256(value).hexdigest()
    bits = x[:,:6535]>.74
    hist = [0]*16
    barriers = [[],[]]
    for h,pattern in enumerate(bits.T):
        code = int("".join(str(int(v)) for v in pattern),2)
        hist[code] += 1
        if not pattern[0] and not pattern[3]:
            for s in (0,1):
                if pattern[s+1]:
                    barriers[s].append(h)
    interaction = control["interaction"]
    assert interaction["patterns"]==hist and interaction["barriers"]==barriers
    assert interaction["common"]==sorted(set(barriers[0])&set(barriers[1]))
    outcome = result["decision"]
    assert control["decision"]==outcome
    middle = ("10","01")
    routes = {m:progress["00",m] and replace[m,"11"] for m in middle}
    clean = all(allowed[n] and retained[n] for n in ARMS)
    final = [n for n in ARMS if feasible[n]]
    direct = replace["00","11"]
    assert not direct or control["arms"]["00"]["coverage"]["cover"]
    unresolved = any(v["unresolved"] for v in control["arms"].values())
    exclusive = direct and final==["11"] and not any(routes.values()) and not unresolved
    assert outcome["direct"]==direct and outcome["routes"]==routes and outcome["feasible"]==final
    assert outcome["singles"]==[n for n in middle if replace["00",n]]
    assert outcome["all_guards_and_support"]==clean and outcome["joint_only_under_rule"]==exclusive
    coupled = exclusive and clean and all(barriers) and all(z["direction_confirmed"] for z in proof["edits"].values())
    choices = [(unresolved,"unresolved_equivalence"),(feasible["00"],"feasible_start"),
               (not final,"no_feasible_corner"),(outcome["singles"],"single_repair"),
               (not direct,"endpoint_without_direct_repair"),(any(routes.values()),"sequential_repair"),
               (coupled,"coupled_pass_conflict"),(True,"direct_without_coupling_proof")]
    assert outcome["outcome"]==next(label for active,label in choices if active)
    for label in ("controls","generated-axes","raw-controls","minimized-controls","witnesses",
                  *(f"pair-{i}-{k}" for i,k in PAIRS)):
        assert (out/(label+".png")).stat().st_size
    assert not list(out.glob("*.stage"))
    save(out/"verification.json",dict(verified=True,rows=x.size,moves=len(MOVES),seconds=perf_counter()-start,
                                       peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
            raise ValueError("verification mode")
        (restart if sys.argv[2]=="restart" else verify)(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D4 verification {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:185]}",file=sys.stderr)
        sys.exit(32 if sys.argv[-1]=="restart" else 34)
