"""Independent reconstruction of starts, row indexing, search choices and transactions."""
from hashlib import sha256
from itertools import combinations,product
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import d,q,t
from response_audit import read,save
from verify_joint_feasibility import saved
from verify_transform_transfer import panel

ARMS = ["A","B","C","P","H"]
PAIRS = list(combinations(range(4),2))
IDENTITY = [0,1,2,3]
ORDER = [2,0,3,1]


def encode(x):
    return json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def initial(root):
    spec = read(root/"starts.json")
    assert set(spec)=={"entropy","requests"}
    streams = [spec["entropy"][i:i+32] for i in range(0,128,32)]
    assert len(bytes.fromhex(spec["entropy"]))==64 and len(set(streams))==4
    assert list(spec["requests"])==ARMS
    index = read(root/"index.json")
    assert index["arms"]==ARMS
    views = ["axis"]+[f"{s}/{kind}" for s in (14,18,24) for kind in ("raw","minimized")]
    rows = [[i,j,c,x,y] for i,j in PAIRS for c in views for x,y in
            product(range(33 if c!="axis" else 1),repeat=2)]
    assert rows==index["rows"] and len(rows)==39210 and index["layers"]==t.LAYER.tolist()
    assert np.array_equal(index["phases"],t.PHASES) and np.array_equal(index["transforms"],d.GRID)
    assert len(set(t.PHASES))==33 and len(d.GRID)==1200
    request = read(Path(__file__).parent/"response-audit-request.json")
    assert index["source"]==request["source_commit"] and index["request"]==os.environ["GITHUB_SHA"]
    assert index["run"]==os.environ["GITHUB_RUN_ID"]
    panel(read(root/"transfer.json"))
    manifest = read(root/"sealed.json")
    assert len(manifest)==44
    for name,digest in manifest.items():
        assert sha256((root/name).read_bytes()).hexdigest()==digest
    for k,arm in enumerate(ARMS):
        expected = dict(method="linear" if arm=="H" else "poll",basis=streams[2 if k==1 else 0],
                     initial=streams[3 if k in (1,2) else 1],order=ORDER if arm=="P" else IDENTITY)
        assert spec["requests"][arm]==expected
        if arm!="H":
            assert arm+"/search/choices.png" in manifest
        for part in ("receipt.json","response.json","pixels.npz","GALLERY.md","controls.png",
                     "generated-axes.png","raw-controls.png","minimized-controls.png"):
            assert arm+"/search/"+part in manifest
    return spec["requests"],rows


def table(journal):
    store = journal["table"]
    assert len(store["records"])==store["units"]<=1295
    assert store["directed_scores"]==2400*store["units"]
    assert journal["cost"]==sum(x["phases"] for x in journal["items"])<=36
    keys = set()
    values = {}
    for r in store["records"]:
        u,v = tuple(r["left"]),tuple(r["right"])
        assert u[1]==v[1] and u[0]!=v[0] and (u,v) not in values
        for key in (u,v):
            tag,c,h = key
            assert 0<=tag<len(journal["items"]) and 0<=c<7
            assert 0<=h<(journal["items"][tag]["phases"] if c else 1)
            keys.add(key)
        assert len(r["maxima"])==len(r["transforms"])==len(r["ties"])==2
        assert all(0<=n<1200 for n in r["transforms"])
        assert all(1<=a<=b<=1200 for a,b in r["ties"])
        assert all(0<=v<=1+1e-12 for v in r["maxima"])
        values[u,v] = values[v,u] = max(r["maxima"])
    assert len(keys)*1200==store["transformed_clouds"]
    def scores(tags,full=False):
        widths = [journal["items"][k]["phases"] if full else 1 for k in tags]
        return np.array([values[(tags[i],c,h),(tags[j],c,g)] for i,j in PAIRS
            for c in range(7) for h,g in product(range(widths[i] if c else 1),range(widths[j] if c else 1))])
    return scores


def coupling(options,curves):
    """A lower bound from each measured edge and the joint minimum over the same choices."""
    local = [not any(x["local"]) for x in options]
    peaks = np.asarray(curves)
    assert peaks.shape==(len(local),6)
    assert np.array_equal(peaks.max(1),[x["peak"] for x in options])
    def domain(v):
        if not len(v):
            return None
        possible = v.min(0)
        whole = v.max(1).min()
        return dict(choices=len(v),edge_minima=possible,joint=whole,
                    conflict_only=bool(possible.max()<=.74<whole),
                    impossible_edges=np.flatnonzero(possible>.74))
    return dict(all=domain(peaks),screened=domain(peaks[local]))


