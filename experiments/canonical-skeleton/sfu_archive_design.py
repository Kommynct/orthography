"""Bounded public SFU archive inventory and design-only projections."""
import csv
import hashlib
import io
import json
import math
import re
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from sfu_feature_source import request, header_only

ROOT=Path(__file__).parent
PRIOR=ROOT/"results/recognition-source/recognition-source-sfu-20261212-01/source.json"
MAX_FULL=64*1024*1024
MAX_RANGE=8*1024*1024
MAX_ENTRIES=20000
HEADERS={"User-Agent":"orthography-public-source-audit/1","Accept-Encoding":"identity"}
KNOWN={"triallvl.mat","explvl.mat","fixlvl.mat","triallvl.csv","explvl.csv","fixlvl.csv",
       "triallvl.txt","explvl.txt","fixlvl.txt","readme","readme.txt","readme.md"}
DESIGN=("Subject","TrialID","Feature1Value","Feature2Value","Feature3Value","CorrectResponse","FeedbackRT")
GAZE=("ExperimentName","Subject","Trial","TrialPhase","CorrectCategory")

class RemoteZip:
    def __init__(self,url,size,etag):
        self.url=url;self.size=size;self.etag=etag;self.pos=0;self.transferred=0;self.calls=0
    def tell(self):return self.pos
    def seekable(self):return True
    def seek(self,offset,whence=0):
        p=offset if whence==0 else self.pos+offset if whence==1 else self.size+offset if whence==2 else -1
        if p<0:raise OSError("negative seek")
        self.pos=p;return p
    def read(self,n=-1):
        n=self.size-self.pos if n<0 else min(n,self.size-self.pos)
        if n<=0:return b""
        if self.calls>=64 or self.transferred+n>MAX_RANGE:raise ValueError("range transfer bound")
        start=self.pos;end=start+n-1
        h=dict(HEADERS,Range=f"bytes={start}-{end}")
        if self.etag and not self.etag.startswith("W/"):h["If-Match"]=self.etag
        with urllib.request.urlopen(urllib.request.Request(self.url,headers=h),timeout=30) as f:
            if f.status!=206 or f.headers.get("Content-Range")!=f"bytes {start}-{end}/{self.size}":
                raise ValueError("range unsupported or inconsistent")
            if self.etag and f.headers.get("ETag") and f.headers["ETag"]!=self.etag:
                raise ValueError("archive version changed")
            b=f.read(n+1)
        if len(b)!=n:raise ValueError("range length mismatch")
        self.pos+=n;self.transferred+=n;self.calls+=1
        return b

def fetch_file(url,path,limit,expected_size=None,expected_sha=None):
    sha=hashlib.sha256();n=0
    with request(url) as r,path.open("wb") as f:
        while b:=r.read(1<<20):
            n+=len(b)
            if n>limit:raise ValueError("download limit")
            sha.update(b);f.write(b)
    if expected_size is not None and expected_size!=n:raise ValueError("download size mismatch")
    if expected_sha is not None and expected_sha!=sha.hexdigest():raise ValueError("download hash mismatch")
    return n,sha.hexdigest()

def archive_index(z):
    rows=z.infolist()
    if len(rows)>MAX_ENTRIES:raise ValueError("zip member bound")
    counts=Counter();known=[];other_mat=Counter();parents=Counter();unsafe=0
    for e in rows:
        if e.is_dir():continue
        p=PurePosixPath(e.filename)
        if p.is_absolute() or ".." in p.parts or "\\" in e.filename:
            unsafe+=1;continue
        name=p.name.lower();suffix=p.suffix.lower() or "(none)"
        counts[suffix]+=1
        if name in KNOWN:
            # Retain only public experiment labels, not participant-derived names.
            groups=[v for v in p.parts[:-1] if re.fullmatch(r"(?i)(?:asset|5to1|sato[24]?|sshrcif|oris[234]?|exp(?:eriment)?[ _-]?[0-9]+|data|code|analysis)",v)]
            known.append({"parent_labels":groups,"file":name,"bytes":e.file_size,"compressed_bytes":e.compress_size,
                          "crc32":f"{e.CRC:08x}","encrypted":bool(e.flag_bits&1)})
        elif suffix==".mat":
            other_mat["unclassified_mat"]+=1
        if suffix in (".png",".jpg",".jpeg",".bmp",".tif",".tiff",".svg"):
            parents["image_members"]+=1
        if suffix in (".m",".r",".py",".js",".p",".psyexp"):
            parents["code_members"]+=1
    return {"member_count":len(rows),"extension_counts":dict(counts),"known_members":known[:150],
            "known_member_count":len(known),"other_mat":dict(other_mat),"asset_code_counts":dict(parents),
            "unsafe_paths":unsafe,"uncompressed_bytes":sum(e.file_size for e in rows),"members_opened":0}

