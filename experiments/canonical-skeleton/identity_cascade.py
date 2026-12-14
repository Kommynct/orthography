"""Phase197: bounded retrospective identity-mediation transfer on pinned exposed counts."""
import csv
import hashlib
import io
import json
import math
import random
import statistics
import sys
import tarfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
HERE = "experiments/canonical-skeleton/"
PINS = {
    "history/DATA.md": "01747566881c738fe6bc79cfc8d5f43a46510d93",
    "history/DATA-ARCHIVE-20261213-PRESCORE.md": "5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc",
    HERE + "evidence/development/collins_2024_confusions.csv": "ad354b40bcf5bbe843948b870f3d9f336f362cd0",
    HERE + "results/collins/collins-freeze-verified-20261211/report.json": "b54ca4c16a6a9ef9b7b0c43091ae20d99f6ef8f5",
    "phase156/evidence.tar.xz": "96ae7e3d8d9d4b43e4a9765bfd5d38c68a4d13f6",
}
BETAS = (.25, .5, 1., 2., 4., 8., 16., 32.)
LAPSES = (.001, .01, .05, .1, .2, .4, .6, .8)
RHO = (0., .25, .5, .75, 1.)
INTERCEPTS = tuple(range(-4, 5))
SLOPES = (0., .5, 1., 2., 4., 8.)
MODELS = ("direct", "forward", "reverse", "equal_gain", "gain_mixture", "blind_intermediate", "factorized", "uniform")
PRIMARY = ("Collins", "Sloan/5deg", "Sloan/10deg")
CONDITIONS = {
    "Sloan/5deg": (49, 9, 13720, 4010),
    "Sloan/10deg": (49, 9, 13720, 4319),
    "G/consonants": (24, 8, 37684, 4042),
    "G/vowels": (24, 8, 18842, 3007),
    "H/consonants": (24, 8, 37636, 3862),
    "H/vowels": (24, 8, 18818, 2420),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path):
    raw = (ROOT / path).read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == PINS[path], "input blob mismatch: " + path)
    return raw


def normalize(d, n):
    require(len(d) == n and all(len(row) == n for row in d), "distance shape")
    require(all(math.isfinite(x) and x >= -1e-12 for row in d for x in row), "distance values")
    require(all(abs(d[i][i]) <= 1e-10 and all(abs(d[i][j]-d[j][i]) <= 1e-9 * max(1., abs(d[i][j]), abs(d[j][i])) for j in range(n)) for i in range(n)), "distance symmetry/diagonal")
    scale = statistics.median(d[i][j] for i in range(n) for j in range(i+1, n))
    require(scale > 0, "degenerate distances")
    return [[0. if i == j else max(0., (d[i][j]+d[j][i])/(2*scale)) for j in range(n)] for i in range(n)]


def totals(c):
    n = len(c)
    require(n > 2 and all(len(row) == n for row in c), "count shape")
    require(all(type(x) is int and x >= 0 for row in c for x in row), "counts not nonnegative integers")
    require(all(sum(row) > 0 for row in c), "empty target")
    all_count = sum(map(sum, c))
    wrong_count = all_count - sum(c[i][i] for i in range(n))
    require(wrong_count > 0, "no wrong choices")
    return all_count, wrong_count


def archive_json(raw):
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as tar:
        members = tar.getmembers()
        found = {}
        for name in ("geometry.json", "results.json"):
            matches = [m for m in members if PurePosixPath(m.name).parts[-2:] == ("out", name)]
            require(len(matches) == 1, "unique archived member: " + name)
            m = matches[0]
            path = PurePosixPath(m.name)
            require(m.isfile() and 0 < m.size <= 3_000_000 and not path.is_absolute() and ".." not in path.parts, "unsafe archived member")
            with tar.extractfile(m) as f:
                data = f.read()
            require(len(data) == m.size, "archive member size")
            found[name] = (m.name, sha(data), json.loads(data))
        require(PurePosixPath(found["geometry.json"][0]).parent == PurePosixPath(found["results.json"][0]).parent, "archive member parent")
        return found


