"""Matched counterfactuals on exposed binary supports. No glyph construction."""
from collections import Counter
import json
from pathlib import Path
import os
import resource
import sys
from time import perf_counter

import numpy as np

from projection_access import ABC, ROOT, TOL, condition, incidence, inv, check, read, save

SOURCE = ROOT.parent/"response-audit-20261217-13"
GROUPS = ("extent","terminal","exposure","axis","mass","ink")
FEATURES = ("branch","cycle")
ARMS = ("original","centered")


def costs(lengths,g):
    w = lengths/lengths.sum()
    mu = float(w@g)
    return w,mu,dict(original=w*(1-2*g),centered=2*w*(mu-g))


class Rows(inv.Model):
    def __init__(self):
        super().__init__()
        self.calls = []

    def guard(self,terms,flag,lo=-np.inf,hi=np.inf):
        first = len(self.rl)
        super().guard(terms,flag,lo,hi)
        self.calls.append((lo,hi,range(first,len(self.rl))))

    def families(self,ch):
        # Check invocation order and bounds in the pinned geometry builder.
        inf = np.inf
        seq = [("extent",8.,34.),("extent",1.,inf)]
        for path in ch.paths:
            if path.length<1.5:
                seq += [("terminal",0.,inf)]*2
            seq.append(("exposure",0.,inf))
        seq += [("axis",-inf,0.)]*5
        seq += [("mass",12.,75.),("ink",-inf,0.),("mass",0.,inf)]+[("ink",-inf,0.)]*4
        groups = {k:[] for k in GROUPS}
        for (key,a,b),(lo,hi,ids) in zip(seq,self.calls,strict=True):
            check((a,b)==(lo,hi),"guard order")
            groups[key].extend(ids)
        return groups


def path_condition(m,x,edges):
    used = []
    for u in sorted({v for pair in edges for v in pair}):
        es = [e for e,ends in zip(x,edges,strict=True) if u in ends]
        z = m.var()
        used.append(z)
        for e in es:
            m.row([(z,1),(e,-1)],lo=0.)
        m.row([(e,1) for e in es]+[(z,-1)],lo=0.)
        m.row([(e,1) for e in es],hi=2.)
    m.row([(z,1) for z in used]+[(e,-1) for e in x],lo=1.,hi=1.)


def direct(ch):
    # Share the pinned samples but evaluate the predicates without MILP variables.
    q = inv.physical.grid(24)
    cover = inv.cc.cover(ch,q,inv.R)
    radial = inv.sr.radial_coordinates(q,inv.a.ADV)
    length = np.array([p.length for p in ch.paths])
    edges = [p.ends for p in ch.paths]
    conflicts = [inv.cc.witness_conflicts(ch,e) for e in range(len(edges))]
    moments = []
    for p in ch.paths:
        r = inv.sr.radial_coordinates((p.points[:-1]+p.points[1:])/2,inv.a.ADV)
        penalty = np.maximum(np.linalg.norm(r,axis=1)-.55,0.)**2
        moments.append(np.average(np.column_stack((r,penalty)),axis=0,weights=np.diff(p.arc)))
    moments = np.asarray(moments)

    def validate(bits,feature):
        selected = np.flatnonzero(bits)
        links = [edges[i] for i in selected]
        graph = incidence(links)
        ok = graph["terminals"]==2 and not graph["branch"] and not graph["cycle"] if feature=="path" else graph[feature]>0
        check(graph["components"]==1 and ok,"incidence")
        L = float(length@bits)
        check(L>=1.5-TOL,"hard length")
        degree = Counter(v for edge in links for v in edge)
        bound = np.sqrt(.06)
        points = np.vstack([ch.paths[i].points for i in selected])
        r = radial[cover[:,selected].any(axis=1)]
        ink = len(r)
        arc = (length*bits)@moments
        exposure = any(all(any(bits[j] for j in bad) for bad in conflicts[i]) for i in selected)
        bad = dict(
            extent=L<8.-TOL or L>34.+TOL or np.ptp(points,axis=0).max()<7.1-TOL,
            terminal=any(length[e]<1.5 and any(degree[u]==1 for u in edges[e]) for e in selected),
            exposure=exposure,
            axis=abs(arc[:2]).max()>L*bound+TOL or arc[2]>L*inv.LIMITS["generated_peripheral"][0]+TOL,
            mass=ink<12 or ink>75 or ink<.70*2*inv.R*L-TOL,
            ink=abs(r.sum(axis=0)).max()>ink*bound+TOL or
                (np.maximum(np.linalg.norm(r,axis=1)-.55,0.)**2).sum()>ink*inv.LIMITS["peripheral"]+TOL)
        return dict(incidence=graph,length=L,ink=ink,failed=[k for k in GROUPS if bad[k]])
    return validate


