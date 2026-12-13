"""Training-only source certification; no selected test fields and no model fitting."""
import csv
import hashlib
import itertools
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path, PurePosixPath

from contour_schema_headers import pin, SUBJECT, source_error, AGGREGATES
from contour_dat_format import manifest
from contour_dat_design import signature
from contour_learning_design import require
from contour_learning_linkage import load_design
from contour_raw_source import prior_manifest
from recognition_source_followup import download

ROOT=Path(__file__).parent
HEADER=ROOT/"results/contour-schema-headers/contour-schema-headers-20261212-03/source.json"
HEADER_BLOB="c32331a8829d8477d53e6f190e5adfabd65dab68"
TRAIN_ID="yqv33"
AGG_HEADER=("subject","block","schedule","cat_structure","mean_acc","mean_rt")
GROUPS=re.compile(r"^first\b.*?\bin groups\s+([0-9]+)\s*,\s*([0-9]+)\s+and\s+([0-9]+)\s*\.\s*second\s+are\s+([0-9]+)\s*,\s*([0-9]+)\s+and\s+([0-9]+)\b",re.I)


def pin_header():
    raw=HEADER.read_bytes()
    require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==HEADER_BLOB,"header blob")
    j=json.loads(raw)
    require(j["status"]=="HEADER_SCHEMA_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"] and not j["aggregate_errors"] and not j["dat_errors"]
            and j["dat_header_diagnostics"]["verified_files"]==77
            and j["dat_header_diagnostics"]["distinct_structure_subject_tokens"]==77,"header provenance")
    require(tuple(next(a for a in j["aggregate_schemas"] if a["id"]==TRAIN_ID)["masked_header"])==AGG_HEADER,
            "training aggregate schema")


def integer(x):
    require(re.fullmatch(r"[+-]?[0-9]+",x) is not None,"noninteger DAT field")
    return int(x)


def aggregate_int(x):
    require(re.fullmatch(r"[+-]?[0-9]+(?:\.0+)?",x.strip()) is not None,"noninteger aggregate key")
    return int(Decimal(x))


def decimal(x):
    require(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",x.strip()) is not None,
            "invalid aggregate number")
    v=Decimal(x)
    require(v.is_finite() and -24<=v.as_tuple().exponent<=12,"aggregate number bound")
    return v


def key_format(value):
    # Mask numeric identity components and arbitrary alphabetic runs.
    value=value.strip()
    words={"subject","subj","sub","participant","reader","s","p","block","b","high","low","hs","ls","h","l","interleaved","blocked"}
    return re.sub(r"[A-Za-z]+|[0-9]+",lambda m:
                  "#" if m.group().isdigit() else m.group().lower() if m.group().lower() in words else "@",
                  value)


def aggregate_key_diagnostics(path):
    counts={k:Counter() for k in AGG_HEADER[:4]}
    unique={k:set() for k in AGG_HEADER[:4]}
    failures=Counter()
    n=0
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f,strict=True)
        require(tuple(x.strip().lower() for x in next(reader))==AGG_HEADER,"training aggregate header")
        for row in reader:
            require(len(row)==6 and all(0<len(x)<=120 for x in row),"aggregate row width")
            n+=1
            require(n<=1000,"aggregate row count bound")
            for k,x in zip(AGG_HEADER[:4],row[:4]):
                counts[k][key_format(x)]+=1
                unique[k].add(x.strip())
                if k in ("subject","block"):
                    try: aggregate_int(x)
                    except ValueError: failures[k]+=1
    return {"rows":n,"key_formats":{k:dict(v) for k,v in counts.items()},
            "distinct_keys":{k:len(v) for k,v in unique.items()},
            "noninteger_key_rows":dict(failures)}


def aggregate_subject(value):
    value=value.strip()
    # Retain the explicit suffix partition; never join by bare subject alone.
    m=re.fullmatch(r"([0-9]+)_([A-Za-z]+)",value)
    require(m is not None,"aggregate subject suffix syntax")
    return int(m.group(1)),m.group(2)