def load():
    for path in PINS:
        if path.startswith("history/"):
            pinned(path)
    report = json.loads(pinned(HERE + "results/collins/collins-freeze-verified-20261211/report.json"))
    meta = report["source_counts"]
    labels = meta["identities"]
    n = len(labels)
    readers = meta["readers"]
    require(n == 9 and len(set(labels)) == n and len(readers) == 11 and len(set(readers)) == 11, "Collins roster")
    by_reader = [[[0]*n for _ in range(n)] for _ in readers]
    seen = set()
    csv_raw = pinned(HERE + "evidence/development/collins_2024_confusions.csv")
    records = csv.DictReader(io.StringIO(csv_raw.decode("utf-8")))
    require(records.fieldnames == ["observer_id", "pdf_page", "target", "response", "count"], "Collins CSV schema")
    for row in records:
        r = readers.index(int(row["observer_id"]))
        i, j = labels.index(row["target"]), labels.index(row["response"])
        require((r, i, j) not in seen, "duplicate Collins cell")
        seen.add((r, i, j))
        count = int(row["count"])
        require(count >= 0, "negative Collins count")
        by_reader[r][i][j] = count
    require(len(seen) == 891 and all(sum(row) <= 160 for c in by_reader for row in c), "Collins opportunities")
    c = [[sum(a[i][j] for a in by_reader) for j in range(n)] for i in range(n)]
    require(totals(c) == (15679, 8732) and meta["presentations"] == 15840 and meta["omissions"] == 161, "Collins count parity")
    sets = {"Collins": {"labels": labels, "d": normalize(report["distance_matrices"]["anchored_optical"], n), "counts": c, "readers": by_reader, "source": "Collins", "opportunities": 15840, "omissions": 161}}
    ar = archive_json(pinned("phase156/evidence.tar.xz"))
    geometry, results = ar["geometry.json"][2], ar["results.json"][2]
    require(set(results["sets"]) == set(CONDITIONS), "unexpected Phase156 conditions")
    for name, expected in CONDITIONS.items():
        g, cond = name.split("/")
        s = results["sets"][name]
        lbl, counts = s["labels"], s["counts"]
        readers_count, size, trials, wrong = expected
        require(s["reader_count"] == readers_count and len(lbl) == size and len(set(lbl)) == size and totals(counts) == (trials, wrong), "Phase156 count parity: " + name)
        z = geometry[g]
        require(len(set(z["labels"])) == len(z["labels"]) and set(lbl) <= set(z["labels"]), "geometry labels: " + name)
        ix = [z["labels"].index(k) for k in lbl]
        d = [[z["optical"][i][j] for j in ix] for i in ix]
        sets[name] = {"labels": lbl, "d": normalize(d, size), "counts": counts, "readers": None, "reader_count": readers_count, "source": "Sloan" if g == "Sloan" else "Rastle", "opportunities": None, "omissions": None}
    return sets, {k: {"member": v[0], "sha256": v[1]} for k, v in ar.items()}


def kernel(d, b):
    p = []
    for row in d:
        a = [math.exp(-b*x) for x in row]
        s = math.fsum(a)
        require(s > 0, "empty kernel")
        p.append([x/s for x in a])
    return p


