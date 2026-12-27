"""D11 independent dyadic de Casteljau reference and paired veto check."""
from fractions import Fraction
from functools import partial
import json
from pathlib import Path
import resource
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np

import description_models as dm
import structural_survival as sv
import verify_collision_attribution as legacy
import verify_fork_repair as audit
import verify_hinge_repair as hinge
from response_audit import ROOT, read, save

BASE = ROOT/"response-audit-20261227-06"
D8 = ROOT/"response-audit-20261227-04"
D6 = ROOT/"response-audit-20261226-01"
D5 = ROOT/"response-audit-20261220-06"


def oracle(kind,coord,t):
    assert len(coord)=={"line":2,"quadratic":3}[kind]
    def exact(v):
        return Fraction.from_float(float(v))
    def sample(p,u):
        while len(p)>1:
            p = [x+u*(y-x) for x,y in zip(p,p[1:])]
        return round(p[0])
    params = [exact(u) for u in t]
    axes = [[exact(x) for x in axis] for axis in coord.T]
    result = np.array([[sample(axis,u) for axis in axes] for u in params],np.int64)
    assert np.array_equal(result,dm.exact_pixels(kind,coord,t))
    return result


def compare_cases(out):
    examples = read(out/"rounding.json")
    controls = {(D5.name,*x["case"]) for x in read(D6/"support.json")}
    for src,slot in ((D8,2),(BASE,0)):
        g = read(src/"start-guards.json")
        for i,p,k,m in g["misses"]:
            assert i==slot and m==1
            controls.add((src.name,"start",slot,p,(14,18,24)[k]))
    assert len(examples)==len(controls)==10 and {tuple(z["case"]) for z in examples}==controls
    for item in examples:
        archive,name,i,p,size = item["case"]
        with np.load(ROOT/archive/(name+"-audit-pixels.npz"),allow_pickle=False) as data:
            ink = data["ink"][i,p]
            raw,mini = data[f"masks_{size}"][i,p]
        old = item["legacy"]
        legacy.fitted(ink,size,old)
        assert old["raw"]==list(sv.incidence(raw))==[1,0,0,2,0]
        assert old["minimized"]==list(sv.incidence(mini)) and not old["pruning_changed"]
        controls_monotone = any(all(all(sign*y[k]>=sign*x[k] for x,y in zip(seg,seg[1:]))
                    and sign*seg[-1][k]>sign*seg[0][k] for seg in old["pieces"])
                    for k in (0,1) for sign in (1,-1))
        assert old["projection_proved"]==(controls_monotone and all(
               a[-1]==b[0] for a,b in zip(old["pieces"],old["pieces"][1:])))
        remaining = list(item["details"])
        def check_rounder(kind,c,t):
            step = remaining.pop(0)
            assert kind==step["kind"] and c.tolist()==step["controls"] and len(t)==step["count"]
            exact = oracle(kind,c,t)
            floats = dm._evaluate(kind,c,t)
            changed = [[r,k,float(t[r]).hex(),float(v).hex(),round(float(v)),int(exact[r,k])]
                       for r,row in enumerate(floats) for k,v in enumerate(row)
                       if round(float(v))!=exact[r,k]]
            assert step["changed"]==changed
            return exact
        cfg = dict(sv.CFG,skeleton_observer_sizes_px=[size],
                   simplification_blurs=[sv.CFG["simplification_blurs"][sv.SIZES.index(size)]])
        logs = []
        with patch.object(dm,"rasterize",partial(dm.rasterize,rounder=check_rounder)):
            (r,m), = sv.d.v.engine.observer_skeleton_stages(ink,cfg,model_traces=logs)
        assert not remaining and np.array_equal(r,raw) and list(sv.incidence(m))==item["exact"]
        assert np.count_nonzero(m!=mini)==item["changed_pixels"]
        assert json.loads(json.dumps(logs[0],default=lambda x:x.tolist()))==item["exact_trace"]
        if archive==BASE.name:
            with np.load(out/"start-audit-pixels.npz",allow_pickle=False) as data:
                assert np.array_equal(m,data[f"masks_{size}"][i,p,1])
    assert (out/"rounding.png").stat().st_size


