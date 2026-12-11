"""Yeaton/Grainger source and schedule-only audit; no human choices interpreted."""
import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import tempfile

from rtnet_source_audit import download

SOURCES = {
    "1A": ("84sn7",13125521,"d21c5efffd534dc724b583be1c730bf95210b66c228ce7ed844652c5df867277"),
    "1B": ("ptdjq",13451565,"a2dca121176c0dde7eb9b5fab2c47f23035d8eab4782a98639e2c46b08e78912"),
    "2": ("s93yz",13094832,"710f998c166505c2a37ffec155d7e69bce966021b23b688d11ef45b0585013e3"),
    "3": ("xfhvr",6792928,"2f2586c5f1569d8291a12acbe06e1c2ec12161963fb8b815d9dd411bef29d7bc"),
}
STRINGS=("8q9ju",600,"9c2422286ea05df2feaf6b58c09f1740a70f8f5d199c64d5a7033b30b2ceb3f6")
FIELDS=("completed","exp_subject_id","Task_Name","Block_Nr","Trial_Nr","Trial_Id",
        "Condition_Id","cueChar","StimExpeSelected","xVal")
TASKS={
    "1A": {"fixPre","fixPost","varPre","varPost"},
    "1B": {"fixPre","fixPost","varPre","varPost"},
    "2": {"fixOrd","varOrd","fixMask","varMask"},
    "3": {"fixMask_long","varMask_long"},
}
ALL_TASKS=set().union(*TASKS.values())
LETTERS=set("BCDFGHKLMNPRST")
OFFSETS={400:0,370:-2,430:2,343:-4,344:-4,456:4,457:4}

def integer(x):
    v=float(x)
    if not v.is_integer(): raise ValueError("nonintegral schedule field")
    return int(v)

def target_position(exp,cue,condition_id):
    # Independently express the author-published position assignment.
    if exp=="3":
        if cue in ("pos1","pos5","pos5b","pos9b"): return 1
        if cue in ("pos2","pos6","pos10"): return 2
        if cue in ("pos3","pos7","pos11"): return 3
        if cue in ("pos4","pos8","pos12"): return 4
        if cue in ("pos9","pos5a","pos9a","pos13"): return 5
    else:
        if cue=="pos2": return 2
        if cue=="pos3": return 3
        if cue=="pos4": return 4
    return integer(condition_id)

def cue_consistent(exp,cue,pos,offset):
    if not 1<=pos<=5: return False
    m=re.fullmatch(r"pos(\d+)([ab]?)",cue)
    if not m: return False
    n=int(m[1])
    if exp!="3": return not m[2] and n==pos
    if n!=pos+offset+4: return False
    suffix=m[2]
    if suffix:
        return (n,offset,pos,suffix) in ((5,-4,5,"a"),(5,0,1,"b"),
                                          (9,0,5,"a"),(9,4,1,"b"))
    return True

def stimulus_strings(path):
    s=[x.strip() for x in path.read_text(encoding="utf-8-sig").split(",") if x.strip()]
    if (len(s)!=100 or len(set(s))!=100 or any(len(x)!=5 or len(set(x))!=5 for x in s)
        or set("".join(s))!=LETTERS):
        raise ValueError("pinned string schedule mismatch")
    return set(s)

def design_rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rdr=csv.reader(f)
        header=next(rdr)
        if len(header)!=len(set(header)) or not set(FIELDS).issubset(header) or "subjectInput" not in header:
            raise ValueError("unexpected Yeaton source header")
        yield header
        ix=[header.index(k) for k in FIELDS]
        for row in rdr:
            if len(row)!=len(header):
                raise ValueError("malformed Yeaton source row")
            # Project design fields only. Do not parse responses or demographics.
            yield tuple(row[i] for i in ix)