def product(a, b):
    n = len(a)
    return [[math.fsum(a[i][k]*b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def mix(a, b, rho):
    return [[(1-rho)*x+rho*y for x,y in zip(u,v,strict=True)] for u,v in zip(a,b,strict=True)]


def check_probability(p):
    n = len(p)
    require(n > 2 and all(len(row) == n and abs(math.fsum(row)-1.) < 1e-10 and all(math.isfinite(x) and x > 0 for x in row) for row in p), "invalid probability")
    return p


def sigmoid(x):
    if x >= 0:
        return 1/(1+math.exp(-x))
    z = math.exp(x)
    return z/(1+z)


def risk(d, a, slope):
    return [sigmoid(a-slope*min(x for j,x in enumerate(row) if i != j)) for i,row in enumerate(d)]


def conditional_kernel(d, beta, lapse):
    n = len(d)
    q = []
    for i,row in enumerate(d):
        offset = min(x for j,x in enumerate(row) if i != j)
        w = [0. if i == j else math.exp(-beta*(x-offset)) for j,x in enumerate(row)]
        total = math.fsum(w)
        q.append([0. if i == j else (1-lapse)*x/total+lapse/(n-1) for j,x in enumerate(w)])
    return q


def predict(d, model, params):
    n = len(d)
    u = [[1/n]*n for _ in range(n)]
    if model == "uniform":
        return u
    if model == "factorized":
        e = risk(d, params["intercept"], params["slope"])
        q = conditional_kernel(d, params["beta"], params["lapse"])
        return check_probability([[1-e[i] if i == j else e[i]*q[i][j] for j in range(n)] for i in range(n)])
    b = params["beta"]
    k = kernel(d,b)
    rho = 0. if model == "direct" else params.get("rho", 0.)
    if model == "direct":
        m = k
    elif model == "equal_gain":
        m = product(k,k)
    else:
        lo,hi = kernel(d,b/2),kernel(d,2*b)
        if model == "forward":
            m = product(lo,hi)
        elif model == "reverse":
            m = product(hi,lo)
        elif model == "gain_mixture":
            m = mix(lo,hi,.5)
        elif model == "blind_intermediate":
            m = product(lo,product(u,hi))
        else:
            raise ValueError("unknown model")
    return check_probability(mix(mix(k,m,rho),u,params["lapse"]))


def full_loss(c,p):
    return -math.fsum(x*math.log(y) for a,b in zip(c,p,strict=True) for x,y in zip(a,b,strict=True) if x)/sum(map(sum,c))


def wrong_loss(c,p):
    n=len(c)
    wrong=sum(c[i][j] for i in range(n) for j in range(n) if i != j)
    return -math.fsum(c[i][j]*math.log(p[i][j]/math.fsum(p[i][k] for k in range(n) if k != i)) for i in range(n) for j in range(n) if i != j and c[i][j])/wrong


def fit(training, model):
    require(bool(training), "empty training")
    if model == "uniform":
        return {}
    if model == "factorized":
        def event_loss(a,slope):
            losses=[]
            for x in training:
                c=x["counts"]
                e=risk(x["d"],a,slope)
                losses.append(-math.fsum(c[i][i]*math.log1p(-e[i])+(sum(row)-c[i][i])*math.log(e[i]) for i,row in enumerate(c))/sum(map(sum,c)))
            return statistics.mean(losses)
        def rival_loss(b,l):
            losses=[]
            for x in training:
                c=x["counts"]
                q=conditional_kernel(x["d"],b,l)
                losses.append(-math.fsum(c[i][j]*math.log(q[i][j]) for i in range(len(c)) for j in range(len(c)) if i != j and c[i][j])/sum(map(sum,c)))
            return statistics.mean(losses)
        a,s=min(((a,s) for a in INTERCEPTS for s in SLOPES),key=lambda p:event_loss(*p))
        b,l=min(((b,l) for b in BETAS for l in LAPSES),key=lambda p:rival_loss(*p))
        return {"intercept":a,"slope":s,"beta":b,"lapse":l}
    grid=({"beta":b,"lapse":l,"rho":rho} for b in BETAS for l in LAPSES for rho in ((0.,) if model=="direct" else RHO))
    return min(grid,key=lambda p:statistics.mean(full_loss(x["counts"],predict(x["d"],model,p)) for x in training))


def top_weights(values,k):
    t=sorted(values,reverse=True)[min(k,len(values))-1]
    above=sum(v>t for v in values)
    tied=sum(v==t for v in values)
    return [1. if v>t else (min(k,len(values))-above)/tied if v==t else 0. for v in values]


def metrics(c,p,labels):
    check_probability(p)
    total,wrong=totals(c)
    n=len(c)
    opportunities=[sum(row) for row in c]
    ij=[(i,j) for i in range(n) for j in range(n) if i!=j]
    observed=[c[i][j]/opportunities[i] for i,j in ij]
    predicted=[p[i][j] for i,j in ij]
    actual_top=top_weights(observed,10)
    predicted_top=top_weights(predicted,10)
    residual=[abs(a-b) for a,b in zip(observed,predicted,strict=True)]
    w=max(range(len(ij)),key=lambda k:residual[k])
    i,j=ij[w]
    orient=0.
    for i0 in range(n):
        for j0 in range(i0+1,n):
            a=opportunities[i0]*p[i0][j0]
            b=opportunities[j0]*p[j0][i0]
            orient-=c[i0][j0]*math.log(a/(a+b))+c[j0][i0]*math.log(b/(a+b))
    return {"recorded":total,"wrong":wrong,"observed_error":wrong/total,
        "predicted_error":math.fsum(opportunities[i]*(1-p[i][i]) for i in range(n))/total,
        "full_nll":full_loss(c,p),"wrong_nll":wrong_loss(c,p),
        "wrong_risk_mae":statistics.mean(abs((sum(c[i])-c[i][i])/opportunities[i]-(1-p[i][i])) for i in range(n)),
        "max_directed_residual":residual[w],
        "worst_pair":{"target":labels[i],"rival":labels[j],"count":c[i][j],"recorded_target":opportunities[i],"observed":observed[w],"predicted":predicted[w]},
        "severe_top10_recall":math.fsum(a*b for a,b in zip(actual_top,predicted_top,strict=True))/10,
        "top10_actual_count_coverage":math.fsum(c[i0][j0]*t for (i0,j0),t in zip(ij,predicted_top,strict=True))/wrong,
        "orientation_nll":orient/wrong,
        "positive_directed_cells":sum(c[i0][j0]>0 for i0,j0 in ij)}


def bootstrap(readers, lead, base):
    n=len(readers)
    size=len(readers[0])
    rng=random.Random(197)
    full,wrong=[],[]
    for _ in range(1000):
        take=rng.choices(range(n),k=n)
        c=[[sum(readers[r][i][j] for r in take) for j in range(size)] for i in range(size)]
        full.append(full_loss(c,lead)-full_loss(c,base))
        wrong.append(wrong_loss(c,lead)-wrong_loss(c,base))
    def bounds(x):
        x.sort()
        return [x[24],x[974]]
    return {"full_nll_delta_ci95":bounds(full),"wrong_nll_delta_ci95":bounds(wrong),"resamples":1000,"unit":"reader; fixed predictions conditional on exposed source and training fit"}


def write(path, obj):
    Path(path).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")


def prescore(path):
    data, members = load()
    out={"status":"EXPOSED_SOURCE_TRANSFER_PRESCORE","source_pins":PINS,"archive_members":members,
        "independent_qualified":False,"protected_outcomes_read":False,"new_outcomes_read":False,"synthesis_authorized":False,"folds":{}}
    for source in ("Collins","Sloan"):
        names=[k for k,s in data.items() if s["source"]==source]
        targets=[k for k,s in data.items() if s["source"]!=source]
        train=[data[k] for k in names]
        fits={}
        for model in MODELS:
            params=fit(train,model)
            fits[model]={"parameters":params,
                "training_mean_full_nll":statistics.mean(full_loss(s["counts"],predict(s["d"],model,params)) for s in train),
                "predictions":{k:predict(data[k]["d"],model,params) for k in targets}}
        out["folds"][source]={"training":names,"targets":targets,"models":fits}
    write(path,out)


def score(prediction_path, output):
    data,members=load()
    raw=Path(prediction_path).read_bytes()
    f=json.loads(raw)
    require(f["status"]=="EXPOSED_SOURCE_TRANSFER_PRESCORE" and f["source_pins"]==PINS and f["archive_members"]==members, "prescore provenance")
    require(set(f["folds"])=={"Collins","Sloan"} and all(f[k] is False for k in ("independent_qualified","protected_outcomes_read","new_outcomes_read","synthesis_authorized")), "prescore scope")
    result={"status":"EXPOSED_SOURCE_TRANSFER_DEVELOPMENT_ONLY","prediction_sha256":sha(raw),"source_pins":PINS,"archive_members":members,"fit_performed":True,
        "independent_qualified":False,"synthesis_authorized":False,"protected_outcomes_read":False,"new_outcomes_read":False,
        "risk_scope":"conditional on valid recorded identity response; not per presentation","source_groups":{},"folds":{},"primary_checks":{},"historical_reference_note":"Different training scope; not paired. Collins original reader-held anchored optical full/wrong 1.720711/1.861700; factorized geometric attraction 1.686417/1.787874. Phase156 nested combined Sloan wrong NLL 2.0618/2.0606; not trained on Collins."}
    for k,s in data.items():
        result["source_groups"][k]={"source":s["source"],"recorded":totals(s["counts"])[0],"wrong":totals(s["counts"])[1],
            "reader_count":len(s["readers"]) if s["readers"] is not None else s["reader_count"],
            "opportunities":s["opportunities"],"omissions":s["omissions"],"reader_uncertainty_available":s["readers"] is not None}
    for source,fold in f["folds"].items():
        require(fold["training"]==[k for k,s in data.items() if s["source"]==source] and fold["targets"]==[k for k,s in data.items() if s["source"]!=source] and set(fold["models"])==set(MODELS),"fold scope")
        out={}
        for name in fold["targets"]:
            s=data[name]
            evaluated={}
            for model,fit_row in fold["models"].items():
                require(set(fit_row["predictions"])==set(fold["targets"]),"prediction coverage")
                p=fit_row["predictions"][name]
                require(p==predict(s["d"],model,fit_row["parameters"]),"prediction parity")
                evaluated[model]=metrics(s["counts"],p,s["labels"])
            if name=="Collins":
                lead=fold["models"]["forward"]["predictions"][name]
                evaluated["forward"]["reader_bootstrap"]={m:bootstrap(s["readers"],lead,fold["models"][m]["predictions"][name]) for m in ("direct","factorized")}
            out[name]=evaluated
            if name in PRIMARY:
                lead=evaluated["forward"]
                checks={}
                for m in MODELS:
                    if m in ("forward","uniform"):
                        continue
                    b=evaluated[m]
                    checks[m]={"full_nll_lower":lead["full_nll"]<b["full_nll"],"wrong_nll_lower":lead["wrong_nll"]<b["wrong_nll"]}
                    if m in ("direct","factorized"):
                        checks[m].update(worst_nonworse=lead["max_directed_residual"]<=b["max_directed_residual"],
                            severe_nonworse=lead["severe_top10_recall"]>=b["severe_top10_recall"])
                        if name=="Collins":
                            ci=lead["reader_bootstrap"][m]
                            checks[m].update(full_ci_below_zero=ci["full_nll_delta_ci95"][1]<0,wrong_ci_below_zero=ci["wrong_nll_delta_ci95"][1]<0)
                result["primary_checks"][name]=checks
        result["folds"][source]=out
    require(set(result["primary_checks"])==set(PRIMARY),"primary coverage")
    result["development_lead_pass"]=all(v for checks in result["primary_checks"].values() for row in checks.values() for v in row.values())
    result["decision"]="provisional_development_only" if result["development_lead_pass"] else "reject_fixed_identity_mediation"
    write(output,result)


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="prescore":
        prescore(sys.argv[2])
    elif len(sys.argv)==4 and sys.argv[1]=="score":
        score(sys.argv[2],sys.argv[3])
    else:
        raise SystemExit("usage: identity_cascade.py prescore FILE | score PRESCORE RESULTS")