def solve(m,x,A,indices,coef,check_bits,feature,flag,omit=None):
    low,high = np.asarray(m.rl,float),np.asarray(m.ru,float)
    if omit:
        low[indices[omit]] = -np.inf
        high[indices[omit]] = np.inf
    obj = np.zeros(len(m.lo))
    obj[x] = coef
    start = perf_counter()
    result = inv.milp(obj,integrality=np.asarray(m.integer),bounds=inv.Bounds(m.lo,m.hi),
                      constraints=inv.LinearConstraint(A,low,high),
                      options={"time_limit":2.,"mip_rel_gap":0.})
    mid = perf_counter()
    info = dict(status=int(result.status),seconds=mid-start)
    if result.x is None:
        info["outcome"] = "infeasible" if result.status==2 else "unknown"
        return info
    y = result.x
    z = A@y
    integer = y[np.asarray(m.integer,bool)]
    error = max(0.,(m.lo-y).max(),(y-m.hi).max(),(low-z).max(),(z-high).max(),
                abs(integer-np.rint(integer)).max())
    check(result.status in (0,1) and np.isfinite(y).all() and error<=TOL,"invalid solution")
    bits = np.rint(y[x]).astype(int)
    witness = check_bits(bits,feature)
    if not flag:
        check(not set(witness["failed"])-{omit},"retained guard violation")
    value = float(coef@bits)
    bound = getattr(result,"mip_dual_bound",None)
    lower = float(bound) if bound is not None and np.isfinite(bound) else None
    check(np.isfinite(result.fun) and abs(value-result.fun)<=TOL and
          (lower is None or lower<=value+TOL),"objective or bound mismatch")
    return dict(**info,**witness,bits=bits,outcome="witness",upper=value,lower=lower,
                error=error,check_seconds=perf_counter()-mid)


def compare(path,other):
    if other["outcome"]=="infeasible":
        return "infeasible"
    if "upper" not in path or "upper" not in other:
        return "unknown"
    if other["lower"] is not None and other["lower"]>path["upper"]+TOL:
        return "path"
    if path["lower"] is not None and path["lower"]>other["upper"]+TOL:
        return "feature"
    return "overlap"