def audit_experiment(exp,path,strings):
    rows=design_rows(path)
    header=next(rows)
    counts=Counter(); issues=Counter(); participants=Counter(); all_subjects=set()
    tasks=Counter(); positions=Counter(); displacements=Counter(); cells=Counter()
    targets=Counter(); strings_seen=set(); trial_keys=set(); string_ids=defaultdict(set)
    reader_strings=defaultdict(set)
    for completed,subject,task,block,trial,trial_id,cid,cue,string,x in rows:
        counts["archive_rows"]+=1
        if completed!="yes":
            counts["not_completed"]+=1
            continue
        if not string:
            counts["empty_stimulus"]+=1
            continue
        if exp=="3" and trial_id=="101":
            counts["undefined_trial_101"]+=1
            continue
        if task not in ALL_TASKS:
            counts["nonexperimental_task"]+=1
            continue
        counts["selected_design_rows"]+=1
        if task not in TASKS[exp]:
            issues["unexpected_task_for_experiment"]+=1
            continue
        if not subject:
            issues["missing_reader_id"]+=1
            continue
        all_subjects.add(subject)
        if string not in strings:
            issues["string_not_in_pinned_schedule"]+=1
            continue
        try:
            offset=OFFSETS[integer(x)]
            pos=target_position(exp,cue,cid)
            key=(subject,integer(block),integer(trial))
            tid=integer(trial_id)
        except (KeyError,ValueError,OverflowError):
            issues["unrecognized_numeric_design"]+=1
            continue
        if task.startswith("fix") and offset!=0:
            issues["fixed_displacement_mismatch"]+=1
        if abs(offset) not in (0,2 if exp=="1A" else 4):
            issues["experiment_displacement_mismatch"]+=1
        if not cue_consistent(exp,cue,pos,offset):
            issues["cue_position_mismatch"]+=1
            continue
        if key in trial_keys: issues["duplicate_trial_key"]+=1
        trial_keys.add(key)
        participants[subject]+=1
        reader_strings[subject].add(string)
        tasks[task]+=1
        positions[pos]+=1
        displacements[offset]+=1
        cells[(task,pos,offset)]+=1
        targets[string[pos-1]]+=1
        strings_seen.add(string)
        string_ids[tid].add(string)
        counts["valid_design_rows"]+=1
    result={"header":header,"projected_fields":list(FIELDS),"counts":dict(counts),
            "issues":dict(issues),"readers":len(participants),
            "reader_trial_count_histogram":dict(Counter(participants.values())),
            "reader_string_count_histogram":dict(Counter(map(len,reader_strings.values()))),
            "tasks":dict(tasks),"target_positions":dict(positions),"displacements":dict(displacements),
            "design_cells":[{"task":t,"position":p,"displacement":d,"n":n}
                            for (t,p,d),n in sorted(cells.items())],
            "target_letters":dict(targets),"unique_strings":len(strings_seen),
            "trial_id_string_count_histogram":dict(Counter(map(len,string_ids.values()))),
            "exact_design_verified":not issues and counts["valid_design_rows"]==counts["selected_design_rows"]
                    and len(strings_seen)==100 and len(participants)>0}
    return result,all_subjects

def main(output):
    result={"status":"YEATON_SCHEDULE_ONLY_DEVELOPMENT","participant_response_values_examined":False,
            "demographics_examined":False,"protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,"author_commit":"589f28ad2779e6ba18db8fa1f5c70cf9774aaaaa",
            "sources":{},"experiments":{}}
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        path,result["sources"]["strings"]=download(root,"strings",*STRINGS)
        strings=stimulus_strings(path)
        ids={}
        for exp,spec in SOURCES.items():
            path,result["sources"][exp]=download(root,"exp"+exp,*spec)
            result["experiments"][exp],ids[exp]=audit_experiment(exp,path,strings)
        names=list(ids)
        result["reader_identifier_overlap"]={a+"-"+b:len(ids[a]&ids[b])
            for i,a in enumerate(names) for b in names[i+1:]}
        result["all_designs_verified"]=all(d["exact_design_verified"] for d in result["experiments"].values())
        result["limitations"]=["Identifier overlap is not proof of cohort overlap or independence.",
            "Intended CSS font is not exact deployed glyph geometry.",
            "Free typed letter response, not a displayed choice list.",
            "Raw response schema and invalid/omission domain not yet decoded."]
    out=Path(output)
    out.write_text(json.dumps(result,indent=2)+"\n")
    print("YEATON_DESIGN",json.dumps({k:{n:v[n] for n in ("counts","issues","readers","unique_strings","exact_design_verified")}
                                       for k,v in result["experiments"].items()}))
    print("RESULT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
