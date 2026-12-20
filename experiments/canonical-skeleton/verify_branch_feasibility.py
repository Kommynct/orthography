"""Restart from the D5 archive. Do not import the fixture or transaction decisions."""
from collections import Counter
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

import verify_joint_feasibility as audit
from branch_observations import guards
from feasibility_observations import a, b
from response_audit import read, save


def view(g,i,row):
    target = [1,int(i==3)]
    hub = i==0 and g["axes"][0]["incidence"]["terminals"]==3
    expected = ({"vertex":True,"arm":hub},{"apex":True},{"center":True},{})[i]
    assert set(row["probes"])==set(expected) and len(row["values"])==6
    for key,flag in expected.items():
        entry = row["probes"][key]
        assert entry["expected"]==flag and len(entry["values"])==6
    if i==0:
        assert row["probes"]["arm"]["point"]==[12.,8.]
        assert row["probes"]["vertex"]["point"]==[12.,11.75]
    assert len(row["extraction"])==2
    names = ["ink","filtered","normalized","threshold","raw","minimized"]
    failures = []
    for k,stage in enumerate(names):
        if row["values"][k]!=target:
            failures.append([stage,"topology"])
        for key,want in expected.items():
            if row["probes"][key]["values"][k]!=want:
                failures.append([stage,key])
    result = []
    for k,e in enumerate(row["extraction"]):
        stage = names[k+4]
        count = 3 if hub else 0 if i==3 else 2
        sites = e["junction_pixels"]
        if hub:
            located = len(sites)>0 and all(np.linalg.norm(np.asarray(p)-[12,11.75])<=1. for p in sites)
        else:
            located = not sites
        assert e["incidence"]==(e["terminal_pixels"]==count and not e["isolated"] and located)
        if not e["incidence"] or e["topology"]!=target:
            failures.append([stage,"incidence"])
        if hub:
            if e["link"]["linked"]:
                assert sorted(e["link"]["assignment"])==[0,1,2]
                assert len(e["link"]["hubs"])==1 and len(e["link"]["terminals"])==3
            else:
                failures.append([stage,"link"])
        elif i<2:
            if e["depth"] is None or e["depth"]<=0:
                failures.append([stage,"depth"])
        elif i==2 and not e["straddle"]:
            failures.append([stage,"straddle"])
        relevant = [pair for pair in failures if pair[0] in names[:4]+[stage]]
        assert e["loss"]==(relevant[0] if relevant else None)
        result.append(not relevant)
    failures.sort(key=lambda p:names.index(p[0]))
    assert row["losses"]==failures and row["first_loss"]==(failures[0] if failures else None)
    return tuple(result)


def inspect(g):
    assert g["axes"][0]["key"] in ([2,"corner"],[3,"junction"])
    assert [z["key"] for z in g["axes"][1:]]==[[2,False],[2,"segment"],[0,False]]
    return audit.inspect_guard(g,view_check=view)


