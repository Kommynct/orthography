"""Source-only VCS cross-task design and exact asset lineage. Never interpret responses."""
import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from PIL import Image

ROOT=Path(__file__).parent
MANIFEST=json.loads((ROOT/"VCS_SOURCE_MANIFEST.json").read_text())
PRIOR=ROOT/"results/recognition-source/recognition-source-memory-20261212-02/source.json"
FILES={x["path"]:x for x in MANIFEST["files"]}
ANGLES=range(10,361,10)
SORT="cogsci2020/data/SAL_cluster_data.csv"
PAIR="cogsci2020/data/SAL_cluster_pair_probability.csv"
DISCRIM="cogsci2020/data/vcs_data.csv"
PROCESSED="cogsci2020/data/vcs_data_processed.csv"
MEMORY="vcs_memory/processed_data/vcs_memory_resp_data_anon_v1.csv"

def blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def acquire(m):
    assert MANIFEST["repo"]=="mzettersten/vcs" and MANIFEST["commit"]=="33bde9e848f0c605806145541c23fccafbe092b0"
    path=m["path"];size=m["size"]
    q=PurePosixPath(path)
    if q.is_absolute() or ".." in q.parts or not 0<size<=12_000_000:raise ValueError("source bound")
    url=f"https://raw.githubusercontent.com/{MANIFEST['repo']}/{MANIFEST['commit']}/{path}"
    req=urllib.request.Request(url,headers={"User-Agent":"orthography-source-audit/1"})
    with urllib.request.urlopen(req,timeout=40) as r:b=r.read(size+1)
    if len(b)!=size or blob(b)!=m["sha"]:raise ValueError("Git blob or byte mismatch")
    return b

def angle(s):
    # Source R analysis parses VCS_<angle>; preserve 360, never remap unverified zero.
    m=re.fullmatch(r"VCS_([0-9]{1,3})(?:\.(?:jpg|png))?",PurePosixPath(s.replace("\\","/")).name,re.I)
    if not m:return None
    n=int(m.group(1))
    return n if 1<=n<=360 else None

def safe(s):
    return s if re.fullmatch(r"[A-Za-z0-9_./ -]{0,60}",s) else "<unresolved>"

def number(s):
    try:
        n=float(s)
        return int(n) if n.is_integer() and abs(n)<100000 else None
    except ValueError:return None

def projection(b,fields):
    # Project only named design variables. Other fields, including outcome and contact columns,
    # are never interpreted or returned. No participant identifiers leave this process.
    rd=csv.reader(io.StringIO(b.decode("utf-8-sig"),newline=""))
    h=next(rd)
    if any(h.count(k)!=1 for k in fields):raise ValueError("missing/duplicate design header")
    inds=[h.index(k) for k in fields]
    for row in rd:
        if len(row)!=len(h):raise ValueError("CSV width mismatch")
        yield tuple(row[i] for i in inds)

def groupsize(g):
    return dict(sorted(Counter(map(len,g.values())).items()))

def sorting(b):
    g=defaultdict(list);unknown=Counter()
    for reader,item in projection(b,("subjCode","Item")):
        a=angle(item)
        if a is None:unknown[safe(item)]+=1
        else:g[reader].append(a)
    return {"reader_groups":len(g),"item_opportunities":sum(map(len,g.values())),
            "group_sizes":groupsize(g),"unique_angles":sorted({a for v in g.values() for a in v}),
            "duplicate_items_within_groups":sum(len(v)-len(set(v)) for v in g.values()),
            "unknown_item_tokens":dict(unknown.most_common(20)),
            "possible_unordered_pairs":len({tuple(sorted((a,b))) for v in g.values() for i,a in enumerate(v) for b in v[i+1:] if a!=b})}

def discrimination(b):
    fields=("subjCode","expName","block_num","trial_num","top_stim","left_stim","right_stim","correct_resp","distance")
    g=defaultdict(list);unknown=Counter();codes=Counter();mapping=Counter();dists=Counter();n=0;bad=0;keys=set();duplicates=0
    for reader,exp,block,trial,top,left,right,correct,distance in projection(b,fields):
        n+=1;code=(safe(exp),safe(correct));codes[code]+=1
        angles=[angle(s) for s in (top,left,right)]
        for s,a in zip((top,left,right),angles):
            if a is None:unknown[safe(s)]+=1
        if None in angles:continue
        a,l,r=angles
        if a not in (l,r) or l==r:bad+=1;continue
        mapping[(safe(correct),"left" if a==l else "right")]+=1
        f=r if a==l else l
        d=min(abs(a-f),360-abs(a-f));dists[(safe(distance),d)]+=1
        key=(reader,exp,block,trial)
        if key in keys:duplicates+=1
        keys.add(key)
        g[reader].append((a,f))
    return {"rows":n,"reader_groups":len(g),"valid_design_rows":sum(map(len,g.values())),
            "group_sizes":groupsize(g),"unknown_stimulus_tokens":dict(unknown.most_common(20)),
            "invalid_match_design":bad,"duplicate_trial_keys":duplicates,
            "correct_code_by_side":[[a,b,v] for (a,b),v in sorted(mapping.items())],
            "experiment_correct_code_counts":[[a,b,v] for (a,b),v in sorted(codes.items())],
            "distance_label_vs_circular":[[a,b,v] for (a,b),v in sorted(dists.items())],
            "target_angles":sorted({a for v in g.values() for a,_ in v}),
            "foil_angles":sorted({b for v in g.values() for _,b in v}),
            "directed_pairs":len({p for v in g.values() for p in v})}