def restart(out):
    compare_cases(out)
    totals = [0,0,0]
    def counted(kind,c,t):
        pixels = oracle(kind,c,t)
        totals[0] += 1
        totals[1] += len(t)
        totals[2] += int(np.count_nonzero(np.rint(dm._evaluate(kind,c,t))!=pixels))
        return pixels
    with patch.object(dm,"rasterize",partial(dm.rasterize,rounder=counted)):
        audit.restart(out,program=hinge.prescribed,observe=hinge.guards,
                      validate=hinge.inspect,edit_check=hinge.confirm)
    assert read(out/"redraw-work.json")==dict(zip(
           ("primitives","samples","changed_coordinates"),totals,strict=True))


def paired(out):
    begin = perf_counter()
    assert read(out/"summary.json")["scope"]=="EXACT_REDRAW_COUNTERFACTUAL_ONLY"
    audit.verify(out,validate=hinge.inspect)
    old = read(BASE/"verification.json")
    assert old["decision"]==dict(start_feasible=False,end_feasible=True,progress=False,replace=False)
    assert old["verified"] and old["rows"]==78420 and old["directional_maxima"]==156840
    assert old["confirmed_winners"]==156840
    assert read(BASE/"summary.json")["request"]=="1022ac02f86d50a75543c20f881bd99c867ff5ce"
    rows = audit.index(out)
    assert rows==audit.index(BASE)
    ref,new = audit.tables(BASE),audit.tables(out)
    arms = {}
    for h,name in enumerate(audit.NAMES):
        prior = read(BASE/(name+".json"))
        assert audit.prior.saved(prior)==audit.prior.saved(read(out/(name+".json")))
        assert hinge.inspect(read(BASE/(name+"-guards.json")))==(True,h==1)
        changed = set()
        suffix = name+"-audit-pixels.npz"
        with np.load(BASE/suffix,allow_pickle=False) as a,np.load(out/suffix,allow_pickle=False) as b:
            assert a["ink"].tobytes()==b["ink"].tobytes()
            for size in audit.SIZES:
                x,y = a[f"masks_{size}"],b[f"masks_{size}"]
                assert x[:,:,0].tobytes()==y[:,:,0].tobytes()
                for i,p in np.argwhere((x[:,:,1]!=y[:,:,1]).any(axis=(2,3))):
                    changed.add((int(i),f"{size}/minimized",int(p)))
        touched = np.array([(i,ch,p) in changed or (k,ch,q) in changed for i,k,ch,p,q in rows])
        for x,y in zip(ref,new,strict=True):
            legacy.compare(x[h,~touched],y[h,~touched])
        x,y = ref[0][h],new[0][h]
        assert (x>.74).sum()==(13070,0)[h]
        u,v = x>.74,y>.74
        arms[name] = dict(changed_masks=sorted(changed),affected=int(touched.sum()),
            altered=np.flatnonzero(abs(x-y)>1e-12),peak_change=float(np.max(abs(x-y))),
            lost=np.flatnonzero(~u&v),cleared=np.flatnonzero(u&~v))
    assert (BASE/"state.json").read_bytes()==audit.prior.saved(read(BASE/"start.json"))
    original = (BASE/"state.json").read_bytes()
    (out/"binding-state.json").write_bytes(original)
    assert (out/"binding-state.json").read_bytes()==original
    save(out/"paired.json",dict(original=old["decision"],exact=read(out/"verification.json")["decision"],
        arms=arms,retained_original=True,binding_repair=False,
        work=read(out/"redraw-work.json"),seconds=perf_counter()-begin,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D11 verification mode")
    out = Path(sys.argv[1])
    (restart if sys.argv[2]=="restart" else paired)(out)