def aggregate(path):
    rows=[]
    suffixes=defaultdict(set)
    identities=defaultdict(set)
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.reader(f,strict=True)
        require(tuple(x.strip().lower() for x in next(reader))==AGG_HEADER,"training aggregate header")
        for row in reader:
            require(len(row)==6 and all(0<len(x)<=120 for x in row),"aggregate row width")
            subject,block,schedule,structure,acc,rt=row
            a=decimal(acc)
            r=None if rt.strip().lower() in ("na","nan") else decimal(rt)
            require(0<=a<=100 and (r is None or r>=0),"training aggregate range")
            sid,suffix=aggregate_subject(subject)
            label=structure.strip()
            suffixes[label].add(suffix)
            identities[(sid,label)].add(subject.strip())
            rows.append((sid,aggregate_int(block),schedule.strip(),label,a,r))
            require(len(rows)<=1000,"aggregate row count bound")
    require(len(suffixes)==2 and all(len(v)==1 for v in suffixes.values())
            and len(set().union(*suffixes.values()))==2
            and all(len(v)==1 for v in identities.values()),"aggregate subject suffix partition")
    require(rows and len({x[:4] for x in rows})==len(rows),"unique training aggregate keys")
    return rows


def physical_records(path,names,old):
    subjects=[];groups=[];records=[];locators=[]
    complete=old["complete_schedule"]
    with path.open("rb") as f:
        for row,raw in enumerate(f):
            require(len(raw)<=8192,"DAT line bound")
            line=raw.decode("utf-8-sig").strip()
            tokens=line.split()
            if len(tokens)==12 and tokens[9] in names:
                ph=signature(tokens)
                require(ph in ("S","T"),"original phase signature")
                locators.append([row,tokens[9]])
                if not complete:
                    continue
                # The test branch never indexes selected response (5), hit (7) or RT (8).
                sub,condition,phase,trial,block,target=(integer(tokens[i]) for i in (0,1,2,3,4,6))
                selected,hit,rt=(integer(tokens[i]) for i in (5,7,8)) if ph=="S" else (None,None,None)
                records.append((ph,sub,condition,phase,trial,block,target,tokens[9],selected,hit,rt))
            elif not locators and line:
                m=SUBJECT.search(line)
                if m:
                    subjects.append(tuple(map(int,m.groups())))
                m=GROUPS.search(line)
                if m:
                    groups.append(tuple(map(int,m.groups())))
    require(hashlib.sha256(json.dumps(locators,separators=(",",":")).encode()).hexdigest()
            ==old["source_row_filename_sha256"],"exact filename locator digest")
    require(len(subjects)==1,"explicit subject header")
    return subjects[0],groups,records,len(locators)


def consecutive(values):
    return all(b==a+1 for a,b in zip(values,values[1:]))