def archive_audit(item,tmp):
    url=item["file_links"][0];ans={"item":item["item"],"url":url}
    size=None;etag=None
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS,method="HEAD"),timeout=25) as f:
            size=int(f.headers["Content-Length"]) if f.headers.get("Content-Length") else None
            etag=f.headers.get("ETag")
            ans.update({"head_status":f.status,"content_length":size,"etag":etag,
                        "accept_ranges":f.headers.get("Accept-Ranges"),"last_modified":f.headers.get("Last-Modified")})
    except (OSError,ValueError) as e:ans["head_error"]=type(e).__name__
    if size and size>0:
        try:
            r=RemoteZip(url,size,etag)
            with zipfile.ZipFile(r) as z:ans.update(archive_index(z))
            ans.update({"mode":"central_directory_range","range_bytes":r.transferred,"range_calls":r.calls,
                        "full_sha256":None})
            return ans
        except (OSError,ValueError,zipfile.BadZipFile) as e:ans["range_error"]=str(e)
    if size is not None and size>MAX_FULL:
        ans["mode"]="metadata_only_over_bound";return ans
    p=tmp/f'{item["item"]}.zip'
    try:
        n,sha=fetch_file(url,p,MAX_FULL,size)
        with zipfile.ZipFile(p) as z:ans.update(archive_index(z))
        ans.update({"mode":"bounded_full","downloaded_bytes":n,"full_sha256":sha})
    except (OSError,ValueError,zipfile.BadZipFile) as e:
        ans.update({"mode":"unavailable","error":str(e)})
    finally:p.unlink(missing_ok=True)
    return ans

def label(v):
    v=v.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.+-]{1,20}",v):raise ValueError("unrecognized design label")
    return v
def int_label(v):
    a=float(v)
    if not math.isfinite(a) or a!=int(a) or a<0 or a>10000000:raise ValueError("invalid trial code")
    return int(a)
def numeric(v):
    a=float(v)
    if not math.isfinite(a):raise ValueError("nonfinite design value")
    return a
def project(path,required):
    # Only named source design fields are selected; choices, gaze positions, durations and accuracy never interpreted.
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.reader(f);h=next(rows)
        if len(h)!=len(set(h)) or not set(required).issubset(h):raise ValueError("schema")
        idx=[h.index(k) for k in required]
        for r in rows:
            if len(r)!=len(h):raise ValueError("row width")
            yield [r[j] for j in idx]