def inspect_competition(reply,folder,scores):
    log = reply["journal"]
    items = log["items"]
    priority = reply["activation"]["coefficients"]
    assert len(items)==20 and log["cost"]==35 and len(log["events"])==5
    assert all(not any(name in path for name in ("opportunity_observations",
               "feasibility_observations","branch_observations","collective_audit",
               "placement_transfer")) for path in reply["imports"])
    for k,z in enumerate(items):
        record,r = z["export"],z["local"]
        assert record["number"]==k and record["identity"]==k%4
        assert record["physical"]["bad"]+record["physical"]["legacy"]==r["bad"]
        assert record["state"]["graph"]==r["axis"]
        assert z["phases"] in (1,2) and z["phases"]==len(r["margins"])
        assert r["score"]==[len(r[key]) for key in ("bad","unresolved","missing")]
        assert r["key"] is not None or r["unresolved"]
        losses = set()
        for h,j,reasons in r["losses"]:
            assert 0<=h<z["phases"] and 0<=j<3 and reasons
            for stage,_ in reasons:
                for c,name in enumerate(("raw","minimized")):
                    if stage==name or stage in ("ink","filtered","normalized","threshold"):
                        losses.add((h,j,c))
        assert losses==set(map(tuple,r["missing"]))

    def row(tags,support=False,full=False):
        data = [items[k]["local"] for k in tags]
        defects = [len(x["bad"])+len(x["unresolved"])+
                   sum(bool(support or h==0) for h,j,c in x["missing"]) for x in data]
        same = sum(x["key"]==y["key"] for x,y in combinations(data,2))
        margins = [min(x["margins"]) if support else x["margins"][0] for x in data]
        m = min(margins)
        v = scores(tags,full)
        peak = v.max()
        over = np.maximum(0.,v-.74)
        radial = max(items[k]["export"]["physical"]["radial"] for k in tags)
        key = [max(defects),sum(defects),same,max(over),math.fsum(over),
               max((peak-.74)/.74,-m),peak,-m,radial,math.fsum(v)]
        tie = sorted((priority[i],k//4) for i,k in enumerate(tags))
        return dict(tags=tags,key=key,peak=peak,flags=int((v>.74).sum()),margin=m,
                    local=defects+[same],tie=tie,edges=v.reshape(6,-1).max(1))

    def rank(v):
        return v["key"],v["tie"]

    def detail(v):
        return {k:x for k,x in v.items() if k!="tie"}

    def report(records):
        possible = [v for v in records if v["peak"]<=.74]
        clean = [v for v in possible if not any(v["local"])]
        return dict(best=detail(min(records,key=rank)),clear=len(possible),supported=len(clean),
                    bounds=coupling(records,[v["edges"] for v in records]))

    def step(event,old,best):
        assert event["start"]==list(old) and event["selected"]==list(best["tags"])
        assert event["key"]==best["key"]
        before,after = scores(old)>.74,scores(best["tags"])>.74
        assert event["new"]==np.flatnonzero(after&~before).tolist()
        assert event["repaired"]==np.flatnonzero(before&~after).tolist()
        return best["tags"]

    groups = list(product(*(range(i,20,4) for i in IDENTITY)))
    ratings = {k:row(k) for k in groups}
    current = greedy = tuple(IDENTITY)
    trace = []
    for h,event in enumerate(log["events"][:4],1):
        tags = list(range(4*h,4*h+4))
        assert event["trial"]==tags and event["greedy_from"]==list(greedy)
        entries = [v for k,v in ratings.items() if max(k)<4*(h+1)]
        assert event["choices"]==len(entries)==(h+1)**4
        short = [v for v in entries if all(k in (greedy[i],tags[i]) for i,k in enumerate(v["tags"]))]
        assert len(short)==16
        first,second = min(entries,key=rank),min(short,key=rank)
        current = step(event,current,first)
        greedy = second["tags"]
        assert list(greedy)==event["greedy"] and second["key"]==event["greedy_key"]
        trace.append(dict(wave=h,all=report(entries),retained_one=report(short),
                     new=len(event["new"]),repaired=len(event["repaired"])))
    final = log["events"][-1]
    ordered = sorted(ratings.values(),key=rank)
    shifted = list(dict.fromkeys(v["tags"][p] for v in ordered
                          for p in sorted(IDENTITY,key=priority.__getitem__)))[:15]
    assert final["shifted"]==shifted and sorted(shifted)==[k for k,z in enumerate(items) if z["phases"]==2]
    domain = [k for k in groups if set(k).issubset(shifted)]
    candidates = sorted([row(k,True) for k in domain],key=rank)
    assert final["available"]==len(candidates) and final["after_support"]==list(candidates[0]["tags"])
    edges = set()
    choices = []
    for candidate in candidates:
        tags = candidate["tags"]
        extra = set(combinations(tags,2))-edges
        if len(edges)+len(extra)<=13:
            edges |= extra
            choices.append(list(tags))
    assert len(choices)>=2 and choices==final["tested"]
    assert log["table"]["units"]==1050+18*len(edges)
    results = [row(k,True,True) for k in choices]
    win = min(results,key=rank)
    current = step(final,current,win)
    assert reply["result"]["final"]==list(current)
    assert np.array_equal(reply["result"]["measured"],scores(current,True))
    assert [items[k]["export"]["state"] for k in current]==reply["final"]
    guards = read(folder/(folder.name+"-guards.json"))
    for i,k in enumerate(current):
        info = items[k]["local"]
        assert info["key"]==guards["axes"][i]["key"]
        absent = np.argwhere(~np.array(guards["kept"][i][0]))
        assert absent.tolist()==[[j,c] for h,j,c in info["missing"] if not h]
    nominal = np.stack([scores(k) for k in groups])
    assert nominal.shape==(625,42)
    origin = scores(IDENTITY)>.74
    np.savez_compressed(folder/"crossings.npz",tags=np.asarray(groups),values=nominal,
         defects=np.stack([v["local"] for v in ratings.values()]),
         ranking=np.stack([v["key"] for v in ratings.values()]),
         new=(nominal>.74)&~origin,repaired=(nominal<=.74)&origin,
         finalists=np.asarray(choices),crossed=np.stack([scores(k,True) for k in choices]))
    modes = {str(k):report([v for tags,v in ratings.items() if k not in [u//4 for u in tags]])
             for k in range(5)}
    metrics = dict(waves=trace,omit=modes,extended_before=report([ratings[k] for k in domain]),
                   extended_after=report(candidates),finalists=[detail(v) for v in results],
                   decision=report(results),extra_edges=len(edges))
    return metrics,scores(current)


def inspect_trace(arm,folder,request):
    search = folder/"search"
    receipt = read(search/"receipt.json")
    reply = read(search/"response.json")
    assert receipt["exact"] and reply["input"]==request
    for side in ("first","second"):
        r = receipt[side]
        assert r["input_sha256"]==sha256(encode(request)).hexdigest()
        assert r["response_sha256"]==sha256(encode(reply)).hexdigest()
        assert 0<r["seconds"]<=45
    assert reply["denied"]==["checkout","directory","process","socket"]
    assert all("results/" not in s and (s.endswith((".py",".pyc")) or
            s=="experiments/canonical-skeleton/config.json") for s in reply["imports"])
    assert encode(reply["empty"])==t.f.wire([q.serial(s) for s in q.joint_empty()]).encode()
    a = reply["activation"]
    theta = np.array(a["coefficients"])
    gram = theta@theta.T
    assert a["rank"]==np.linalg.matrix_rank(theta)==3 and np.linalg.norm(theta.sum(0))<1e-12
    assert theta.shape==(4,3) and np.max(abs(gram-a["gram"]))<1e-12
    assert np.allclose(gram,(np.eye(4)-.25)*np.trace(gram)/3,rtol=0,atol=1e-12)
    log = reply["journal"]
    items = log["items"]
    assert all(z["export"]["state"]["graph"]["edges"] for z in items)
    assert all(len(z["export"]["state"]["graph"]["edges"])==4 for z in items[:4])
    assert log["frames"][0]==["collective",IDENTITY,0]
    scores = table(log)
    baseline = scores(IDENTITY)
    trace = []
    if arm=="H":
        assert not log["events"] and log["cost"]==len(items)==36 and log["table"]["units"]==1050
        r = reply["result"]
        assert np.array_equal(baseline,r["start"]) and r["selected"]=="joint"
        assert np.max(abs(baseline+np.array(r["finite"])@r["solutions"]["joint"]-r["predicted"]))<=1e-12
        # The score record contains all 16 central secants and the diagonal interactions.
        finite = np.zeros((42,16))
        for k in range(4):
            single = []
            for step in range(8):
                tags = IDENTITY.copy()
                tags[k] = 4+4*step+k
                single.append(scores(tags))
            finite[:,4*k:4*k+4] = (np.array(single[::2])-np.array(single[1::2])).T/2
        assert np.array_equal(finite,r["finite"]) and np.linalg.matrix_rank(finite)==r["rank"]
        assert np.flatnonzero(~finite.any(axis=0)).tolist()==r["flat"]
        estimate = np.asarray(r["predicted"])
        assert np.max(np.abs(r["solutions"]["joint"]))<=1+1e-8
        assert np.all(estimate[baseline<=.74]<=.74+1e-8)
        trace = dict(rank=r["rank"],flat=r["flat"],nonadditive=np.max(abs(np.array(r["diagonal_mixed"]))))
    else:
        trace,estimate = inspect_competition(reply,folder,scores)
    return reply,dict(renders=log["cost"],units=log["table"]["units"],seconds=receipt["first"]["seconds"],
             replay=receipt["second"]["seconds"],initial=baseline,trace=trace,nominal_estimate=estimate)


def align(values,order):
    """Express directional scores or choices in the pre-permutation labeling."""
    assert values.shape==(6,6535,2) and sorted(order)==IDENTITY
    result = np.empty_like(values)
    for no,(i,j) in enumerate(PAIRS):
        p,r = order.index(i),order.index(j)
        v = values[PAIRS.index(tuple(sorted((p,r))))]
        if p<r:
            result[no] = v
        else:
            result[no,0] = v[0,::-1]
            result[no,1:] = v[1:].reshape(6,33,33,2).transpose(0,2,1,3)[...,::-1].reshape(-1,2)
    return result


def turnover(left,right):
    a,i = left
    b,j = right
    v,w = a.max(-1),b.max(-1)
    x,y = a.argmax(-1),b.argmax(-1)
    first = np.take_along_axis(i,x[...,None],axis=-1)[...,0]
    second = np.take_along_axis(j,y[...,None],axis=-1)[...,0]
    return dict(changed=np.flatnonzero((x!=y)|(first!=second)),
           directions=np.flatnonzero(x!=y),new=np.flatnonzero((v<=.74)&(w>.74)),
           removed=np.flatnonzero((v>.74)&(w<=.74)),increased=np.flatnonzero(w>v))


def observed(folder,stem,rows):
    with np.load(folder/(stem+".npz"),allow_pickle=False) as f:
        values,choices,reverse,win,scores = [f[k] for k in ("directed","choices","reverse","transform","values")]
    assert values.shape==choices.shape==(6,6535,2) and np.array_equal(values.max(-1),scores)
    assert np.array_equal(reverse,values.argmax(-1))
    with np.load(folder/(stem+"-verified.npz"),allow_pickle=False) as f:
        assert np.array_equal(scores>.74,f["dense"]>.74)
        for key in ("maxima","selected"):
            assert np.max(abs(values-f[key]))<=1e-12 and np.array_equal(values>.74,f[key]>.74)
    info = read(folder/"measurement.json")["panels"][stem]
    for k,item in info["witnesses"].items():
        i,j = item["source"],item["target"]
        h,u = item["phases"]
        p = sorted((i,j))
        key = p+[item["channel"]]+([h,u] if i<j else [u,h])
        loc = rows.index(key)
        pair,col = divmod(loc,6535)
        assert col>0 and reverse[pair,col]==(i<j)
        assert item["transform"]==win[pair,col] and item["score"]==scores[pair,col]
        assert item["arm"]==folder.name
        if k=="witnesses":
            assert item["score"]==scores[:,1:].max()
        else:
            assert k==f"pair-{p[0]}-{p[1]}" and item["score"]==scores[pair,1:].max()
        assert (folder/(("" if stem=="full" else "held-")+k+".png")).stat().st_size>0
    assert len(info["witnesses"])==7
    flat = scores.ravel()
    sizes = np.array([max(x,y) if ch!="axis" else -1 for i,j,ch,x,y in rows])
    masks = dict(axis=sizes==-1,first=(sizes>=0)&(sizes<5),nine=(sizes>=0)&(sizes<9),
                 additional=sizes>=9,full=sizes>=-1)
    reports = {k:dict(count=int(v.sum()),peak=float(flat[v].max()),flags=int((flat[v]>.74).sum()))
               for k,v in masks.items()}
    reports["pairs"] = [dict(pair=p,peak=z.max(),flags=(z>.74).sum(),row=rows[6535*i+z.argmax()],
                       transform=win[i,z.argmax()],reverse=reverse[i,z.argmax()])
                       for i,(p,z) in enumerate(zip(PAIRS,scores,strict=True))]
    return (values,choices),reports,flat[sizes<=0]


def transaction(folder,verdict):
    origin = (folder.parent/"empty.json").read_bytes()
    assert origin==saved([dict(state=q.serial(z),path="") for z in q.joint_empty()])
    candidate = (folder/"transaction/staged.json").read_bytes()
    result = (folder/"transaction/result.json").read_bytes()
    assert candidate==saved(read(folder/(folder.name+".json"))) and candidate!=origin
    for field,blob in (("original",origin),("staged",candidate),("result",result)):
        assert sha256(blob).hexdigest()==verdict[field]
        t.reload_bytes(blob)
    proof = read(folder/"restart.json")
    flags = [len(proof["panels"][k]["failed"]) for k in ("full","supplement")]
    assert flags==[verdict["ordinary"],verdict["held"]]
    ok = proof["guards"] and proof["support"] and proof["density"]["passed"] and not any(flags)
    assert verdict["replace"]==ok and result==(candidate if ok else origin)
    return ok


def mapped(reply):
    items = reply["journal"]["items"]
    order = reply["input"]["order"]
    def invert(tags):
        return [items[tags[order.index(i)]]["export"]["state"] for i in range(4)]
    result = [invert(IDENTITY)]
    for event in reply["journal"]["events"]:
        result.append(invert(event["selected"]))
    result.append([reply["final"][order.index(i)] for i in range(4)])
    return result


def summarize(root):
    requests,rows = initial(root)
    decisions = read(root/"transactions.json")
    measurements,history,groups = {},{},{}
    changes,arrays = {},{}
    accepted = []
    for arm in ARMS:
        folder = root/arm
        reply,log = inspect_trace(arm,folder,requests[arm])
        history[arm] = mapped(reply)
        order = requests[arm]["order"]
        metrics = {}
        groups[arm] = {}
        for stem in ("full","supplement"):
            (values,choices),metrics[stem],nominal = observed(folder,stem,rows)
            groups[arm][stem] = (align(values,order),align(choices,order))
            if stem=="full":
                guess = log["nominal_estimate"]
                if arm!="H":
                    assert np.max(abs(guess-nominal))<=1e-12 and np.array_equal(guess>.74,nominal>.74)
                log.update(nominal=nominal,error=np.max(abs(guess-nominal)),
                           missed=np.flatnonzero((guess<=.74)&(nominal>.74)),
                           false_alarm=np.flatnonzero((guess>.74)&(nominal<=.74)))
        if transaction(folder,decisions[arm]):
            accepted.append(arm)
        measurements[arm] = dict(**metrics,search=log)
    assert history["H"][0]==history["A"][0]
    assert history["A"][0]!=history["B"][0]!=history["C"][0] and history["C"][0]!=history["A"][0]
    equivariant = history["A"]==history["P"]
    for i,j in (("A","P"),("A","H"),("A","C"),("C","B"),("A","B")):
        fixed = [k for k in range(4) if history[i][-1][k]==history[j][-1][k]]
        for stem in ("full","supplement"):
            left,right = groups[i][stem],groups[j][stem]
            block = [n for n,(a,b) in enumerate(PAIRS) if a in fixed and b in fixed]
            u,v = left[0][block],right[0][block]
            error = float(np.max(abs(u-v),initial=0.))
            assert error<=1e-12 and np.array_equal(u>.74,v>.74)
            key = f"{i}-{j}-{stem}"
            delta = turnover(left,right)
            changes[key] = dict(fixed=block,error=error,**{c:len(z) for c,z in delta.items()})
            arrays.update({key+"-"+c:z for c,z in delta.items()})
    if equivariant:
        with (np.load(root/"A/A-audit-pixels.npz",allow_pickle=False) as a,
              np.load(root/"P/P-audit-pixels.npz",allow_pickle=False) as p):
            assert set(a)==set(p) and all(np.array_equal(a[k][ORDER],p[k]) for k in a)
        assert decisions["A"]["replace"]==decisions["P"]["replace"]
    for arm,group in groups.items():
        base = group["full"][0].max(-1)
        extra = group["supplement"][0].max(-1)
        rise = extra-base
        changes[arm] = dict(exceeded=int((rise>0).sum()),rise=float(rise.max()),row=int(rise.argmax()),
                            additional_flags=int(((extra>.74)&(base<=.74)).sum()))
        arrays[arm+"-raised"] = np.flatnonzero(rise>0)
    np.savez_compressed(root/"changes.npz",**arrays)
    save(root/"summary.json",measurements)
    save(root/"verification.json",dict(verified=True,accepted=accepted,equivariant=equivariant,
         replicated=equivariant and set(ARMS[:4])<=set(accepted),rows=39210*10,
         directional_maxima=784200,confirmed_winners=784200,changes=changes,
         status="structural diagnostic, subject to visual review"))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise RuntimeError("verification requires assertions")
    summarize(Path(sys.argv[1]))
