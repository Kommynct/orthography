"""Replay all archived terminal slots against their own provisional rivals."""
from collections import Counter
import gzip
from hashlib import sha256
from itertools import combinations, product
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import mixed_control as m
from response_audit import check, read, save, VIEWS, EPS

ROOT = m.ROOT.parents[1]/"eight-identity-scaling"
COHORTS = [(233,4,m.ROOT)]+[(k,8,ROOT/f"eight-identity-scaling-20261215-0{n}") for k,n in ((234,2),(243,4))]
OP = "feedback_terminal"


def digest(record):
    return sha256(record["path"].encode()).hexdigest()


def options(parent,r,n):
    result = []
    for i in range(n):
        base = dict(operation="parent",state=parent["states"][i],path=parent["paths"][i],
                    quality=parent["geometry"][i],physical=parent["physical"][i],
                    phase_topology=parent["phase_topology"][i])
        block = [base]+[z for z in r["proposals"] if z["identity"]==i and "phase_persistence" in z]
        count = r["first_stage_option_counts"][i]
        check(len(block)==r["option_counts"][i] and all(z["operation"].startswith("feedback_")==(k>=count)
              for k,z in enumerate(block)),f"block order {i}")
        result.append(block)
    for trial in r["affine_trials"]:
        if "group" in trial:
            check(all(result[i][k]["state"]==trial["group"]["states"][i] and
                      result[i][k]["path"]==trial["group"]["paths"][i]
                      for i,k in enumerate(trial["choice"])),"trial index")
    return result


def load_table(root,step,counts,pairs):
    keys = [(i,j,u,v) for i,j in pairs for u,v in product(range(counts[i]),range(counts[j]))]
    with np.load(root/f"phase-pairs-{step}.npz",allow_pickle=False) as z:
        check(z["channels"].tolist()==VIEWS[1:] and z["phases"].tolist()==m.PHASES and
              np.array_equal(z["keys"],keys),"phase table keys")
        scores = z["scores"].astype(float)
    check(scores.shape==(len(keys),6,5,5) and np.isfinite(scores).all(),"phase scores")
    with gzip.open(root/f"pair-tables-{step}.json.gz","rt",encoding="utf8") as stream:
        data = json.load(stream)
    axis = np.full(len(keys),np.nan)
    nominal = np.empty((len(keys),6))
    robust = np.empty_like(nominal)
    counts = np.empty_like(nominal)
    for ix,(key,a,b) in enumerate(zip(keys,data["nominal"],data["robust"],strict=True)):
        check(tuple(a["key"])==key==tuple(b["key"]),"row index")
        x = {v["channel"]:v["similarity"] for v in a["rows"]}
        y = {v["channel"]:v for v in b["rows"]}
        check(len(x)==len(a["rows"]) and set(x) in (set(VIEWS),set(VIEWS[1:])) and
              len(b["rows"])==6 and set(y)==set(VIEWS[1:]) and
              all(tuple(v["pair"])==key[:2] for v in a["rows"]+b["rows"]),"channel index")
        if "axis" in x:
            axis[ix] = x["axis"]
        nominal[ix] = [x[c] for c in VIEWS[1:]]
        robust[ix] = [y[c]["similarity"] for c in VIEWS[1:]]
        counts[ix] = [y[c]["flags"] for c in VIEWS[1:]]
    m.parity(nominal,scores[:,:,0,0])
    m.parity(robust,scores.max((2,3)))
    check(np.array_equal(counts,(scores>.74).sum((2,3))),"flag counts")
    return dict(zip(keys,np.column_stack((axis,scores.reshape(len(keys),150)))))


def metrics(x,y,incident):
    old,new = x>.74,y>.74
    broken = int((new & ~old).sum())
    gain = float(x[incident].max()-y[incident].max())
    group = float(x.max()-y.max())
    return dict(incident_gain=gain,group_gain=group,broken=broken,
                repaired=int((old & ~new).sum()),left=int(new.sum()),
                peak_better=gain>EPS,protected=gain>EPS and not broken,
                group_protected=group>EPS and not broken)


