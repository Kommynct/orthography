"""Reconstruct D3 decisions from persisted products without importing the constructor."""
from hashlib import sha256
from itertools import combinations,product
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np


def read(path):
    return json.loads(path.read_text())


def verify_coverage(report,values,pairs,slot):
    table=values.reshape(6,-1)
    counts=(table>.74).sum(axis=1)
    fixed=[k for k,pair in enumerate(pairs) if slot not in pair]
    assert report["flags"]==counts.tolist()
    assert report["fixed_flags"]==counts[fixed].sum() and report["fixed_peak"]==table[fixed].max()
    masks=[(1<<i)|(1<<j) for (i,j),count in zip(pairs,counts,strict=True) if count]
    hits=[v for v in range(16) if all(v&m for m in masks)]
    best=min(v.bit_count() for v in hits)
    covers=[[i for i in range(4) if v&(1<<i)] for v in hits if v.bit_count()==best]
    assert report["minimum_covers"]==sorted(covers)


def verify_traces(traces,kept,phases,closed):
    assert len(traces)==4
    for i,rows in enumerate(traces):
        assert len(rows)==99
        loop=closed and i==0
        expected=True if i<2 and not loop else [1,int(loop)]
        for j,row in enumerate(rows):
            p,h=divmod(j,3)
            assert row["offset"]==phases[p] and row["size"]==(14,18,24)[h]
            assert len(row["values"])==6 and len(row["extraction"])==2
            for k,e in enumerate(row["extraction"]):
                ok=row["values"]==[expected]*6 and e["incidence"] and e["topology"]==[1,int(loop)]
                assert kept[i,p,h,k]==(ok and (i!=2 or e["link"]["linked"]))


