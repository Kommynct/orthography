"""Exact categorical-only contour source projection. Never interpret RT."""
import csv
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path, PurePosixPath

import numpy as np

from contour_dat_design import signature
from contour_dat_format import manifest
from contour_learning_linkage import load_design
from contour_raw_source import prior_manifest
from contour_schema_headers import pin, AGGREGATES, source_error

from contour_training_schema import (pin_header, SUBJECT, GROUPS, integer,
    aggregate_subject, aggregate_int, decimal, close_printed, options, consecutive)
from recognition_source_followup import download
from hobj_learning import verify_npz

ROOT=Path(__file__).parent
PRESCORE=ROOT/"results/contour-learning-prescore/contour-learning-prescore-20261212-03"
AUDIT=ROOT/"results/contour-training-schema/contour-training-schema-20261212-03/source.json"
AUDIT_BLOB="f1b532fb24970fcc69c72a25f3ac31ad56308398"
SCORES=("optical_global_exposure_mean","dinov2_global_exposure_mean",
        "dinov2_global_distinct_exemplar_mean","dinov2_local_uniform","dinov2_local_sequential")
DESIGN_NAMES=("target","slot0","slot1","target_blocked","target_novel","target_half",
              "target_test_position","exposure_log","distinct_log","query_exposure_log",
              "last_exposure","response_rank0","response_rank1")
HISTORY_NAMES=("training_choice_log","training_confusion_log","last_block_confusion_log","last_study_choice")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def preflight():
    report=pin()
    pin_header()
    raw=AUDIT.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==AUDIT_BLOB,
            "training audit blob")
    audit=json.loads(raw)
    summary=audit["training_summary"]
    require(audit["status"]=="TRAINING_SCHEMA_DIAGNOSTIC_ONLY" and audit["training_outcome_values_read"]
            and not audit["test_outcome_values_read"] and not audit["protected_outcomes_read"]
            and not audit["response_semantics_certified"] and not audit["reader_eligibility_verified"]
            and not audit["source_errors"] and audit["negative_training_rt_count"]==1
            and summary["unique_accuracy_mappings"]==1 and summary["best_accuracy_matching_rows"]==480
            and summary["exact_eligibility_membership"] and summary["criterion_eligible_count"]==60,
            "original failed gate and categorical audit")
    require(tuple(report["score_fields"])==SCORES,"score order")
    archives={k:verify_npz(PRESCORE,v) for k,v in report["stages"].items()}
    records=archives["design"]["records"]
    tests=archives["test_prescore"]
    require(records.shape==(50400,10) and tests["records"].shape==(7200,10)
            and tests["scores"].shape==(7200,3,5)
            and np.array_equal(records[records[:,6]==1],tests["records"])
            and np.max(np.abs(tests["scores"]))<=1.00001,"frozen prescore alignment")
    assets=load_design()["assets"]
    require(len(assets)==192 and len(report["assets"])==192,"asset count")
    for a,b in zip(assets,report["assets"]):
        require(a["path"]==b["path"] and a["sha256"]==b["sha256"],"asset lineage")
    for k in ("sha256","rgb_sha256","resized_sha256"):
        require(len({a[k] for a in report["assets"]})==192,"distinct original/rendered assets")
    structure=np.array([0 if a["path"].startswith("HighSimilarity/") else 1
                        if a["path"].startswith("LowSimilarity/") else -1 for a in assets])
    require(np.array_equal(np.bincount(structure),[96,96]),"structure partition")
    old={f["file_index"]:f for f in report["source_files"]}
    earlier={f["file_index"]:f for f in audit["source_files"]}
    require(set(old)==set(earlier)==set(range(77)),"original file index membership")
    for i,f in old.items():
        g=earlier[i]
        require(f["structure"]==g["structure"] and f["complete_schedule"]==g["complete"],
                "training audit lineage")
    return old,earlier,assets,structure,records,tests


def acquire(root,old):
    files=manifest()
    require(len(files)==77 and {m["public_file_id"] for m in files}=={v["public_file_id"] for v in old.values()},
            "DAT manifest membership")
    mapping={m["public_file_id"]:m for m in files}
    def one(item):
        i,v=item
        m=mapping[v["public_file_id"]]
        try:
            require(m["sha256"]==v["sha256"],"DAT hash lineage")
            return i,download(m,root),None
        except Exception as exc:
            return i,None,source_error(m["public_file_id"],exc)
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=list(pool.map(one,old.items()))
    errors=[err for _,_,err in data if err is not None]
    return {i:path for i,path,err in data if err is None},errors