def confirm(i,left,right,source,trial):
    old,new = left["s"].graph,right["s"].graph
    if i==0:
        assert old.edges==((0,1),(0,2)) and new.edges==old.edges+((0,3),)
        assert np.array_equal(old.nodes,new.nodes[:-1]) and np.array_equal(old.handles,new.handles[:-1])
        assert new.nodes[-1].tolist()==[12.,6.125,1.0625] and not new.handles.any()
        physical = b.support(left,right,(12.,8.),False,True)
    else:
        assert old.edges==new.edges and np.array_equal(old.nodes[:,[0,2]],new.nodes[:,[0,2]])
        assert not source["axes"][1]["parallel"] and trial["axes"][1]["parallel"]
        # Both controls are symmetric, so the midpoint is the unique apex.
        for state,controls in ((old,[[6.75,13],[10.25,11],[13.75,11],[17.25,13]]),
                               (new,[[6.75,15.25],[6.75,8.25],[17.25,8.25],[17.25,15.25]])):
            assert np.array_equal(next(a.curves(state))[0],controls)
        physical = b.support(left,right,"topology",(1,0),(1,0))
    changes,missing = [],[]
    for h,(x,y) in enumerate(zip(source["traces"][i],trial["traces"][i],strict=True)):
        for k,(u,v) in enumerate(zip(x["extraction"],y["extraction"],strict=True)):
            if i==0:
                valid = (x["probes"]["arm"]["values"]==[False]*6 and
                         y["probes"]["arm"]["values"]==[True]*6 and
                         u["incidence"] and v["incidence"] and v["link"]["linked"])
                delta = v["terminal_pixels"]-u["terminal_pixels"] if valid else None
            else:
                delta = None if None in (u["depth"],v["depth"]) else v["depth"]-u["depth"]
            if delta is None:
                missing.append([h//3,h%3,k])
            else:
                changes.append(delta)
    distinct = source["regions"][i]!=trial["regions"][i]
    confirmed = (distinct and physical["envelopes_agree"] and physical["export_agrees"] and
                 len(changes)==198 and min(changes)>0)
    return dict(physical=physical,distinct_regions=distinct,quantity=("terminal_count","depth")[i],difference=changes,
                missing=missing,direction_confirmed=bool(confirmed))


def verify(out):
    started = perf_counter()
    x,y = audit.tables(out)
    rows = audit.index(out)
    control = read(out/"control.json")
    extra = read(out/"breakdown.json")
    assert extra["always_failed"]==np.flatnonzero(np.min(y,axis=0)>.74).tolist()
    for h,name in enumerate(audit.ARMS):
        g = read(out/(name+"-guards.json"))
        assert g["axes"][0]["key"][0]==2+int(name[0])
        assert g["axes"][1]["parallel"]==bool(int(name[1]))
        failures,supported = Counter(),Counter()
        for r in np.flatnonzero(y[h]>.74):
            i,j,ch,p,q = rows[r]
            failures[i,j,ch] += 1
            if ch!="axis":
                size,mode = ch.split("/")
                k = [14,18,24].index(int(size))
                m = int(mode=="minimized")
                if g["kept"][i][p][k][m] and g["kept"][j][q][k][m]:
                    supported[i,j,ch] += 1
        for (i,j),entry in zip(audit.PAIRS,extra["by_pair"][name],strict=True):
            assert entry["pair"]==[i,j] and entry["axis"]==bool(failures[i,j,"axis"])
            for key,table in (("failed",failures),("with_both_supported",supported)):
                assert entry[key]==[[table[i,j,f"{s}/{m}"] for m in ("raw","minimized")] for s in (14,18,24)]
    expected = []
    for u,v in audit.MOVES:
        idx = audit.ARMS.index(u)
        changed = {k for k in range(2) if u[k]!=v[k]}
        key = u+"-"+v
        if control["moves"][key]["replace"]:
            assert all(changed.intersection(rows[r][:2]) for r in np.flatnonzero(x[idx]>.74))
            if len(changed)==1 and not read(out/(u+"-guards.json"))["misses"]:
                expected.append(key)
    assert extra["supported_single_steps"]==expected
    for h in (1,2,3):
        lost = (y[0]<=.74)&(y[h]>.74)
        if h!=3:
            lost = lost[:6535] & (y[3,:6535]<=.74)
        assert (out/f"lost-{audit.ARMS[h]}.png").exists()==bool(lost.any())
    audit.verify(out,inspect=inspect,require_direction=True)
    path = out/"verification.json"
    save(path,dict(read(path),including_breakdown_seconds=perf_counter()-started))


if __name__=="__main__":
    try:
        if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
            raise ValueError("D5 verification mode")
        out = Path(sys.argv[1])
        if sys.argv[2]=="restart":
            audit.restart(out,measure_guards=guards,inspect=inspect,confirm=confirm)
        else:
            verify(out)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"D5 verification {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:185]}",file=sys.stderr)
        sys.exit(42 if sys.argv[-1]=="restart" else 44)