def verify(out,cached):
    begin=perf_counter()
    d1=out.parent/"response-audit-20261220-01"
    d2=out.parent/"response-audit-20261220-02"
    d3=out.parent/"response-audit-20261220-03"
    frozen=read(d3/"failure.json")
    assert frozen==dict(status="FAILED_NO_ADMISSION",exit=21,request="6cc7426a856bb0782e841a311ef1509ae9de833a")
    assert (d3/"provenance.txt").read_text().splitlines()[:6]==[
        frozen["request"],"3035bfedae908d428365e201db293f2b01c6d586",
        "3ccbe527e5c21a6ebfd993574a4560af65481fc5","50624172306","1","github-hosted"]
    assert not (d3/"summary.json").exists() and "in trace line 231" in (d3/"error.log").read_text()
    assert read(d3/"numerical.json")["max_errors"]["64_64"]<=1e-12
    logic=read(d3/"logic.json")
    assert {k for k,v in logic["scope"].items() if v["replace"]}=={"nine","axis","crossed","fresh"}
    assert {k for k,v in logic["corners"].items() if v["replace"]}=={"11"}
    meta=read(d1/"index.json")
    pairs=list(combinations(range(4),2))
    views=["axis"]+[f"{s}/{p}" for s in (14,18,24) for p in ("raw","minimized")]
    rows=[[i,k,v,a,b] for i,k in pairs for v in views for a,b in product(range(1 if v=="axis" else 33),repeat=2)]
    assert len(rows)==39210 and rows==meta["rows"]
    family=np.array([0 if v=="axis" else 1 if max(a,b)<9 else 2 for _,_,v,a,b in rows])
    original=np.array([max(a,b)<5 for _,_,_,a,b in rows])
    prior=read(d2/"impact.json")
    assert read(d2/"verification.json")["verified"]
    if not cached:
        assert read(out/"archive-verification.json")["verified"]
        r=read(out/"summary.json")
        assert r["request"]==os.environ["GITHUB_SHA"] and r["status"]=="DIAGNOSTIC_ONLY"
        assert r["source"]==(out/"provenance.txt").read_text().splitlines()[1]
        assert r["archive_rows"]==470520 and r["fresh_rows"]==235260 and r["reused_archive"]==d3.name
        assert r["observation_renders"]==792 and r["raw_masks"]==r["minimized_masks"]==2376
        index=read(out/"index.json")
        assert all(index[k]==meta[k] for k in ("rows","phases","transforms","layer"))
    folder=d3/"archive" if cached else out
    inputs=d1 if cached else d3
    source=d1 if cached else out
    names=read(source/"index.json")["arms"]
    result=read(folder/("replay.json" if cached else "control.json"))
    assert (folder/"witnesses.png").stat().st_size>0
    assert names==list(result["arms"]) and len(result["winners"])==len(names)
    cost=result["work"]
    ref=result["independent"]
    assert cost["directed_transform_scores"]==ref["transforms"] and ref["transforms"]>0
    assert cost["point_requests"]==ref["requests"]==4*len(names)*199
    assert 0<=ref["hits"]<=ref["requests"] and min(result["primary_seconds"],ref["seconds"])>0
    n=len(names)
    assert n==(12 if cached else 6)
    keys=[[i,k,h,h] for i,k in pairs for h in range(n)]
    def ordered(arr):
        return np.stack([np.concatenate(arr[h::n]) for h in range(n)])
    with np.load(folder/"full.npz") as g,np.load(folder/"verified.npz") as v:
        assert np.array_equal(g["keys"],keys) and np.array_equal(v["keys"],keys)
        x,y,w=map(ordered,(g["values"],v["dense"],v["winner"]))
        assert x.dtype==y.dtype==w.dtype==np.float64 and x.shape==y.shape==w.shape==(n,39210)
        assert np.isfinite(x).all() and g["reverse"].dtype==bool and g["transform"].min()>=0 and g["transform"].max()<1200
        for a in (y,w):
            assert np.max(abs(x-a))<=1e-12 and np.array_equal(x>.74,a>.74)
    with np.load(inputs/"five.npz") as initial:
        values=ordered(initial["values"])
        assert np.array_equal(initial["keys"],keys)
        assert np.max(abs(values-x[:,original]))<=1e-6 and np.array_equal(values>.74,x[:,original]>.74)
    if cached:
        with np.load(d1/"full.npz") as old,np.load(d2/"disagreements.npz") as bad,np.load(d1/"verified.npz") as prev:
            previous=ordered(old["values"])
            assert np.max(abs(ordered(prev["dense"])-y))<=1e-12 and np.array_equal(previous>.74,x>.74)
            assert len(bad["dense"])==6 and set(map(tuple,np.argwhere(abs(previous-x)>1e-6)))==set(map(tuple,bad["dense"]))
        moves=meta["moves"]
        assert len(moves)==16 and len(result["centers"])==2
        assert all(z["reproduced"] and z["failed"]==[0,2,3,4,6,8] for z in result["centers"].values())
    else:
        assert names==["start","rigid","split","deform","signed","link"]
        moves=[["start",name] for name in names[1:]]
        proposal=read(d3/"proposal.json")
        with np.load(d3/"input.npz") as z:
            a=z["values"]
            assert a.shape==(6,151) and np.max(abs(a.ravel()-values[0]))<=1e-6
            assert (a>.74).sum(1).tolist()==proposal["failures"]
        assert proposal["changed"]==[0] and proposal["failures"]==[151,0,139,0,151,1]
        slot=proposal["changed"][0]
        verify_coverage(result["initial_coverage"],values[0],pairs,slot)
        fixed=np.array([slot not in (i,j) for i,j,*_ in rows])
        for z in (x,y):
            assert np.max(abs(z[:,fixed]-z[0,fixed]))<=1e-12
            assert np.all((z[:,fixed]>.74)==(z[0,fixed]>.74))
    assert len(moves)==len(result["moves"])
    payload={}
    for h,name in enumerate(names):
        arm=result["arms"][name]
        guard=read(source/(name+"-guards.json"))
        valid=guard["nine"]["passed"] and not guard["copies"] and not any(t["mismatches"] for t in guard["topology"])
        assert valid==guard["passed"]==arm["valid"] and guard["nine"]["affine"]["tested"]==6
        assert len(guard["topology"])==4 and all(z["tested"]==198 for z in guard["topology"])
        trace=read(source/(name+"-support.json")) if cached else guard
        mask=np.asarray(trace["kept"])
        assert mask.dtype==bool and mask.shape==(4,33,3,2)
        assert mask.all()==arm["retained"] and np.argwhere(~mask).tolist()==arm["misses"]
        assert arm["parts"]["full"]["flags"]==(x[h]>.74).sum()
        records=read(inputs/(name+".json"))
        assert [z["identity"] for z in records]==list(range(4))
        joint=[dict(state=z["state"],path=z["path"]) for z in records]
        payload[name]=json.dumps(joint,allow_nan=False,sort_keys=True,separators=(",",":")).encode()
        if not cached:
            assert arm["holes"]==records[slot]["quality"]["vector_topology"][1]
            verify_traces(guard["traces"],mask,meta["phases"],name in ("signed","link"))
            verify_coverage(arm["coverage"],x[h],pairs,slot)
            with np.load(out/(name+"-audit-pixels.npz")) as full,np.load(d3/(name+"-pixels.npz")) as five:
                assert set(full.files)==set(five.files)=={"ink","masks_14","masks_18","masks_24"}
                for key in full.files:
                    assert full[key].shape[:2]==(4,33) and np.array_equal(full[key][:,:5],five[key])
                if name=="start":
                    with np.load(d3/"start-audit-pixels.npz") as old:
                        assert all(np.array_equal(full[key],old[key]) for key in full.files)
            for k in range(4):
                if k!=slot:
                    assert joint[k]==json.loads(payload["start"])[k]
            for label in ("filled","raw","minimized"):
                assert (out/(name+"-audit-"+label+".png")).stat().st_size
    for a,b in moves:
        i,k=names.index(a),names.index(b)
        label=a+"-"+b if cached else b
        m=result["moves"][label]
        lost=np.flatnonzero((x[i]<=.74)&(x[k]>.74)).tolist()
        repaired=np.flatnonzero((x[i]>.74)&(x[k]<=.74)).tolist()
        assert m["new"]==lost and m["repaired"]==repaired
        if cached:
            assert lost==prior["moves"][label]["dense"]["lost"] and repaired==prior["moves"][label]["dense"]["repaired"]
        def excess(v):return max(v.max()-.74,0.)
        preserve=not lost and all(excess(z[i,family==f])>=excess(z[k,family==f]) for z in (x,y) for f in range(3))
        permitted=result["arms"][b]["valid"] and result["arms"][b]["retained"]
        feasible=permitted and not (x[k]>.74).any()
        gain=preserve and permitted and result["arms"][a]["valid"] and all(excess(z[i])-excess(z[k])>1e-6 for z in (x,y))
        assert m["preserved"]==preserve and m["feasible"]==feasible and m["progress"]==gain
        if not cached:
            assert m["would_replace"]==(gain and feasible)
        accept=not cached and b=="link" and feasible and gain and result["arms"][b]["holes"]==1 and result["arms"][a]["holes"]==0
        assert m["replace"]==accept
        cp=m["checkpoint"]
        data=(folder/(label+"-state.json")).read_bytes()
        assert data==payload[b if accept else a]
        assert all(cp[k]==sha256(v).hexdigest() for k,v in (("original",payload[a]),("trial",payload[b]),("result",data)))
    if not cached:
        assert r["construction"]==result["construction"]
        assert r["construction"]["accepted"]==result["moves"]["link"]["replace"]
        assert r["construction"]["contrast"]==(r["construction"]["accepted"] and not any(result["moves"][k]["would_replace"] for k in names[1:-1]))
        assert all((out/name).stat().st_size for name in ("GALLERY.md","controls.png","generated-axes.png",
                   "raw-controls.png","minimized-controls.png"))
        with np.load(out/"signed-audit-pixels.npz") as left,np.load(out/"link-audit-pixels.npz") as right:
            same={k:np.array_equal(left[k][slot],right[k][slot]) for k in left.files}
            assert same==r["construction"]["same_observations"]
    proof=dict(verified=True,rows=x.size,moves=len(moves),seconds=perf_counter()-begin)
    path=out/("archive-verification.json" if cached else "verification.json")
    path.write_text(json.dumps(proof)+"\n")


if __name__=="__main__":
    try:
        if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("archive","comparison"):
            raise ValueError("verification mode")
        verify(Path(sys.argv[1]),sys.argv[2]=="archive")
    except Exception as exc:
        tb=exc.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        print(f"D3b verification {type(exc).__name__} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:180]}",file=sys.stderr)
        sys.exit(22)
