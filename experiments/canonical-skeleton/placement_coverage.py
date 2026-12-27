"""Downstream only. Read sealed public tables. Never import a proposer or an observer."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from placement_panels import COST,EDGES,VIEWS,detail,measure,require,totals
from verify_placement_panels import tally,verify


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class Evidence:
    def __init__(self,base):
        self.root = base
        lines = (base/"SHA256SUMS").read_text().splitlines()
        self.listed = {s[66:]:s[:64] for s in lines}
        require(len(lines)==len(self.listed)>0,"duplicate evidence")
        self.checked = {}

    def file(self,name):
        path = self.root/name
        require(name in self.listed and path.resolve()==path.absolute()
                and digest(path)==self.listed[name],("evidence drift",name))
        self.checked[name] = self.listed[name]
        return path

    def read(self,name):
        return json.loads(self.file(name).read_bytes())


def equal(x,y):
    require(x.dtype==y.dtype==np.float64 and x.shape==y.shape
            and np.isfinite(x).all() and np.isfinite(y).all(),"nonfinite or incomplete table")
    error = float(np.max(abs(x-y)))
    require(error<=1e-12 and np.array_equal(x>.74,y>.74),"score or decision mismatch")
    return error


def index_rows(index):
    expected = [[i,j,c,x,y] for i,j in EDGES for c in ("axis",*VIEWS)
        for x,y in product(range(1 if c=="axis" else 33),repeat=2)]
    require(index["arms"]==list("ABCPH") and index["rows"]==expected
            and len(expected)==39210,"misindexed rows")
    phases = index["phases"]
    require(len(phases)==len(set(map(tuple,phases)))==33 and phases[0]==[0,0]
            and len(index["transforms"])==1200,"measurement domain")


def physical(guard,proof,phases):
    require(guard["passed"] and proof["guards"] and proof["density"]["passed"]
            and max(proof["density"]["error"],proof["density"]["selected"])<=1e-12,
            "other failure outside screen")
    kept = np.asarray(guard["kept"])
    require(kept.shape==(4,33,3,2) and kept.dtype==np.bool_,"physical grid")
    missing = np.argwhere(~kept).tolist()
    require(missing==sorted(guard["misses"]) and len(missing)==proof["missing"]
            and proof["support"]==(not missing),"physical status")
    require(len(guard["traces"])==4,"traces")
    for member in guard["traces"]:
        require([(r["offset"],r["size"]) for r in member]==list(product(phases,(14,18,24))),
                "trace order")
    return ~kept


def scores(record,stem,proof):
    with np.load(record(stem+".npz"),allow_pickle=False) as a, \
         np.load(record(stem+"-verified.npz"),allow_pickle=False) as b:
        values = a["values"]
        vectors = a["directed"]
        require(np.array_equal(a["keys"],b["keys"]) and values.shape==(6,6535)
                and vectors.shape==(6,6535,2) and vectors.dtype==np.float64
                and np.array_equal(values,vectors.max(-1)),"direction table")
        error = max(equal(values,b["dense"]),equal(values,b["winner"]),
                    equal(vectors,b["maxima"]),equal(vectors,b["selected"]))
    failed = values>.74
    data = proof["panels"][stem]
    require(data["rows"]==39210 and data["failed"]==np.flatnonzero(failed).tolist()
            and data["flags"]==int(failed.sum()),"restart rows")
    return failed,error


def arm_report(evidence,arm,index,verdict,accepted):
    def local(name):
        return evidence.file(arm+"/"+name)
    proof = evidence.read(arm+"/restart.json")
    guard = evidence.read(arm+"/"+arm+"-guards.json")
    lost = physical(guard,proof,index["phases"])
    ordinary,delta = scores(local,"full",proof)
    unseen,eps = scores(local,"supplement",proof)
    ok = not (lost.any() or ordinary.any() or unseen.any())
    require(verdict["ordinary"]==int(ordinary.sum()) and verdict["held"]==int(unseen.sum())
            and verdict["replace"]==ok==(arm in accepted) and verdict["stable"]
            and verdict["local"]==(not lost.any()),"transaction disagreement")
    for field,name in [("staged","staged.json"),("result","result.json")]:
        require(digest(local("transaction/"+name))==verdict[field],"transaction bytes")
    require(digest(evidence.file("empty.json"))==verdict["original"]
            and verdict["result"]==verdict["staged" if ok else "original"],"rollback")
    def split(t):
        return t[:,0],t[:,1:].reshape(6,6,33,33)
    readings = {k:detail(lost,*split(t)) for k,t in
                (("ordinary",ordinary),("supplement",unseen),("extra",unseen & ~ordinary))}
    start = perf_counter()
    rows,work = measure(lost,*split(ordinary))
    counts = totals(rows)
    built = perf_counter()
    ref = tally(guard["misses"],proof["panels"]["full"]["failed"],index["rows"],33)
    verify(rows,counts,ref,33)
    if ok:
        require(counts["bases"]==32 and not any(v[0] for v in
                counts["vetoes_and_denominators"].values()),"false veto on successful control")
    return (dict(accepted=bool(ok),physical=lost.sum((0,1)).tolist(),
                 positions=lost.any((2,3)).sum(1).tolist(),grids=readings,
                 counts=counts,anchors=rows),
            dict(verified=True,visits=work,error=max(delta,eps),primary_seconds=built-start,
                 control_seconds=perf_counter()-built))


def analyze(root,item):
    label,source,request,run,manifest = item
    require(root.name==label and len(manifest)==40,"archive label")
    evidence = Evidence(root)
    index = evidence.read("index.json")
    index_rows(index)
    require([index[k] for k in ("source","request","run")]==[source,request,run]
            and len(evidence.read("transfer.json")["matrices"])==192,"wrong run")
    proof = evidence.read("verification.json")
    require(proof["verified"] and proof["equivariant"] and all(proof["search_parity"].values())
            and proof["rows"]==392100 and proof["directional_maxima"]==784200
            and proof["confirmed_winners"]==784200,"unverified source")
    transactions = evidence.read("transactions.json")
    records,checks = {},{}
    for arm in "ABC":
        records[arm],checks[arm] = arm_report(evidence,arm,index,transactions[arm],proof["accepted"])
    return dict(origin=item,sha256=evidence.checked,arms=records),checks


def write(path,data):
    with path.open("x") as file:
        print(json.dumps(data,allow_nan=False,separators=(",",":")),file=file)


def main(root):
    start = perf_counter()
    request = json.loads(Path(__file__).with_name("response-audit-request.json").read_bytes())
    require(request["id"]==root.name and request["mode"]=="placement-coverage"
            and request["protected"]=="never_read","wrong request")
    frozen = json.loads(Path(__file__).with_name("placement-sources.json").read_bytes())
    require(len(frozen)==len({r[0] for r in frozen})==5,"study domain")
    pins = Path("ci/response-audit-inputs.txt").read_text().splitlines()
    runs,checks = {},{}
    for item in frozen:
        label = item[0]
        folder = root.parent/label
        require(item[-1]+"  "+str(folder/"SHA256SUMS") in pins,"missing pin")
        runs[label],checks[label] = analyze(folder,item)
    target = root/"coverage.json"
    write(target,dict(schema=1,policy_costs=COST,views=VIEWS,edges=EDGES,runs=runs))
    write(root/"verification.json",dict(verified=True,exposed=True,runs=checks,
          coverage=digest(target),seconds=perf_counter()-start,
          peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    require(__debug__ and len(sys.argv)==2,"mode")
    main(Path(sys.argv[1]))