def parse_design_and_training(path,old,names):
    subjects=[];groups=[];locators=[];rows=[]
    complete=old["complete_schedule"]
    with path.open("rb") as f:
        for row,raw in enumerate(f):
            require(len(raw)<=8192,"DAT line bound")
            line=raw.decode("utf-8-sig").strip()
            tok=line.split()
            if len(tok)==12 and tok[9] in names:
                phase=signature(tok)
                require(phase in ("S","T"),"structural phase")
                locators.append([row,tok[9]])
                if complete:
                    # Columns 5 and 7 are interpreted in study only. Column 8 never interpreted.
                    sub,cond,phase_code,trial,block,target=(integer(tok[j]) for j in (0,1,2,3,4,6))
                    choice,hit=(integer(tok[j]) for j in (5,7)) if phase=="S" else (None,None)
                    rows.append((row,tok[9],phase,sub,cond,phase_code,trial,block,target,choice,hit))
            elif not locators:
                m=SUBJECT.search(line)
                if m:
                    subjects.append(tuple(map(int,m.groups())))
                m=GROUPS.search(line)
                if m:
                    groups.append(tuple(map(int,m.groups())))
    require(sha(json.dumps(locators,separators=(",",":")).encode())==old["source_row_filename_sha256"],
            "filename locator digest")
    require(len(subjects)==1,"explicit subject header")
    return subjects[0],groups,rows,len(locators)


def source_reader(path,old,earlier,names,assets_by_path,design):
    (subject,condition),headers,rows,n=parse_design_and_training(path,old,names)
    require(n==earlier["filename_rows"],"archived filename count")
    if not old["complete_schedule"]:
        require(not rows and not len(design),"incomplete file preserved")
        return None
    require(n==672 and design.shape==(672,10) and "".join(r[2] for r in rows)=="S"*288+"T"*48+"S"*288+"T"*48,
            "complete schedule")
    require(len(headers)==1 and np.array_equal(design[:,2],np.tile(np.arange(336),2)),
            "pretrial grouping and order")
    prefix={"high":"HighSimilarity","low":"LowSimilarity"}[old["structure"]]
    for r,g in zip(rows,design):
        require(r[0]==g[3] and assets_by_path[f"{prefix}/{r[1][0]}/{r[1]}"]==g[4]
                and ord(r[1][0])-97==g[5] and int(r[2]=="T")==g[6]
                and r[3]==subject and r[4]==condition and r[5]==(3 if r[2]=="T" else 1),
                "exact record linkage and phase")
    halves=[]
    checks=Counter()
    for h in range(2):
        part=rows[336*h:336*(h+1)]
        g=design[336*h:336*(h+1)]
        study,test=part[:288],part[288:]
        cats=tuple(g[0,7:10])
        require(set(cats)==set(headers[0][3*h:3*(h+1)]) and np.all(g[:,7:10]==cats)
                and len(set(cats))==3,"frozen group labels")
        pairs={(ord(r[1][0])-97,r[8]) for r in part}
        require(len(pairs)==3 and {a for a,b in pairs}==set(cats)
                and len({b for a,b in pairs})==3
                and {ord(r[1][0])-97 for r in study}==set(cats)
                and {ord(r[1][0])-97 for r in test}==set(cats),"stable target bijection")
        cat_to_code=dict(pairs)
        offers=np.array([cat_to_code[c] for c in cats])
        selected=np.array([r[9] for r in study])
        hit=np.array([r[10] for r in study])
        target=np.array([r[8] for r in study])
        require(np.isin(selected,offers).all() and np.array_equal(hit,selected==target),
                "training choice/hit equivalence")
        checks["wrong_selected_differs"]+=int((selected!=target).sum())
        adj=0;blocks=[]
        for b in range(4):
            sub=study[72*b:72*(b+1)]
            require(len({r[7] for r in sub})==1 and consecutive([r[6] for r in sub]),
                    "study block chronology")
            adj+=sum(a[1][0]==z[1][0] for a,z in zip(sub,sub[1:]))
            blocks.append({"index":b,"raw":sub[0][7],"hits":int(hit[72*b:72*(b+1)].sum())})
        require(consecutive([b["raw"] for b in blocks]) and len({r[7] for r in test})==1
                and consecutive([r[6] for r in test]),"study/test chronology")
        schedule="blocked" if 200<=adj<=236 else "interleaved" if 48<=adj<=72 else None
        require(schedule is not None,"schedule adjacency")
        halves.append({"half":h,"cats":cats,"offers":offers,"selected":selected,"target":target,
                       "schedule":schedule,"blocks":blocks,"design":g})
    require(len(set(halves[0]["cats"])|set(halves[1]["cats"]))==6
            and {h["schedule"] for h in halves}=={"blocked","interleaved"}
            and checks["wrong_selected_differs"]==earlier["checks"]["wrong_selected_differs"]>0
            and earlier["group_number_offsets"]==[0] and earlier["phase_codes"]=={"S":[1],"T":[3]},
            "archived categorical checks")
    return {"file_index":old["file_index"],"subject":subject,"structure":old["structure"],"halves":halves,
            "eligible":all(100*sum(b["hits"] for b in h["blocks"])>=34*288 for h in halves)}


