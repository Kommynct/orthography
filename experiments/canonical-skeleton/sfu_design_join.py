"""Source-only SFU category maps, join coverage and original CSV headers."""
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath

from sfu_archive_design import ROOT,PRIOR,HEADERS,RemoteZip,fetch_file,project,DESIGN,GAZE,int_label,label,numeric
MANIFEST=ROOT/"results/recognition-source/recognition-source-sfu-20261212-02/source.json"
CATEGORIES=("A1","A2","B1","B2")
PAPER_URLS=("https://www.sfu.ca/content/dam/sfu/cogscilab/pdfs/dolguikh2019time_on_feedback.pdf",
            "https://escholarship.org/content/qt7kt323jq/qt7kt323jq.pdf")
def load_design(path):
    groups=defaultdict(dict)
    for subject,t,*v in project(path,DESIGN):
        x=tuple(int(numeric(w)) for w in v[:3])
        if any(numeric(w)!=a or a not in (0,1) for a,w in zip(x,v[:3])):raise ValueError("not binary")
        cat=label(v[3]);condition=int(round(numeric(v[4])/1000))
        trial=int_label(t)
        # Source timing is measured, not assigned. Preserve all rounded codes.
        # The author analysis window is first 144 recorded trials.
        if cat not in CATEGORIES:raise ValueError("unexpected category")
        if trial<=144 and condition not in (1,9):raise ValueError("unexpected prefix timing code")
        if trial<1 or trial in groups[subject]:raise ValueError("trial uniqueness")
        groups[subject][trial]=(x,cat,condition)
    return groups
def exact_maps(groups):
    mapping=defaultdict(set);conditions=Counter();gaps=Counter();block_patterns=Counter();rows=0;first144=0
    timing_prefix=Counter();timing_tail=Counter();prefix_conditions=Counter();complete_prefix=Counter();tail_mapping=defaultdict(set)
    for g in groups.values():
        t=sorted(g);rows+=len(t);first144+=sum(n<=144 for n in t)
        cond={v[2] for v in g.values()}
        conditions[",".join(map(str,sorted(cond)))]+=1
        gaps[(t[0],t[-1]-t[0]+1-len(t))]+=1
        prefix={n:v for n,v in g.items() if n<=144}
        prefix_cond={v[2] for v in prefix.values()}
        prefix_conditions[",".join(map(str,sorted(prefix_cond)))]+=1
        if set(range(1,145)).issubset(prefix):complete_prefix[",".join(map(str,sorted(prefix_cond)))]+=1
        for n,(x,y,c) in g.items():
            if n<=144:
                mapping[x].add(y);timing_prefix[c]+=1
            else:
                tail_mapping[x].add(y);timing_tail[c]+=1
        for a in range(1,max(t)+1,24):
            wanted=set(range(a,a+24))
            if not wanted.issubset(g):continue
            hist=Counter(g[i][0] for i in wanted)
            block_patterns[tuple(sorted(hist.values()))]+=1
    if len(mapping)!=8 or any(len(s)!=1 for s in mapping.values()):raise ValueError("nonconstant feature map")
    m={x:next(iter(s)) for x,s in mapping.items()}
    relevance={}
    for x,c in sorted(m.items()):
        relevance["".join(map(str,x))]=[i+1 for i in range(3) if m[tuple(1-v if k==i else v for k,v in enumerate(x))]!=c]
    return {"groups":len(groups),"rows":rows,"first144_recorded_rows":first144,"condition_group_hist":dict(conditions),
            "prefix_condition_group_hist":dict(prefix_conditions),"complete_prefix_condition_group_hist":dict(complete_prefix),
            "prefix_timing_counts":dict(timing_prefix),"tail_timing_counts":dict(timing_tail),
            "tail_feature_to_category_sets":{"".join(map(str,k)):sorted(v) for k,v in sorted(tail_mapping.items())},
            "start_and_missing_between_hist":[{"start":k[0],"gaps":k[1],"groups":v} for k,v in sorted(gaps.items())],
            "complete_24_trial_block_patterns":[{"counts":list(k),"blocks":v} for k,v in block_patterns.most_common(20)],
            "feature_to_category":{"".join(map(str,k)):v for k,v in sorted(m.items())},"local_relevant_feature_indices":relevance}

