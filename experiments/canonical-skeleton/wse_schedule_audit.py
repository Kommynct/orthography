"""WSE included archive schedule projection; never inspect human response values."""
import hashlib,json,tempfile,zipfile,re
from collections import Counter
from pathlib import Path
from rtnet_density_source_diagnostics import WSE
from rtnet_source_audit import download

MARKER=re.compile(r"^RAW DATA for (Word|NonWord|Single) trials$",re.I)
HEADERS={("Separation","Version","Side","Word","Correct","Word#","Response"):"context",
         ("Version","Side","Letter","Correct","Word#","Response"):"single"}

def scan(raw):
    lines=raw.decode("latin1").splitlines()
    active=None; result=Counter(); conditions=Counter(); sizes=Counter()
    awaiting=False
    for line in lines:
        s=line.strip()
        m=MARKER.fullmatch(s)
        if m:
            result["raw_markers"]+=1
            awaiting=True; active=None
            conditions[m[1].lower()]+=1
            continue
        if awaiting and s:
            h=tuple(s.split())
            active=HEADERS.get(h)
            if active is None: result["unrecognized_header"]+=1
            else: result[active+"_headers"]+=1
            awaiting=False
            continue
        if not active: continue
        if not s:
            # Header may be followed by empty lines; continue until first non-row.
            continue
        fields=s.split()
        sizes[str(len(fields))]+=1
        # Version is printed as Word 1 / Word 2 in the C code; handle only
        # explicitly recognized design token patterns. No correctness or response inspection.
        if len(fields) not in ((7,8) if active=="context" else (6,7)):
            result["nonrow_or_unrecognized_shape"]+=1; active=None; continue
        offset=1 if active=="context" else 0
        if fields[offset].lower()=="word" and len(fields)==(8 if active=="context" else 7):
            version=fields[offset:offset+2]; side=fields[offset+2]; word=fields[offset+3]; wordnum=fields[-2]
        elif len(fields)==(7 if active=="context" else 6):
            version=fields[offset:offset+1]; side=fields[offset+1]; word=fields[offset+2]; wordnum=fields[-2]
        else:
            result["unrecognized_design"]+=1; active=None; continue
        if not re.fullmatch(r"[A-Za-z]{"+("4" if active=="context" else "1")+"}",word):
            result["unrecognized_stimulus"]+=1; active=None; continue
        try:
            index=int(wordnum)
            if not 0<=index<=96: raise ValueError()
            if active=="context": float(fields[0])
        except ValueError:
            result["unrecognized_design"]+=1; active=None; continue
        result[active+"_projected_rows"]+=1
    return result,conditions,sizes

def main(output):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        code,c=download(root,"stimulus_code",*WSE["stimulus_code"])
        archive,a=download(root,"included_archive",*WSE["included_archive"])
        result={"status":"WSE_SCHEDULE_ONLY","protected_outcomes_read":False,
                "participant_response_values_examined":False,"sources":{"code":c,"archive":a},
                "source_output_code_lines":[{"line":i+1,"code":v} for i,v in enumerate(code.read_bytes().decode("latin1").splitlines()) if 619<=i<=690]}
        counts=Counter(); conditions=Counter(); widths=Counter(); file_counts=Counter(); parent_counts=Counter()
        with zipfile.ZipFile(archive) as z:
            members=[v for v in z.infolist() if not v.is_dir() and Path(v.filename).suffix.lower()==".txt"]
            if len(members)!=128 or sum(v.file_size for v in members)>5000000: raise ValueError("archive inventory changed")
            for v in members:
                if v.file_size>100000: raise ValueError("member bound")
                n,c,w=scan(z.read(v)); counts.update(n); conditions.update(c); widths.update(w)
                file_counts[str(n.get("context_projected_rows",0)+n.get("single_projected_rows",0))]+=1
                if n["raw_markers"]: parent_counts[str(Path(v.filename).parent)]+=1
        result.update(counts=dict(counts),declared_conditions=dict(conditions),line_width_histogram=dict(widths),
                      projected_rows_per_file_histogram=dict(file_counts),
                      candidate_parent_group_count=len(parent_counts),
                      raw_marker_files_per_parent_histogram=dict(Counter(parent_counts.values())),
                      exact_trial_schedule_verified=False,
                      limitations=["Header/format probe, not cohort or trial-schedule certification.",
                                   "No correctness or response values interpreted; no demographic or filename export."])
    out=Path(output); out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("WSE_SOURCE_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