def inspect(path,names,old):
    index=old["file_index"]
    (subject,condition),headers,records,count=physical_records(path,names,old)
    result={"file_index":index,"structure":old["structure"],"complete":old["complete_schedule"],"filename_rows":count}
    if not old["complete_schedule"]:
        return result,None
    checks=Counter()
    require(count==672 and "".join(r[0] for r in records)=="S"*288+"T"*48+"S"*288+"T"*48,"frozen phase order")
    checks["subject_header_match"]=int(all(r[1]==subject for r in records))
    checks["condition_header_match"]=int(all(r[2]==condition for r in records))
    phase_codes={p:sorted({r[3] for r in records if r[0]==p}) for p in ("S","T")}
    checks["disjoint_single_phase_codes"]=int(all(len(v)==1 for v in phase_codes.values())
                                            and phase_codes["S"]!=phase_codes["T"])
    halves=[]
    for h in range(2):
        rows=records[336*h:336*(h+1)]
        study,test=rows[:288],rows[288:]
        cats={ord(r[7][0])-97 for r in study}
        target={r[6] for r in study}
        pairs={(ord(r[7][0])-97,r[6]) for r in rows}
        bijective=(len(cats)==len(target)==len(pairs)==3 and
                   {ord(r[7][0])-97 for r in test}==cats and {r[6] for r in test}==target)
        checks["stable_target_bijection_halves"]+=int(bijective)
        checks["valid_offered_responses"]+=sum(r[8] in target for r in study)
        checks["exact_hit_equivalence"]+=sum(r[9] in (0,1) and r[9]==int(r[8]==r[6]) for r in study)
        checks["nonnegative_rt"]+=sum(r[10]>=0 for r in study)
        checks["wrong_selected_differs"]+=sum(r[8]!=r[6] for r in study)
        blocks=[]
        adjacency=0
        for b in range(4):
            part=study[72*b:72*(b+1)]
            codes={r[5] for r in part}
            checks["constant_study_block"]+=int(len(codes)==1)
            checks["ordered_study_trials"]+=int(consecutive([r[4] for r in part]))
            adjacency+=sum(a[7][0]==b_[7][0] for a,b_ in zip(part,part[1:]))
            hits=sum(r[9]==1 for r in part)
            blocks.append({"index":b,"raw":part[0][5],"hits":hits,
                           "rt_all":sum(r[10] for r in part),
                           "rt_correct":sum(r[10] for r in part if r[9]==1)})
        checks["ordered_study_blocks"]+=int(consecutive([b["raw"] for b in blocks]))
        checks["constant_test_block"]+=int(len({r[5] for r in test})==1)
        checks["ordered_test_trials"]+=int(consecutive([r[4] for r in test]))
        schedule="interleaved" if 48<=adjacency<=72 else "blocked" if 200<=adjacency<=236 else None
        halves.append({"half":h,"cats":cats,"target":target,"schedule":schedule,"blocks":blocks,
                       "target_pairs":sorted(pairs)})
    checks["disjoint_category_partitions"]=int(len(halves[0]["cats"]|halves[1]["cats"])==6)
    checks["paired_schedule"]=int({h["schedule"] for h in halves}=={"interleaved","blocked"})
    offsets=[]
    if len(headers)==1:
        for offset in (0,1):
            if all({x-offset for x in headers[0][3*h:3*(h+1)]}==halves[h]["cats"] for h in range(2)):
                offsets.append(offset)
    result["checks"]=dict(checks)
    result["phase_codes"]=phase_codes
    result["group_number_offsets"]=offsets
    expected={"subject_header_match":1,"condition_header_match":1,"disjoint_single_phase_codes":1,
              "stable_target_bijection_halves":2,"valid_offered_responses":576,"exact_hit_equivalence":576,
              "nonnegative_rt":576,"constant_study_block":8,"ordered_study_trials":8,"ordered_study_blocks":2,
              "constant_test_block":2,"ordered_test_trials":2,"disjoint_category_partitions":1,"paired_schedule":1}
    result["layout_checks_pass"]=all(checks[k]==v for k,v in expected.items()) and bool(offsets)
    data={"file_index":index,"subject":subject,"structure":old["structure"],"halves":halves,
          "eligible":all(100*sum(b["hits"] for b in h["blocks"])>=34*288 for h in halves)}
    return result,data


def options(values,labels,aliases):
    unique=sorted(set(values))
    if len(unique)!=2:
        return []
    norm=lambda x:re.sub(r"[\s_-]+","",x.lower())
    mapped=[aliases.get(norm(x)) for x in unique]
    if set(mapped)==set(labels):
        return [dict(zip(unique,mapped))]
    if all(re.fullmatch(r"[+-]?[0-9]+(?:\.0+)?",x) for x in unique):
        return [dict(zip(unique,p)) for p in itertools.permutations(labels)]
    return []


def close_printed(value,prediction,accuracy_scale=None):
    tolerance=Decimal(1).scaleb(value.as_tuple().exponent)/2
    if accuracy_scale is not None:
        # Never match two distinct integer hit counts merely because of coarse rounding.
        tolerance=min(tolerance,Decimal(accuracy_scale)/144-Decimal("1e-15"))
    return abs(value-prediction)<=tolerance


