"""Bounded, outcome-blind audit of Beukema's published source files."""
import collections
import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import urllib.parse
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "beukema-source-manifest.json"
AUTHOR = ("CoAxLab/binding_manuscript", "fc6c3dabc81b505edb5a79a1835c6f29c494f941")
BIDS = ("OpenNeuroDatasets/ds001233", "ff9fff4a3e377846157b074e37a1748edf71b2c3")
WORDS = {
    "block", "response", "rt", "type", "keypressed", "correctkey",
    "onset", "duration", "trial_type", "trial", "trial_id", "stimulus", "stim_file",
    "response_time", "correct_resp", "correctresp", "keyspressed", "key_pressed",
    "selected_key", "response_key", "correct_key", "accuracy", "correct",
    "subject", "participant", "participant_id", "run", "session", "condition",
    "index", "target", "choice", "sample",
}

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def manifest():
    obj = json.loads(MANIFEST.read_text())
    require(obj["schema"] == 1 and obj["protected"] == "never_read", "scope")
    files = obj["files"]
    require(collections.Counter(x["role"] for x in files) ==
            {"author_png":4, "annex_pointer":4, "representative_header":1, "event_header":4}, "counts")
    expected = set()
    for n in range(2,6):
        expected.add((*AUTHOR, f"training_code/image_folder/stim_{n}.png", "author_png"))
        expected.add((*BIDS, f"stimuli/stim_{n}.png", "annex_pointer"))
    expected.add((*AUTHOR, "source_data/fig2b_rep_subject_Day_12.csv", "representative_header"))
    for sub in ("01","18"):
        for ses in ("pre","post"):
            expected.add((*BIDS, f"sub-{sub}/ses-{ses}/func/sub-{sub}_ses-{ses}_task-cuedSFM_run-01_events.tsv", "event_header"))
    require({(m["repo"],m["ref"],m["path"],m["role"]) for m in files} == expected, "membership")
    for m in files:
        require(type(m["size"]) is int and 0 < m["size"] <= 100000 and
                re.fullmatch(r"[a-f0-9]{40}",m["blob"]), "metadata")
    return files

def download(m):
    url = "https://raw.githubusercontent.com/" + m["repo"] + "/" + m["ref"] + "/" + urllib.parse.quote(m["path"],safe="/")
    result = subprocess.run(["curl","--fail","--silent","--show-error","--proto","=https",
                             "--max-time","30","--max-filesize",str(m["size"]),url],
                            check=True,capture_output=True)
    raw = result.stdout
    require(len(raw) == m["size"] and blob(raw) == m["blob"], "exact git blob")
    return raw

def png_geometry(raw):
    require(raw[:8] == b"\x89PNG\r\n\x1a\n", "PNG signature")
    i=8
    dims=None
    idat=False
    while i+12<=len(raw):
        n=struct.unpack_from(">I",raw,i)[0]
        require(n<=len(raw)-i-12, "PNG length")
        kind=raw[i+4:i+8]
        payload=raw[i+8:i+8+n]
        crc=struct.unpack_from(">I",raw,i+8+n)[0]
        require(zlib.crc32(kind+payload)==crc, "PNG CRC")
        if i==8:
            require(kind==b"IHDR" and n==13, "IHDR")
            w,h,depth,color,compression,filt,interlace=struct.unpack(">IIBBBBB",payload)
            require(0<w<=10000 and 0<h<=10000 and compression==filt==0 and interlace in (0,1), "PNG geometry")
            dims={"width":w,"height":h,"bit_depth":depth,"color_type":color}
        if kind==b"IDAT":
            idat=True
        i+=12+n
        if kind==b"IEND":
            require(n==0 and i==len(raw) and dims and idat, "PNG complete")
            return dims
    raise ValueError("missing IEND")

def pointer(raw):
    # Only the pinned small annex pointer is parsed; never fetch annex data or MRI.
    s=raw.decode("ascii").strip()
    keys=set(re.findall(r"SHA256E?-s([0-9]+)--([a-f0-9]{64})(?:\.png)?(?=/|$)",s))
    require(len(keys)==1, "SHA256 annex key")
    size,digest=keys.pop()
    return {"annex_size":int(size),"annex_sha256":digest}

def header(raw, delim):
    # No data rows decoded or interpreted. First-record whitelist only.
    physical=len(re.findall(rb"\r\n|\r|\n",raw)) + int(bool(raw) and raw[-1:] not in (b"\r",b"\n"))
    first=re.split(rb"\r\n|\r|\n",raw,maxsplit=1)[0]
    require(len(first)<=8192, "first-record bound")
    cells=next(csv.reader([first.decode("utf-8-sig")],delimiter=delim,strict=True))
    require(0<len(cells)<=100 and all(len(c)<=128 for c in cells), "header width")
    masked=[c.strip().lower() if c.strip().lower() in WORDS else None for c in cells]
    fields=set(masked)
    chosen=bool(fields & {"keypressed","keyspressed","key_pressed","selected_key","response_key"})
    target=bool(fields & {"correctkey","correct_key","correct_resp","correctresp","target","trial_type"})
    return {"physical_records":physical,"header_width":len(cells),"masked_header":masked,
            "explicit_selected_key":chosen,"target_or_trial_type":target,"data_rows_interpreted":0}

def inspect(m,raw):
    require(len(raw)==m["size"] and blob(raw)==m["blob"], "exact git blob")
    r={"role":m["role"],"path":m["path"],"repo":m["repo"],"ref":m["ref"],"blob":m["blob"],
       "size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    role=m["role"]
    if role=="author_png":
        r.update(png_geometry(raw))
    elif role=="annex_pointer":
        r.update(pointer(raw))
    else:
        r.update(header(raw,"\t" if role=="event_header" else ","))
    return r

def main(out):
    files=[]
    errors=[]
    for m in manifest():
        try:
            files.append(inspect(m,download(m)))
        except (ValueError,UnicodeError,struct.error,csv.Error,subprocess.SubprocessError,OSError) as exc:
            errors.append({"path":m["path"],"role":m["role"],"exception":type(exc).__name__})
    author={Path(m["path"]).name:m for m in files if m["role"]=="author_png"}
    annex={Path(m["path"]).name:m for m in files if m["role"]=="annex_pointer"}
    linked={n:(author[n]["size"]==annex[n]["annex_size"] and
               author[n]["sha256"]==annex[n]["annex_sha256"]) for n in sorted(author.keys() & annex.keys())}
    events=[m for m in files if m["role"]=="event_header"]
    rep=[m for m in files if m["role"]=="representative_header"]
    report={"status":"SOURCE_SCHEMA_ONLY" if not errors and len(files)==13 else "SOURCE_SCHEMA_INCOMPLETE",
            "manifest_sha256":hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
            "files":files,"errors":errors,"author_to_annex_exact_bytes":linked,
            "imaging_event_headers_with_explicit_selected_key":sum(m["explicit_selected_key"] for m in events),
            "representative_headers_with_explicit_selected_key":sum(m["explicit_selected_key"] for m in rep),
            "sampled_imaging_files":len(events),"total_imaging_event_files_in_public_tree":216,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualification":False,"limitations":["one representative training CSV; no complete training cohort established",
            "four imaging-event schemas sampled, not all 216","original image geometry is not proof of exact displayed raster",
            "motor and sequential-learning confounds; no independent glyph-family qualification"]}
    Path(out).write_text(json.dumps(report,indent=2)+"\n")

if __name__=="__main__":
    require(len(sys.argv)==2,"output path")
    main(sys.argv[1])