def gaze_join(path,design):
    result={};seen={k:{} for k in design}
    rows=Counter();mismatch=Counter();unmatched=Counter()
    for experiment,subject,trial,phase,target in project(path,GAZE):
        e=label(experiment);t=int_label(trial);ph=int_label(phase);cat=label(target)
        if e not in design or ph not in (1,2,4):raise ValueError("unexpected gaze experiment or phase")
        key=(subject,t);rows[e]+=1
        g=design[e].get(subject,{}).get(t)
        if g is None:unmatched[(e,key)]+=1;continue
        if g[1]!=cat:mismatch[(e,key)]+=1;continue
        seen[e].setdefault(key,set()).add(ph)
    for e,g in design.items():
        keys={(subject,t) for subject,v in g.items() for t in v}
        joined=seen[e];bad={key for exp,key in mismatch if exp==e}
        # A conflicting key is not admitted, even if other fixation rows agree.
        matched=set(joined)-bad
        cov=Counter();condition=Counter();prefix=Counter()
        for s,t in keys:
            phase=joined.get((s,t),set()) if (s,t) in matched else set()
            pat=",".join(map(str,sorted(phase))) or "none"
            cov[pat]+=1
            c=g[s][t][2];condition[(c,pat)]+=1
            if t<=144:prefix[(c,pat)]+=1
        result[e]={"fixation_rows":rows[e],"trial_keys":len(keys),"matching_keys":len(matched),
                   "mismatched_target_keys":len(bad),"mismatched_target_rows":sum(n for (exp,_),n in mismatch.items() if exp==e),
                   "unmatched_gaze_keys":sum(exp==e for exp,_ in unmatched),
                   "unmatched_gaze_rows":sum(n for (exp,_),n in unmatched.items() if exp==e),
                   "phase_coverage":dict(cov),
                   "condition_phase_coverage":[{"condition":c,"phases":pat,"n":n} for (c,pat),n in sorted(condition.items())],
                   "first144_condition_phase_coverage":[{"condition":c,"phases":pat,"n":n} for (c,pat),n in sorted(prefix.items())]}
    return result

def archive_headers(a):
    # CSV archives only. Central directories were already recovered.
    if a["extension_counts"]!={".csv":3}:return {"item":a["item"],"status":"SKIP_NON_CSV_ARCHIVE"}
    r=RemoteZip(a["url"],a["content_length"],a["etag"])
    out=[]
    with zipfile.ZipFile(r) as z:
        for m in z.infolist():
            if m.is_dir():continue
            name=PurePosixPath(m.filename).name
            if not re.fullmatch(r"[A-Za-z0-9_. -]{1,120}\.csv",name,re.I):raise ValueError("member name not source table")
            if m.flag_bits&1:raise ValueError("encrypted table")
            with z.open(m) as f:
                line=f.readline(65537)
            if len(line)>65536 or not line.endswith(b"\n"):raise ValueError("header bound")
            h=next(csv.reader([line.decode("utf-8-sig").rstrip("\r\n")]))
            # Restrict to table-schema strings, not data rows or private identifiers.
            if not h or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ .()/-]{0,99}",x) for x in h):
                raise ValueError("not a recognized textual header")
            out.append({"member":name,"crc32":f"{m.CRC:08x}","bytes":m.file_size,
                        "compressed_bytes":m.compress_size,"header":h,"participant_rows_interpreted":0})
    return {"item":a["item"],"status":"HEADERS_ONLY","range_bytes":r.transferred,
            "full_archive_sha256":None,"members":out}
def paper_method(tmp):
    # Explicit original author-hosted proceedings paper; methods only, no participant data.
    if not shutil.which("pdftotext"):
        return {"status":"PDF_TEXT_EXTRACTOR_UNAVAILABLE"}
    for url in PAPER_URLS:
        p=tmp/"methods.pdf"
        try:
            n,sha=fetch_file(url,p,10*1024*1024)
            if p.read_bytes()[:5]!=b"%PDF-":raise ValueError("not PDF")
            text=subprocess.check_output(["pdftotext","-layout",str(p),"-"],timeout=30).decode("utf-8","replace")
            # Only locate methods-related statements, no full article export.
            lines=text.splitlines();selected=[]
            pattern=re.compile(r"(?:method|procedure|stimuli|categor[yies]+ structure|correct (?:category|answer|response)|feedback (?:phase|screen|duration)|1 second|9 second|24 trials|264 trials|gamepad|button|blocks of|features were)",re.I)
            for i,line in enumerate(lines):
                if pattern.search(line):
                    selected.append({"line":i+1,"text":line.strip()[:200]})
            return {"status":"METHOD_TEXT_LOCATORS","url":url,"bytes":n,"sha256":sha,
                    "lines":selected[:75],"visual_layout_unverified":True}
        except (OSError,ValueError,subprocess.SubprocessError):continue
        finally:p.unlink(missing_ok=True)
    return {"status":"PAPER_TEXT_UNAVAILABLE"}
def main(out):
    p1=json.loads(PRIOR.read_text());p2=json.loads(MANIFEST.read_text())
    obj={"status":"SOURCE_ONLY","protected_access":False,"response_values_interpreted":False,
         "gaze_durations_or_locations_interpreted":False,"independent_witness":False,"archive_headers":[]}
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);design={}
        for i in range(2):
            f=p1["files"][i];p=tmp/f"trial{i}.csv";fetch_file(f["url"],p,f["bytes"],f["bytes"],f["sha256"])
            design[f"Feedback{i+2}"]=load_design(p)
        obj["maps"]={e:exact_maps(g) for e,g in design.items()}
        f=p1["files"][2];p=tmp/"gaze.csv";fetch_file(f["url"],p,f["bytes"],f["bytes"],f["sha256"])
        obj["join"]=gaze_join(p,design)
        for a in p2["archives"]:
            try:obj["archive_headers"].append(archive_headers(a))
            except (ValueError,OSError,zipfile.BadZipFile,csv.Error) as e:
                obj["archive_headers"].append({"item":a["item"],"status":"FAILED","reason":str(e)})
        obj["method_source"]=paper_method(tmp)
    Path(out).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