def training_aggregate(path):
    rows=[];suffixes=defaultdict(set);identities=defaultdict(set)
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f,strict=True)
        require(tuple(x.strip().lower() for x in next(reader))==
                ("subject","block","schedule","cat_structure","mean_acc","mean_rt"),"aggregate header")
        for r in reader:
            require(len(r)==6 and all(0<len(r[i])<=120 for i in range(5)),"aggregate row width")
            subject,suffix=aggregate_subject(r[0])
            label=r[3].strip()
            suffixes[label].add(suffix);identities[(subject,label)].add(r[0].strip())
            acc=decimal(r[4])
            require(0<=acc<=100,"aggregate categorical range")
            rows.append((subject,aggregate_int(r[1]),r[2].strip(),label,acc))
            require(len(rows)<=1000,"aggregate bound")
    require(len(rows)==480 and len({r[:4] for r in rows})==480
            and len(suffixes)==2 and all(len(v)==1 for v in suffixes.values())
            and len(set().union(*suffixes.values()))==2 and all(len(v)==1 for v in identities.values()),
            "exact aggregate key partition")
    return rows


def reconcile(rows,readers):
    schedules=options([r[2] for r in rows],("blocked","interleaved"),
                      {"blocked":"blocked","block":"blocked","interleaved":"interleaved","interleave":"interleaved"})
    structures=options([r[3] for r in rows],("high","low"),
                       {"high":"high","highsim":"high","highsimilarity":"high",
                        "low":"low","lowsim":"low","lowsimilarity":"low"})
    good={}
    for sm,hm,number in itertools.product(schedules,structures,("raw","zero","one")):
        lookup={};collision=False
        for d in readers:
            for h in d["halves"]:
                for b in h["blocks"]:
                    block=b["raw"] if number=="raw" else b["index"]+(number=="one")
                    key=(d["subject"],block,h["schedule"],d["structure"])
                    collision|=key in lookup
                    lookup[key]=(d["file_index"],h["half"],b["index"],b["hits"])
        if collision:
            continue
        matched=[lookup.get((r[0],r[1],sm[r[2]],hm[r[3]])) for r in rows]
        if any(x is None for x in matched):
            continue
        counts=Counter(x[0] for x in matched)
        if len(counts)!=60 or any(n!=8 for n in counts.values()):
            continue
        identity=tuple(x[:3] for x in matched)
        if len(set(identity))!=len(rows):
            continue
        for scale in (1,100):
            if all(close_printed(r[4],Decimal(x[3]*scale)/72,scale) for r,x in zip(rows,matched)):
                good[(identity,scale)]=set(counts)
    require(len(good)==1,"unique exact training accuracy mapping")
    (_,scale),author=next(iter(good.items()))
    eligible={r["file_index"] for r in readers if r["eligible"]}
    require(scale==1 and eligible==author and len(eligible)==60
            and Counter(r["structure"] for r in readers if r["eligible"])=={"high":28,"low":32},
            "exact original eligibility membership")
    return np.array(sorted(eligible),dtype=np.int32)


def feature_group(h):
    g=h["design"]
    study=g[:288];test=g[288:]
    cats=np.array(h["cats"])
    offers=h["offers"]
    targets=h["target"];choices=h["selected"]
    study_cats=study[:,5]
    count=np.array([(study_cats==c).sum() for c in cats])
    distinct=np.array([len(np.unique(study[study_cats==c,4])) for c in cats])
    last=np.array([np.flatnonzero(study_cats==c)[-1]+1 for c in cats])/288
    ranks=np.argsort(np.argsort(offers))
    out=np.zeros((48,3,len(DESIGN_NAMES)+len(HISTORY_NAMES)),np.float64)
    old=np.isin(test[:,4],study[:,4])
    prior=np.array([(choices==o).sum() for o in offers])
    for i,r in enumerate(test):
        correct=(cats==r[5])
        query=np.array([((study_cats==c)&(study[:,4]==r[4])).sum() for c in cats])
        target_code=offers[np.flatnonzero(correct)[0]]
        condition=targets==target_code
        late=condition.copy();late[:216]=False
        cm=np.array([((choices==o)&condition).sum() for o in offers])
        lm=np.array([((choices==o)&late).sum() for o in offers])
        out[i]=np.column_stack((
            correct,np.arange(3)==0,np.arange(3)==1,correct*(h["schedule"]=="blocked"),
            correct*(not old[i]),correct*h["half"],correct*i/47,
            np.log1p(count),np.log1p(distinct),np.log1p(query),last,ranks==0,ranks==1,
            np.log((prior+.5)/(len(choices)+1.5)),
            np.log((cm+.5)/(condition.sum()+1.5)),
            np.log((lm+.5)/(late.sum()+1.5)),choices[-1]==offers))
    return out,old