def joint(base,edits,fetch):
    x = fetch(base)
    hist = Counter()
    best = None
    for n in range(1,len(edits)+1):
        for subset in combinations(edits,n):
            choice = base.copy()
            for i in subset:
                choice[i] = edits[i]
            y = fetch(choice)
            hist["nonempty"] += 1
            hist["passes"] += int((y<=.74).all())
            stats = metrics(x,y,slice(None))
            if stats["group_protected"]:
                hist["protected"] += 1
                if best is None or stats["group_gain"]>best["group_gain"]:
                    best = dict(identities=subset,**stats)
                if "minimum_width" not in hist:
                    hist["minimum_width"] = n
    return dict(counts=dict(hist),best=best)


def guidance(pairs,source,x,y,guide):
    before = {(tuple(z["pair"]),z["channel"]):z for z in source["source_worst_rows"]}
    points = []
    for row,margin in zip(guide["incident_witnesses"],guide["proposal"]["frozen_rival_clearance_gain"],strict=True):
        pair,c = tuple(row["pair"]),row["channel"]
        original = before[pair,c]
        check(all(original[k]==v for k,v in row.items()) and np.isfinite(margin),"guide identity")
        t = pairs.index(pair)
        h = VIEWS.index(c)-1
        src,dst = [r[t,1:].reshape(6,5,5)[h] for r in (x,y)]
        a,b = original["target_phase"],original["source_phase"]
        if original["target"]!=pair[0]:
            a,b = b,a
        m.parity([src.max(),src[a,b]],[row["similarity"]]*2)
        points.append(dict(pair=pair,channel=c,source_phases=[a,b],target=original["target"],
                           transform=row["transform"],clearance=margin,
                           gain=float(src.max()-dst.max()),old_row_gain=float(src[a,b]-dst[a,b])))
    return points


def reasons(z):
    v = z["physical"]
    return list(v["bad"])+list(v["legacy"] or [])+(
        [] if v["generated_axis_present"] else ["no_axis"])+(
        ["topology"] if z["phase_topology"]["mismatches"] else [])