def inspect(ch,g,base,row):
    label,flag = row["label"],row["flag"]
    edges = [p.ends for p in ch.paths]
    lengths = np.array([p.length for p in ch.paths])
    check(np.array_equal(edges,row["edges"]) and np.max(abs(lengths-row["lengths"]))<=1e-8
          and np.max(abs(g-row["gates"]))<=1e-8,"chart replay "+label)
    verify = direct(ch)
    w,mu,objectives = costs(lengths,g)
    check(abs(w@abs(base-g)-row["distance"])<1e-8,"archived objective")
    saved = {"path":verify(base,"path")}
    measured = {}
    for feature in FEATURES:
        old = row[feature]
        if "bits" in old:
            bits = np.asarray(old["bits"])
            saved[feature] = verify(bits,feature)
            delta = bits-base
            total = float(objectives["original"]@delta)
            length_term = float((1-2*mu)*(w@delta))
            contrast = float(objectives["centered"]@delta)
            check(abs(total-contrast-length_term)<1e-10 and
                  abs(total-old["distance"]+row["distance"])<1e-8,"decomposition")
            saved[feature].update(total=total,length_term=length_term,contrast=contrast)
    check(flag or all(not r["failed"] for r in saved.values()),"archived guards "+label)
    for feature in ("path",*FEATURES):
        m = Rows()
        x = np.array([m.var(integer=True) for _ in edges])
        f = m.var(integer=True)
        inv.geometry(m,x,ch,f)
        groups = m.families(ch)
        m.lo[f] = m.hi[f] = float(flag)
        if feature=="path":
            path_condition(m,x,edges)
        else:
            condition(m,x,edges,feature)
        A = m.matrix()
        answers = {arm:solve(m,x,A,groups,obj,verify,feature,flag) for arm,obj in objectives.items()}
        if feature in saved:
            known = base if feature=="path" else np.asarray(row[feature]["bits"])
            for arm,obj in objectives.items():
                bound = answers[arm].get("lower")
                check(bound is None or bound<=obj@known+TOL,"bound excludes archived support")
        if any(r["outcome"]=="infeasible" for r in answers.values()):
            check(feature not in saved and all("bits" not in r for r in answers.values()),
                  "infeasibility conflicts with witness")
        if feature!="path" and row[feature]["outcome"]=="reported_infeasible":
            check(flag==0 and all("bits" not in r for r in answers.values()),"previous infeasibility contradicted")
            for family in GROUPS:
                r = solve(m,x,A,groups,np.zeros(len(x)),verify,feature,flag,family)
                if "bits" in r:
                    check(r["failed"]==[family],"omission did not bind")
                answers[family] = r
        measured[feature] = answers
    decisions = {k:{a:compare(measured["path"][a],measured[k][a]) for a in ARMS} for k in FEATURES}
    return dict(label=label,flag=flag,mean=mu,saved=saved,measured=measured,decisions=decisions)


def run(out):
    start = perf_counter()
    records = read(SOURCE/"access.json")
    birth = read(ABC/"birth.json")
    basis = inv.Basis()
    latent = [inv.cc.chart(basis,q,n=121) for q in np.asarray(birth["birth"]["field_coefficients"])]
    charts,gates,trace = inv.allocate(latent)
    check(len(trace)==2 and all(s["accepted_relaxed"] for s in trace),"allocation")
    replay = perf_counter()-start
    rows = []
    with (out/"records.jsonl").open("w") as fp:
        for label,ch,g,bits,row in zip(inv.LABELS,charts,gates,birth["projection"]["bits"],records,strict=True):
            check(row["label"]==label,"slot order")
            result = inspect(ch,g,np.asarray(bits),row)
            fp.write(json.dumps(result,allow_nan=False,default=lambda z:z.tolist())+"\n")
            fp.flush()
            rows.append(result)
    calls = [q for r in rows for ans in r["measured"].values() for q in ans.values()]
    primary = [r for r in rows if not r["flag"]]
    excluded = [r["measured"][k] for r in primary for k in FEATURES if "extent" in r["measured"][k]]
    check(len(primary)==34 and len(excluded)==29 and len(calls)==390,"domain")
    transitions = {k:dict(Counter(r["decisions"][k]["original"]+" to "+r["decisions"][k]["centered"]
                                for r in primary)) for k in FEATURES}
    omissions = {k:dict(Counter(r[k]["outcome"] for r in excluded)) for k in GROUPS}
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
         calls=len(calls),time_limits=sum(r["status"]==1 for r in calls),transitions=transitions,
         omissions=omissions,any_rescue=sum(any("bits" in r[k] for k in GROUPS) for r in excluded),
         solver_seconds=sum(r["seconds"] for r in calls),replay_seconds=replay,
         verification_seconds=sum(r.get("check_seconds",0.) for r in calls),
         seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Attribution {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(14)