def reconcile(rows,readers):
    schedules=options([r[2] for r in rows],("blocked","interleaved"),
                      {"blocked":"blocked","block":"blocked","interleaved":"interleaved","interleave":"interleaved"})
    structures=options([r[3] for r in rows],("high","low"),
                       {"high":"high","highsim":"high","highsimilarity":"high",
                        "low":"low","lowsim":"low","lowsimilarity":"low"})
    summary={"aggregate_rows":len(rows),"schedule_mapping_options":len(schedules),
             "structure_mapping_options":len(structures),"complete_membership_candidates":0,
             "best_accuracy_matching_rows":0,"unique_accuracy_mappings":0}
    good={}
    for sm,hm,number in itertools.product(schedules,structures,("raw","zero","one")):
        lookup={}
        collision=False
        for d in readers:
            for h in d["halves"]:
                for b in h["blocks"]:
                    block=b["raw"] if number=="raw" else b["index"]+(number=="one")
                    key=(d["subject"],block,h["schedule"],d["structure"])
                    if key in lookup:
                        collision=True
                    lookup[key]=(d,h,b)
        if collision:
            continue
        matched=[]
        for subject,block,schedule,structure,acc,rt in rows:
            match=lookup.get((subject,block,sm[schedule],hm[structure]))
            if match is None:
                break
            matched.append(match)
        if len(matched)!=len(rows):
            continue
        counts=Counter(d["file_index"] for d,h,b in matched)
        if any(v!=8 for v in counts.values()):
            continue
        summary["complete_membership_candidates"]+=1
        identity=tuple((d["file_index"],h["half"],b["index"]) for d,h,b in matched)
        for scale in (1,100):
            n=sum(close_printed(r[4],Decimal(b["hits"]*scale)/72,scale)
                  for r,(_,_,b) in zip(rows,matched))
            summary["best_accuracy_matching_rows"]=max(summary["best_accuracy_matching_rows"],n)
            if n==len(rows):
                good[(identity,scale)]=(matched,counts,scale)
    summary["unique_accuracy_mappings"]=len(good)
    if len(good)!=1:
        return summary,None
    matched,counts,scale=next(iter(good.values()))
    summary["verified_aggregate_readers"]=len(counts)
    summary["accuracy_unit"]="fraction" if scale==1 else "percent"
    rt={}
    for kind,unit in itertools.product(("all","correct"),("ms","seconds")):
        count=0
        for row,(_,_,b) in zip(rows,matched):
            n=72 if kind=="all" else b["hits"]
            if n and row[5] is not None:
                pred=Decimal(b["rt_"+kind])/n/(1000 if unit=="seconds" else 1)
                count+=close_printed(row[5],pred)
        rt[kind+"_"+unit]=count
    summary["rt_matching_rows_by_predeclared_mean"]=rt
    summary["explicit_missing_rt_rows"]=sum(r[5] is None for r in rows)
    eligible={d["file_index"] for d in readers if d["eligible"]}
    author=set(counts)
    summary.update(criterion_eligible_count=len(eligible),author_summary_readers=len(author),
                   criterion_missing_from_author=len(eligible-author),
                   author_not_criterion_eligible=len(author-eligible),
                   exact_eligibility_membership=eligible==author)
    return summary,eligible