def panel(label,n,root,previous,seen,earlier):
    groups = {}
    rows,rounds = [],[]
    pairs = list(combinations(range(n),2))
    paths = set()
    start = perf_counter()
    for step in range(5):
        r = read(root/f"round-{step}.json")
        groups.update({z["id"]:z["group"] for z in r["affine_trials"] if "group" in z})
        if not step:
            continue
        opts = options(groups[r["parent"]],r,n)
        valid = [[m.valid(z) for z in block] for block in opts]
        table = load_table(root,step,r["option_counts"],pairs)
        def fetch(choice):
            result = np.stack([table[i,j,choice[i],choice[j]] for i,j in pairs])
            check(np.isfinite(result).all(),"missing generating axis in eligible group")
            return result
        slot, = [s for s in r["feedback"] if s["operation"]==OP]
        base = slot["source_choice"]
        check(len(base)==n and all(k<r["first_stage_option_counts"][i] for i,k in enumerate(base)),
              "provisional choice")
        check(sorted(t["identity"] for t in slot["attempts"])==list(range(n)),"slot coverage")
        local = all(valid[i][k] for i,k in enumerate(base))
        edits = {}
        record = dict(round=step,choice=base,source_valid=local,stored_pairs=len(table))
        record["source_rejections"] = {i:reasons(opts[i][k]) for i,k in enumerate(base) if not valid[i][k]}
        if local:
            x = fetch(base)
            m.parity([z["similarity"] for z in slot["source_worst_rows"]],
                     [x[pairs.index(tuple(z["pair"])),1:].reshape(6,25)[VIEWS.index(z["channel"])-1].max()
                      for z in slot["source_worst_rows"]])
            record.update(failures=int((x>.74).sum()),peak=x.max())
        if label==233 and step==3:
            check((fetch([0]*4)>.74).sum()==199 and (fetch([20,14,23,0])<=.74).all() and
                  (fetch([14,14,23,10])>.74).sum()==1,"known controls")
        for attempt in slot["attempts"]:
            i = attempt["identity"]
            original = opts[i][base[i]]
            h = digest(original)
            row = dict(round=step,identity=i,source=h,prior_cohort=h in previous,
                       prior_attempt=h in seen,valid_source=local,source_index=base[i])
            rows.append(row)
            paths.add(h)
            seen.add(h)
            incident = [i in ij for ij in pairs]
            if local:
                eligible,available,first = 0,0,0
                for k,z in enumerate(opts[i]):
                    if not valid[i][k] or k==base[i]:
                        continue
                    choice = base.copy()
                    choice[i] = k
                    change = metrics(x,fetch(choice),incident)
                    eligible += 1
                    available += change["protected"]
                    first += change["protected"] and k<r["first_stage_option_counts"][i]
                row.update(valid_alternatives=eligible,opportunities=available,first_stage=first)
            if not attempt.get("measured"):
                row.update(status="unavailable" if attempt.get("unavailable") else
                           "error" if "error" in attempt else "unmeasured",attempt=attempt)
                continue
            k,z = next((k,z) for k,z in enumerate(opts[i]) if z["operation"]==OP and
                       z["number"]==attempt["proposal_number"])
            guide = z["constructive_guide"]
            check(guide["source_choice"]==base and guide["source_local_option"]==base[i]
                  and guide["source_geometry"]==original["state"],"source lineage")
            dest = digest(z)
            row.update(index=k,destination=dest,repeated_destination=dest in earlier,
                       unchanged=h==dest,local_reasons=reasons(z))
            earlier.add(dest)
            if not local or not valid[i][k]:
                row.update(status="source_invalid" if not local else "local_reject")
                continue
            edits[i] = k
            choice = base.copy()
            choice[i] = k
            y = fetch(choice)
            row.update(status="compared",**metrics(x,y,incident))
            row["guidance"] = guidance(pairs,slot,x,y,guide["feedback"])
            if label==233 and step==3 and i==2:
                check(k==23 and row["repaired"]==5,"positive incident replay")
        if local:
            record.update(joint=joint(base,edits,fetch))
        rounds.append(record)
        del table
    check(len(rows)==n*4,"complete attempts")
    previous.update(paths)
    return dict(rounds=rounds,attempts=rows,seconds=perf_counter()-start)


def summary(rows):
    def sign(x):
        return "+" if x>EPS else "-" if x< -EPS else "0"
    points = [p for z in rows for p in z.get("guidance",())]
    count = lambda key: sum(bool(z.get(key)) for z in rows)
    return dict(attempts=len(rows),status=dict(Counter(z["status"] for z in rows)),
                prior_cohort=count("prior_cohort"),prior_attempt=count("prior_attempt"),
                repeated_destination=count("repeated_destination"),unchanged=count("unchanged"),
                vetoes=dict(Counter(v for z in rows for v in z.get("local_reasons",()))),
                attainable=count("opportunities"),first_stage=count("first_stage"),
                peak_better=count("peak_better"),protected=count("protected"),
                group_protected=count("group_protected"),breaks_a_row=count("broken"),
                guide_counts=dict(Counter(sign(p["clearance"])+sign(p["gain"]) for p in points)))


def run(out):
    start = perf_counter()
    result = {}
    previous,seen,destinations = set(),set(),set()
    for label,n,root in COHORTS:
        data = panel(label,n,root,previous,seen,destinations)
        save(out/f"attempts-{label}.json",data)
        attempts = data["attempts"]
        result[label] = dict(all=summary(attempts),new_sources=summary([z for z in attempts
                              if not z["prior_cohort"] and not z["prior_attempt"]]),
                             joint=[v.get("joint",{}).get("counts") for v in data["rounds"]],
                             seconds=data["seconds"])
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        cohorts=result,renders=0,extractions=0,transform_scores=0,
        seconds=perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        where = " ".join(f"{k}={tb.tb_frame.f_locals[k]}" for k in ("label","step","i") if k in tb.tb_frame.f_locals)
        print(f"Coverage {where} {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(6)