def build_pretest(root,inputs,paths):
    old,earlier,assets,structure,records,tests=inputs
    names={PurePosixPath(a["path"]).name for a in assets}
    by_path={a["path"]:i for i,a in enumerate(assets)}
    readers=[]
    for i in sorted(old):
        d=source_reader(paths[i],old[i],earlier[i],names,by_path,records[records[:,0]==i])
        if d is not None:
            readers.append(d)
    require(len(readers)==75,"complete source readers")
    prior=prior_manifest()["yqv33"]
    require((prior["size"],prior["sha256"])==AGGREGATES["yqv33"],"training summary lineage")
    eligible=reconcile(training_aggregate(download(prior,root)),readers)
    selected=[d for d in readers if d["file_index"] in eligible]
    groups=[h for d in selected for h in d["halves"]]
    # These features may use exposed training choices, never test choices.
    f=[feature_group(h) for h in groups]
    rec=np.concatenate([h["design"][288:] for h in groups])
    take=np.isin(tests["records"][:,0],eligible)
    require(rec.shape==(5760,10) and np.array_equal(rec,tests["records"][take]),"eligible prescore alignment")
    x=np.concatenate([a for a,b in f])
    studied=np.concatenate([b for a,b in f])
    schedule=np.repeat([int(h["schedule"]=="blocked") for h in groups],48)
    fold=structure[rec[:,4]]
    require(np.array_equal(np.bincount(fold),[2688,3072]) and np.isfinite(x).all(),"fold coverage")
    for z in (0,1):
        fit=rec[fold!=z];held=rec[fold==z]
        require(not set(fit[:,0])&set(held[:,0]) and not set(fit[:,4])&set(held[:,4]),
                "reader and target image disjoint")
        train_assets=set(records[np.isin(records[:,0],fit[:,0]),4])
        held_assets=set(records[np.isin(records[:,0],held[:,0]),4])
        require(len(train_assets)==len(held_assets)==96 and not train_assets&held_assets,
                "study and test assets disjoint")
    offer_codes=np.repeat(np.stack([h["offers"] for h in groups]),48,axis=0).astype(np.int32)
    require(offer_codes.shape==(5760,3),"frozen response-code mapping")
    return {"records":rec,"features":x,"scores":tests["scores"][take],"studied":studied,
            "blocked":schedule,"fold":fold,"eligible":eligible,"offer_codes":offer_codes},selected


def read_test_choices(paths,pretest,assets):
    # Test-only pass over exact pinned eligible files, never RT or training choices.
    rec=pretest["records"];codes=pretest["offer_codes"]
    y=np.full(len(rec),-1,np.int32)
    require(set(paths)==set(pretest["eligible"]),"eligible acquisition membership")
    for i,path in sorted(paths.items()):
        with path.open("rb") as f:
            lines=list(f)
        for j in np.flatnonzero(rec[:,0]==i):
            r=rec[j]
            tok=lines[int(r[3])].decode("utf-8-sig").split()
            require(len(tok)==12 and signature(tok)=="T" and
                    tok[9]==PurePosixPath(assets[r[4]]["path"]).name and ord(tok[9][0])-97==r[5],
                    "test locator and phase")
            selected_code,target,hit=(integer(tok[k]) for k in (5,6,7))
            offers=codes[j]
            pos=np.flatnonzero(offers==selected_code)
            expected=np.flatnonzero(r[7:10]==r[5])
            require(len(pos)==len(expected)==1 and target==offers[expected[0]]
                    and hit==int(selected_code==target),"test categorical choice/hit consistency")
            y[j]=pos[0]
    require(len(y)==5760 and np.all(y>=0),"eligible test coverage")
    return y


def acquire_eligible(root,old,eligible):
    files={m["public_file_id"]:m for m in manifest()}
    require(len(files)==77,"original DAT manifest")
    def one(i):
        i=int(i)
        v=old[i];m=files[v["public_file_id"]]
        try:
            require(v["complete_schedule"] and m["sha256"]==v["sha256"],"eligible DAT lineage")
            return i,download(m,root),None
        except Exception as exc:
            return i,None,source_error(m["public_file_id"],exc)
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=list(pool.map(one,eligible))
    return {i:path for i,path,err in data if err is None},[err for i,path,err in data if err is not None]