def trial_design(path):
    groups=defaultdict(dict);duplicates=0;conflicts=0
    feedback=defaultdict(Counter);feature_levels=[set(),set(),set()];missing=Counter()
    for subject,trial,*rest in project(path,DESIGN):
        if not subject or len(subject)>100:raise ValueError("group key")
        t=int_label(trial)
        try:x=tuple(numeric(v) for v in rest[:3])
        except ValueError:
            missing["feature"]+=1;continue
        for s,v in zip(feature_levels,x):s.add(v)
        try:y=label(rest[3])
        except ValueError:
            missing["target"]+=1;continue
        try:condition=int(round(numeric(rest[4])/1000))
        except ValueError:
            condition=None;missing["feedback_timing"]+=1
        if t in groups[subject]:
            duplicates+=1
            conflicts+=int(groups[subject][t]!=(x,y,condition))
        else:
            groups[subject][t]=(x,y,condition)
            if 1<=t<=144:feedback[subject][str(condition)]+=1
    if not groups:raise ValueError("empty cohort")
    counts=Counter();n144=0;mapping_types=Counter();category_counts=Counter();within_conflict=0;between=defaultdict(set)
    condition_hist=Counter();full_condition_hist=Counter();sample_patterns=Counter();complete_labels=Counter()
    for subject,g in groups.items():
        counts[len(g)]+=1
        f=feedback[subject];condition_hist[",".join(sorted(f))]+=1
        complete=set(range(1,145)).issubset(g)
        n144+=int(complete)
        if not complete:continue
        full_condition_hist[",".join(sorted(f))]+=1
        mapping=defaultdict(set);freq=Counter()
        for t in range(1,145):
            x,y,c=g[t];mapping[x].add(y);between[x].add(y);category_counts[y]+=1;freq[x]+=1
        within_conflict+=sum(len(s)>1 for s in mapping.values())
        complete_labels[",".join(sorted({y for ys in mapping.values() for y in ys}))]+=1
        mapping_types[(len(mapping),len({y for ys in mapping.values() for y in ys}))]+=1
        sample_patterns[tuple(sorted(freq.values()))]+=1
    def small_set(s):return sorted(s) if len(s)<=32 else {"n":len(s),"min":min(s),"max":max(s)}
    return {"groups":len(groups),"unique_trials":sum(map(len,groups.values())),"group_size_hist":dict(counts),
            "duplicate_keys":duplicates,"conflicting_design_duplicates":conflicts,"missing_design_fields":dict(missing),
            "complete_first_144_groups":n144,"feature_levels":[small_set(s) for s in feature_levels],
            "first144_feedback_rounded_seconds_group_hist":dict(condition_hist),
            "complete144_feedback_rounded_seconds_group_hist":dict(full_condition_hist),
            "complete144_category_sets":dict(complete_labels),
            "complete144_category_counts":dict(category_counts),
            "complete144_stimulus_category_count_hist":[{"stimuli":x,"categories":y,"groups":n} for (x,y),n in sorted(mapping_types.items())],
            "complete144_within_reader_feature_target_conflicts":within_conflict,
            "complete144_cross_reader_feature_target_multiplicity":dict(Counter(map(len,between.values()))),
            "complete144_stimulus_repetition_patterns":[{"repetition_counts":list(k),"groups":v} for k,v in sample_patterns.most_common(20)]}

def gaze_design(path):
    groups=defaultdict(dict);rows=Counter();phases=Counter();conflicts=Counter()
    for experiment,subject,trial,phase,target in project(path,GAZE):
        exp=label(experiment)
        t=int_label(trial);ph=label(phase);cat=label(target)
        if not subject or len(subject)>100:raise ValueError("group key")
        key=(subject,t);rows[exp]+=1;phases[(exp,ph)]+=1
        if key not in groups[exp]:groups[exp][key]=[cat,set()]
        elif groups[exp][key][0]!=cat:conflicts[exp]+=1
        groups[exp][key][1].add(ph)
    out={}
    for exp,g in groups.items():
        per=Counter(key[0] for key in g);covers=Counter(",".join(sorted(v[1])) for v in g.values())
        out[exp]={"fixation_rows":rows[exp],"distinct_reader_trial_keys":len(g),"reader_groups":len(per),
                  "trial_count_hist":dict(Counter(per.values())),
                  "phase_row_counts":{ph:n for (e,ph),n in phases.items() if e==exp},
                  "trial_phase_pattern_counts":dict(covers),"target_label_conflicts":conflicts[exp],
                  "target_labels":sorted({v[0] for v in g.values()})}
    return out

def main(output):
    prior=json.loads(PRIOR.read_text())
    result={"status":"SOURCE_DESIGN_ONLY","protected_access":False,"response_values_interpreted":False,
            "gaze_measurements_interpreted":False,"independent_witness":False,"archives":[],"designs":[]}
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        for item in prior["summit"]:
            if item.get("status")==200 and len(item.get("file_links",[]))==1:
                result["archives"].append(archive_audit(item,tmp))
        for i,f in enumerate(prior["files"]):
            p=tmp/f"data{i}.csv"
            try:
                fetch_file(f["url"],p,f["bytes"],f["bytes"],f["sha256"])
                d=trial_design(p) if i<2 else gaze_design(p)
                result["designs"].append({"file":f["path"],"sha256":f["sha256"],"design":d})
            except (OSError,ValueError,csv.Error) as e:
                result["designs"].append({"file":f["path"],"sha256":f["sha256"],"error":str(e)})
            finally:p.unlink(missing_ok=True)
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