def main(dest):
    report={"status":"TRAINING_SCHEMA_INCOMPLETE","human_outcome_values_read":False,
            "training_outcome_values_read":False,"test_outcome_values_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,
            "response_semantics_certified":False,"offer_set_semantics_certified":False,
            "chronological_order_certified":False,"reader_eligibility_verified":False,
            "source_files":[],"source_errors":[]}
    try:
        frozen=pin();pin_header()
        old={x["public_file_id"]:x for x in frozen["source_files"]}
        files=manifest()
        require(len(files)==len(old)==77 and set(old)=={m["public_file_id"] for m in files},"exact source membership")
        prior=prior_manifest()[TRAIN_ID]
        require((prior["size"],prior["sha256"])==AGGREGATES[TRAIN_ID],"aggregate source hash")
        names={PurePosixPath(a["path"]).name for a in load_design()["assets"]}
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            agpath=download(prior,root)
            report["human_outcome_values_read"]=report["training_outcome_values_read"]=True
            report["aggregate_key_diagnostics"]=aggregate_key_diagnostics(agpath)
            try:
                ar=aggregate(agpath)
            except ValueError as exc:
                ar=None
                allowed={"noninteger aggregate key","invalid aggregate number","aggregate number bound","training aggregate range","unique training aggregate keys","aggregate subject suffix syntax","aggregate subject suffix partition"}
                report["aggregate_parse_error"]=str(exc) if str(exc) in allowed else "aggregate parser rejected data"
            def one(m):
                ident=m["public_file_id"]
                try:
                    require(m["sha256"]==old[ident]["sha256"],"original file lineage")
                    return inspect(download(m,root),names,old[ident]),None
                except Exception as exc:
                    err=source_error(ident,exc)
                    if isinstance(exc,ValueError) and str(exc) in ("original file lineage","DAT line bound","original phase signature","noninteger DAT field","exact filename locator digest","explicit subject header","frozen phase order"):
                        err["check"]=str(exc)
                    return None,err
            with ThreadPoolExecutor(max_workers=4) as pool:
                done=list(pool.map(one,files))
        report["source_errors"]=[err for v,err in done if err is not None]
        entries=[v for v,err in done if err is None]
        report["source_files"]=[r for r,d in entries]
        readers=[d for r,d in entries if d is not None]
        complete=[r for r,d in entries if d is not None]
        offsets=set.intersection(*(set(x["group_number_offsets"]) for x in complete)) if complete else set()
        codes={tuple((k,tuple(v)) for k,v in x["phase_codes"].items()) for x in complete}
        layout=not report["source_errors"] and len(entries)==77 and len(readers)==75 and all(r["layout_checks_pass"] for r in complete)
        summary,eligible=reconcile(ar,readers) if ar is not None else ({"status":"AGGREGATE_KEY_UNRESOLVED"},None)
        report["training_summary"]=summary
        report["layout"]={"complete_files":len(readers),"all_layout_checks":layout,
                          "unique_group_offsets":sorted(offsets),"phase_code_layouts":len(codes),
                          "complete_files_with_wrong_training_choices":sum(r["checks"]["wrong_selected_differs"]>0 for r in complete)}
        certified=layout and len(offsets)==len(codes)==1 and all(r["checks"]["wrong_selected_differs"]>0 for r in complete) and eligible is not None
        # Original full gate remains unchanged. These report only the already
        # required checks, not an alternative admission.
        report["negative_training_rt_count"]=sum(576-r["checks"]["nonnegative_rt"] for r in complete)
        report["response_semantics_certified"]=bool(certified)
        report["offer_set_semantics_certified"]=bool(certified)
        report["chronological_order_certified"]=bool(certified)
        report["reader_eligibility_verified"]=bool(certified and summary["exact_eligibility_membership"])
        if certified:
            report["eligible_file_indices"]=sorted(eligible)
            report["status"]="TRAINING_SCHEMA_CERTIFIED"
        else:
            report["status"]="TRAINING_SCHEMA_DIAGNOSTIC_ONLY"
    except Exception as exc:
        report["exception"]=type(exc).__name__
        if isinstance(exc,ValueError) and str(exc) in ("header blob","header provenance","training aggregate schema",
            "exact source membership","aggregate source hash","training aggregate header","aggregate row width",
            "invalid aggregate number","aggregate number bound","training aggregate range","aggregate row count bound",
            "unique training aggregate keys","noninteger aggregate key"):
            report["check"]=str(exc)
    Path(dest).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(sys.argv[1])
