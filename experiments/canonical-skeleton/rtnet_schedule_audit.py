"""Verify RTNet condition/image linkage without examining response values."""
import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

import numpy as np
from scipy.io import loadmat
from rtnet_source_audit import SPECS, HEADER, download, describe

CONDITIONS = ("difficult_accuracy_focus", "difficult_speed_focus",
              "easy_accuracy_focus", "easy_speed_focus")
DESIGN = ("difficulty", "sat", "image_index", "subject", "stim", "repeat", "mnist_index")

def integer(x):
    return int(x)

def normalize(s):
    return re.sub(r"[^a-z]+", "_", s.strip().lower()).strip("_")

def condition(difficulty, sat):
    d, s = normalize(difficulty), normalize(sat)
    if d not in ("difficult", "easy") or s not in ("speed", "accuracy", "speed_focus", "accuracy_focus"):
        raise ValueError("unrecognized design condition: " + repr((d,s)))
    s = s.removesuffix("_focus")
    return f"{d}_{s}_focus"

def image_array(a, labels, h, w):
    a = np.squeeze(np.asarray(a))
    y = np.asarray(labels).reshape(-1)
    if not len(y) or not np.isfinite(y).all() or np.any(y != y.astype(int)):
        raise ValueError("invalid stimulus labels")
    if not set(y.astype(int)).issubset(set(range(1,9))):
        raise ValueError("stimulus labels outside 1-8")
    # For schedule linkage only, an unambiguous vectorized image axis is
    # acceptable. No row/column ordering is assumed or reconstructed here.
    axes = [i for i,n in enumerate(a.shape) if n == len(y)
            and tuple(x for j,x in enumerate(a.shape) if j != i) in ((h,w),(h*w,))]
    if len(axes) != 1:
        raise ValueError(f"ambiguous image axis: array {a.shape}, labels {len(y)}, declared {(h,w)}")
    x = np.moveaxis(a, axes[0], 0)
    if not np.isfinite(x).all():
        raise ValueError("nonfinite image")
    return x, y.astype(int), axes[0]

def hashes(x):
    return [hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest() for a in x]

def summarize(a):
    a = np.asarray(a)
    if a.dtype.kind not in "biuf":
        raise ValueError("non-numeric image field")
    return {"shape": list(a.shape), "dtype": str(a.dtype), "finite": bool(np.isfinite(a).all()),
            "min": float(a.min()), "max": float(a.max()), "mean": float(a.mean()), "std": float(a.std())}

def design_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        header = next(r)
        if header != HEADER:
            raise ValueError("behavior schema mismatch")
        indices = [header.index(x) for x in DESIGN]
        for row in r:
            if len(row) != len(header):
                raise ValueError("malformed CSV record")
            # Only project design fields. All other tokens are discarded.
            yield tuple(row[i] for i in indices)

def linkage(path, labels, pixels):
    keys = defaultdict(set)
    bases = defaultdict(set)
    digests = defaultdict(set)
    reader_counts = Counter()
    reader_condition = Counter()
    repeats = defaultdict(Counter)
    conditions = Counter()
    design_values = defaultdict(set)
    mismatch = 0
    total = 0
    for diff, sat, ix, subject, stim, rep, base in design_rows(path):
        design_values["difficulty"].add(diff)
        design_values["sat"].add(sat)
        c = condition(diff, sat)
        i, s, y, r, b = map(integer, (ix, subject, stim, rep, base))
        if not (1 <= i <= len(labels[c]) and 1 <= s <= 64 and 1 <= y <= 8
                and r in (0,1) and b >= 0):
            raise ValueError("invalid design field range")
        if labels[c][i-1] != y:
            mismatch += 1
        key = (c,i)
        keys[key].add((b,y))
        bases[b].add(key)
        digests[pixels[c][i-1]].add(b)
        reader_counts[s] += 1
        reader_condition[s,c] += 1
        repeats[s,c,i][r] += 1
        conditions[c] += 1
        total += 1
    expected_keys = {(c,i) for c in CONDITIONS for i in range(1,len(labels[c])+1)}
    # Pair/reader scheduling diagnostics, not response agreement.
    repeat_patterns = Counter(tuple(sorted(c.items())) for c in repeats.values())
    output = {"rows": total, "readers": len(reader_counts),
              "reader_trial_count_histogram": dict(Counter(reader_counts.values())),
              "reader_condition_count_histogram": dict(Counter(reader_condition.values())),
              "condition_rows": dict(conditions),
              "condition_field_values": {k:sorted(v) for k,v in design_values.items()},
              "distinct_condition_indices": len(keys),
              "missing_condition_indices": len(expected_keys-set(keys)),
              "condition_index_inconsistent_base_or_label": sum(len(v)!=1 for v in keys.values()),
              "mat_target_mismatches": mismatch,
              "distinct_base_ids": len(bases),
              "base_condition_index_count_histogram": dict(Counter(map(len,bases.values()))),
              "base_condition_count_histogram": dict(Counter(len({c for c,i in v}) for v in bases.values())),
              "pixel_hashes_across_multiple_base_ids": sum(len(v)>1 for v in digests.values()),
              "reader_condition_image_repeat_pattern_histogram": {str(k):v for k,v in repeat_patterns.items()},
              "complete_repeat_pairs": sum(c=={0:1,1:1} for c in repeats.values())}
    output["exact_join_verified"] = (mismatch == 0 and set(keys)==expected_keys
        and all(len(v)==1 for v in keys.values()) and all(len(v)==1 for v in digests.values()))
    return output

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.hidden=0
    def handle_starttag(self, tag, attrs):
        if tag in ("script","style"): self.hidden+=1
        if tag in ("p","h1","h2","h3","h4","li","div"): self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("script","style") and self.hidden: self.hidden-=1
        if tag in ("p","h1","h2","h3","h4","li","div"): self.parts.append("\n")
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)