def memory(b):
    fields=("subject","trial_kind","phase","cur_block","cur_trial","total_trial_num","target_stimulus",
            "slider_stimulus","correct_response","rotation_adjustment","start_value","slider_start","list_id")
    g=defaultdict(list);phases=Counter();unknown=Counter();mismatch=Counter();keys=set();duplicates=0;targets=Counter();start_angles=Counter();n=0
    for reader,kind,phase,block,trial,total,target,start,correct,rotation,start_val,slider_start,list_id in projection(b,fields):
        n+=1;phases[(safe(kind),safe(phase))]+=1
        if phase!="response":continue
        a,b=angle(target),angle(start)
        if a is None or b is None:
            for v,x in ((target,a),(start,b)):
                if x is None:unknown[safe(v)]+=1
            continue
        v,rot,sv,ss,li=map(number,(correct,rotation,start_val,slider_start,list_id))
        if a!=v:mismatch["correct_response"]+=1
        if b!=sv:mismatch["slider_start_image"]+=1
        if rot is None or ss is None or (rot+ss)%360!=b%360:mismatch["rotation_start"]+=1
        if li not in (1,2,3) or (a//10-1)%3!=li-1:mismatch["list_id"]+=1
        key=(reader,kind,block,trial,total)
        if key in keys:duplicates+=1
        keys.add(key)
        g[reader].append((safe(kind),a))
        targets[a]+=1;start_angles[b]+=1
    return {"rows":n,"reader_groups":len(g),"response_phase_design_rows":sum(map(len,g.values())),
            "group_sizes":groupsize(g),"phase_counts":[[a,b,v] for (a,b),v in sorted(phases.items())],
            "unknown_stimulus_tokens":dict(unknown.most_common(20)),"design_mismatches":dict(mismatch),
            "duplicate_trial_keys":duplicates,"target_angles":sorted(targets),"slider_angles":sorted(start_angles),
            "target_counts":dict(sorted(targets.items()))}

def asset(a,prior):
    o=acquire(a["original"]);p=acquire(a["transparent"])
    name=f"VCSshapes/VCS_{a['angle']}.jpg"
    sha=hashlib.sha256(o).hexdigest()
    if sha!=prior[name]:raise ValueError("OSF original image mismatch")
    with Image.open(io.BytesIO(o)) as im:orig={"size":list(im.size),"mode":im.mode}
    with Image.open(io.BytesIO(p)) as im:png={"size":list(im.size),"mode":im.mode}
    return {"angle":a["angle"],"original_sha256":sha,"transparent_sha256":hashlib.sha256(p).hexdigest(),
            "original":orig,"transparent":png,"memory_same_blob":a["memory_same_blob"]}

def main(out):
    result={"status":"SOURCE_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"source_commit":MANIFEST["commit"],
            "same_transparent_memory_blobs":sum(x["memory_same_blob"] for x in MANIFEST["assets"]),
            "same_transparent_crosslang_blobs":sum(x["crosslang_same_blob"] for x in MANIFEST["assets"])}
    for path,fn in ((SORT,sorting),(DISCRIM,discrimination),(MEMORY,memory)):
        try:
            b=acquire(FILES[path]);result[path]={"sha256":hashlib.sha256(b).hexdigest(),**fn(b)}
        except Exception as e:result[path]={"exception":type(e).__name__,"detail":str(e)[:100]};result["status"]="PARTIAL_SOURCE_ONLY"
    try:
        prior=json.loads(PRIOR.read_text())["sources"]["li_vcs"][0]["stimuli"]
        h={x["path"]:x["sha256"] for x in prior}
        with ThreadPoolExecutor(max_workers=8) as ex:
            result["assets"]=list(ex.map(lambda a:asset(a,h),[a for a in MANIFEST["assets"] if a["angle"] in ANGLES]))
    except Exception as e:result["assets"]={"exception":type(e).__name__,"detail":str(e)[:100]};result["status"]="PARTIAL_SOURCE_ONLY"
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
