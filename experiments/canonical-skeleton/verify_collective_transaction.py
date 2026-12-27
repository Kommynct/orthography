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
        assert len(log["events"])==6 and len(items)==26 and log["cost"]==35 and log["table"]["units"]==1087
        current = IDENTITY
        for h,event in enumerate(log["events"]):
            sites,options = event["sites"],event["options"]
            assert len(sites)==len(set(sites))==(4 if h<5 else 2)
            assert current==event["start"]
            previous = scores(current,h==5)
            assert np.array_equal(previous,event["baseline"])
            assert [v["bits"] for v in options]==list(map(list,product((0,1),repeat=len(sites))))
            ranked,curves = [],[]
            for v in options:
                choice = list(current)
                shifted = []
                for j,(site,take) in enumerate(zip(sites,v["bits"],strict=True)):
                    if take:
                        choice[site] = 4+4*h+j
                        shifted.append(tuple(theta[site]))
                assert choice==v["tags"]
                p = scores(choice,h==5)
                widths = [1 if h<5 else items[k]["phases"] for k in choice]
                spans = [1+6*widths[i]*widths[j] for i,j in PAIRS]
                assert sum(spans)==len(p)
                curves.append([x.max() for x in np.split(p,np.cumsum(spans)[:-1])])
                assert p.max()==v["peak"] and (p>.74).sum()==v["flags"]
                assert np.flatnonzero((p>.74)&(previous<=.74)).tolist()==v["new"]
                assert np.flatnonzero((p<=.74)&(previous>.74)).tolist()==v["repaired"]
                assert np.array_equal(scores(choice).reshape(6,7).max(1),v["peaks"])
                evidence = [items[k]["local"] for k in choice]
                assert v["local"]==[len(x["bad"])+sum(h==5 or m[0]==0 for m in x["missing"]) for x in evidence]
                graphs = [items[k]["export"]["state"]["graph"] for k in choice]
                copies = sum(graphs[i]==graphs[j] for i,j in PAIRS)
                physical = max(items[k]["export"]["physical"]["radial"] for k in choice)
                excess = np.maximum(p-.74,0)
                key = [max(v["local"]),sum(v["local"]),copies,excess.max(),math.fsum(excess),
                       len(v["new"]),p.max(),physical,math.fsum(p)]
                assert v["key"]==key
                ranked.append((key,len(shifted),sorted(shifted)))
            assert min(range(len(ranked)),key=ranked.__getitem__)==event["chosen"]
            best = options[event["chosen"]]
            current = best["tags"]
            trace.append(dict(choice=event["chosen"],changed=sum(best["bits"]),peak=best["peak"],
                best_raw=min(z["peak"] for z in options),flags=best["flags"],local=best["local"],
                clear=sum(z["peak"]<=.74 for z in options),bounds=coupling(options,curves),
                clear_at_screen=sum(z["peak"]<=.74 and not max(z["local"]) for z in options)))
        assert reply["result"]["final"]==current
        assert np.array_equal(reply["result"]["measured"],scores(current,True))
        assert [items[k]["export"]["state"] for k in current]==reply["final"]
        estimate = scores(current)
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
        result.append(invert(event["options"][event["chosen"]]["tags"]))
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