def get_public(url, limit=6000000):
    req=urllib.request.Request(url, headers={"User-Agent":"orthography-public-methods-audit/1.0"})
    with urllib.request.urlopen(req,timeout=18) as f:
        raw=f.read(limit+1)
        final=f.geturl()
    if len(raw)>limit:
        raise ValueError("method source over size bound")
    return raw,final

def method_audit():
    # Source text snippets only, not new human trial outcomes. Restrict to
    # method-related design/exclusion sentences; no model performance results.
    sources = []
    urls = ["https://www.nature.com/articles/s41562-024-01914-8",
            "https://www.biorxiv.org/content/10.1101/2022.08.23.505015v2.full",
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"+urllib.parse.urlencode(
                {"query":"DOI:10.1038/s41562-024-01914-8","format":"json"})]
    pattern = re.compile(r"exclu|recruit|participants? (?:were|had|completed)|visual angle|degrees|(?:256|84|28)\s*(?:[×x]|pixels)|uniform noise|normaliz|speed.accuracy|repeated|twice|960 trials|response alternatives",re.I)
    for url in urls:
        try:
            raw,final=get_public(url)
            if "webservices/rest/search?" in url:
                hits=json.loads(raw)
                found=[x for x in hits.get("resultList",{}).get("result",[])
                       if x.get("doi","").lower()=="10.1038/s41562-024-01914-8"]
                if len(found)!=1 or not re.fullmatch(r"PMC\d+",found[0].get("pmcid","")):
                    sources.append({"url":url,"status":"no unique PMC ID"})
                    continue
                raw,final=get_public("https://www.ebi.ac.uk/europepmc/webservices/rest/"+found[0]["pmcid"]+"/fullTextXML")
                root=ET.fromstring(raw)
                parts=[]
                for sec in root.findall(".//sec"):
                    title=sec.findtext("title","")
                    if re.search(r"method|participant|stimuli|procedure|apparatus|experiment",title,re.I):
                        parts.extend("".join(p.itertext()) for p in sec.findall("./p"))
                text="\n".join(parts)
            else:
                parser=PlainText()
                parser.feed(raw.decode("utf-8",errors="replace"))
                text="".join(parser.parts)
                # Start at actual Methods heading if present, otherwise do not
                # treat broad search excerpts as proof of methods.
                starts=list(re.finditer(r"(?im)^\s*(?:materials and methods|methods|method)\s*$",text))
                if starts: text=text[starts[-1].end():]
            excerpts=[]
            for line in text.splitlines():
                line=" ".join(line.split())
                if not line: continue
                for m in pattern.finditer(line):
                    start=max(0,m.start()-85); end=min(len(line),m.end()+105)
                    excerpts.append(line[start:end])
                    if len(excerpts)>=24: break
                if len(excerpts)>=24: break
            # Excerpts are inspection aids, not automatic method certification.
            sources.append({"url":url,"final_url":final,
                            "sha256":hashlib.sha256(raw).hexdigest(),
                            "method_excerpts":list(dict.fromkeys(excerpts))})
        except (OSError, ValueError, ET.ParseError) as e:
            sources.append({"url":url,"status":"unavailable","error":str(e)[:150]})
    return sources

def main(out):
    result={"status":"RTNET_SCHEDULE_ONLY","development_only":True,
            "participant_response_values_examined":False,"protected_outcomes_read":False,
            "alphabet_synthesis_paused":True,"source_manifest":{}}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        files={}
        for n,(ident,size,sha) in SPECS.items():
            files[n],result["source_manifest"][n]=download(root,n,ident,size,sha)
        m=loadmat(files["images"])["mnist"]
        if m.shape!=(1,1) or not m.dtype.names:
            raise ValueError("unexpected MAT root")
        fields={n:m[n][0,0] for n in m.dtype.names}
        h,w=[int(np.asarray(fields[n]).item()) for n in ("img_height","img_width")]
        result["image_height_width"]=[h,w]
        result["fields"]={n:summarize(a) for n,a in fields.items()}
        print("MAT_FIELDS",json.dumps({"height_width":[h,w],"fields":result["fields"]}),flush=True)
        result["public_methods"]=method_audit()
        labels={}; digests={}; seen={}
        for c in CONDITIONS:
            x,y,axis=image_array(fields[c],fields[c+"_label"],h,w)
            if len(y)!=120: raise ValueError("unexpected number of images")
            labels[c]=y
            digests[c]=hashes(x)
            seen[c]={"image_axis":axis,"stored_per_image_shape":list(x.shape[1:]),
                     "layout_requires_order_verification":x.ndim==2,
                     "unique_image_hashes":len(set(digests[c])),
                     "label_counts":dict(Counter(map(int,y))),
                     "ordered_hash_digest":hashlib.sha256("".join(digests[c]).encode()).hexdigest()}
        result["conditions"]=seen
        result["cross_condition_pixel_hash_intersections"]={
            a+" vs "+b:len(set(digests[a])&set(digests[b]))
            for i,a in enumerate(CONDITIONS) for b in CONDITIONS[i+1:]}
        result["linkage"]=linkage(files["behavior"],labels,digests)
        # Training arrays need not have the same geometry as test images.
        y=np.asarray(fields["training_label"]).reshape(-1)
        result["training_label_histogram"]=dict(Counter(map(int,y)))
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    print("SCHEDULE",json.dumps(result["linkage"]))
    print("RESULT_SHA256",hashlib.sha256(Path(out).read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
