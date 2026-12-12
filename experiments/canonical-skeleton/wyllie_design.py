"""Wyllie pinned source: design-only projection, no response or demographic cells decoded."""
import collections
import hashlib
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from recognition_targeted_schema import M,R,P,FIG,text_of

SHA="d159529ba0aee18f4bddfb05b02c07a389abad41794a415492c7e22321c3888d"
DESIGN={"Experiment","Subject","Native Language","Block","Block Title","Block Type","Trial",
        "Target","Target Type","Target Position","Familiar Target","Distractor Type",
        "Distractor Letter","Distractor Lag","Familiar Distractor"} | {f"RSVP_{i:02d}" for i in range(1,16)}
OUTCOME={"Response","Accuracy"}
def download(p):
    subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https",
                    "--proto-redir","=https","--max-time","90","--max-filesize",str(FIG["size"]),
                    "--output",str(p),f"https://api.figshare.com/v2/file/download/{FIG['id']}"],check=True)
    if p.stat().st_size!=FIG["size"] or hashlib.sha256(p.read_bytes()).hexdigest()!=SHA:
        raise ValueError("workbook pin mismatch")
def cell(c):
    v=c.findtext(M+"v")
    t=c.get("t")
    if t=="s" and v is not None:
        return ("shared",int(v))
    if t=="inlineStr":
        return ("value",text_of(c))
    return ("value",v)
def resolve(z,cells):
    wanted={v for k,v in cells if k=="shared"}
    out={}
    if wanted:
        with z.open("xl/sharedStrings.xml") as f:
            i=0
            for _,e in ET.iterparse(f,events=("end",)):
                if e.tag==M+"si":
                    if i in wanted:
                        out[i]=text_of(e)
                    i+=1
                    e.clear()
                    if len(out)==len(wanted):break
        if set(out)!=wanted:raise ValueError("unresolved shared string")
    return lambda c: out[c[1]] if c[0]=="shared" else c[1]
def column(c):
    return re.fullmatch(r"([A-Z]+)[0-9]+",c.get("r","")).group(1)
def projection(p, outcomes=False):
    with zipfile.ZipFile(p) as z:
        if len(z.infolist())>150 or sum(m.file_size for m in z.infolist())>100_000_000:
            raise ValueError("archive bound")
        book=ET.fromstring(z.read("xl/workbook.xml"))
        rels=ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        links={e.get("Id"):e.get("Target") for e in rels.iter(P+"Relationship")
               if e.get("Type","").endswith("/worksheet") and e.get("TargetMode")!="External"}
        results={};inventory=[]
        for sh in book.iter(M+"sheet"):
            title=sh.get("name")
            path=links[sh.get(R+"id")]
            path=path.lstrip("/") if path.startswith("/") else posixpath.normpath("xl/"+path)
            if not re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",path):raise ValueError("worksheet path")
            inventory.append({"name":title,"path":path,"state":sh.get("state","visible")})
            if title not in {"Experiment 1","Experiment 2","Experiment 3"}:continue
            with z.open(path) as f:
                it=(e for _,e in ET.iterparse(f,events=("end",)) if e.tag==M+"row")
                header=next(it)
                hc={column(c):cell(c) for c in header.iter(M+"c")}
                dec=resolve(z,hc.values())
                headers={k:dec(v) for k,v in hc.items()}
                selected={k:v for k,v in headers.items() if v in (DESIGN|OUTCOME if outcomes else DESIGN)}
                if not {"Subject","Block","Trial","Target","Target Position","RSVP_01","RSVP_15"}.issubset(selected.values()):
                    raise ValueError("required design columns")
                raw=[]
                for row in it:
                    d={selected[k]:cell(c) for c in row.iter(M+"c") if (k:=column(c)) in selected}
                    if any(v!=("value",None) for v in d.values()):raw.append(d)
                    row.clear()
                dec=resolve(z,[v for r in raw for v in r.values()])
                results[title]=[{k:dec(v) for k,v in r.items()} for r in raw]
        return results,inventory
def histogram(xs):
    return dict(sorted(collections.Counter(str(x) for x in xs).items()))
def seq(r):
    return [r.get(f"RSVP_{i:02d}") for i in range(1,16)]
def target_index(r,offset):
    p=int(float(r["Target Position"]))+offset
    return p if 0<=p<14 else None
def audit(rows):
    groups=collections.defaultdict(list)
    for r in rows:groups[r.get("Subject")].append(r)
    offsets={}
    for off in (-1,0):
        matches=0
        for r in rows:
            try:
                p=target_index(r,off)
                matches+=int(p is not None and seq(r)[p]==("LETTER_"+r["Target"]))
            except (KeyError,TypeError,ValueError):pass
        offsets[str(off)]=matches
    off=max((-1,0),key=lambda o:offsets[str(o)])
    blocks=collections.defaultdict(list);pairs=collections.Counter();target_cross=collections.Counter();post_values=set()
    missing=0; equal=0
    for r in rows:
        try:
            p=target_index(r,off)
            s=seq(r)
            if p is None or s[p]!=("LETTER_"+r["Target"]) or not s[p+1] or not re.fullmatch(r"LETTER_(?:[0-9]|1[0-5])",s[p+1]):
                missing+=1;continue
            t,u=r["Target"],s[p+1].removeprefix("LETTER_")
            post_values.add(u)
            equal+=int(t==u)
            blocks[(r["Subject"],r["Block"])].append(tuple(sorted((t,u))))
            pairs[(t,u)]+=1
            target_cross[(t,str(r.get("Native Language")),str(r.get("Familiar Target")),str(r.get("Target Type")))]+=1
        except (KeyError,TypeError,ValueError):missing+=1
    return {"rows":len(rows),"groups":len(groups),"group_sizes":histogram(map(len,groups.values())),
            "block_sizes":histogram(map(len,blocks.values())),
            "unique_trial_keys":len({(r.get("Subject"),r.get("Block"),r.get("Trial")) for r in rows}),
            "target_index_matches":offsets,"missing_target_post_links":missing,"identical_target_post":equal,
            "target_values":histogram(r.get("Target") for r in rows),"post_values":sorted(post_values),
            "positions":histogram(r.get("Target Position") for r in rows),
            "stream_lengths":histogram(sum(x not in (None,"") for x in seq(r)) for r in rows),
            "conditions":{k:histogram(r.get(k) for r in rows) for k in ("Experiment","Native Language","Block","Block Title","Block Type","Target Type","Familiar Target","Distractor Type","Distractor Letter","Distractor Lag","Familiar Distractor") if k in rows[0]},
            "pairs":len(pairs),"pair_opportunity_histogram":histogram(pairs.values()),
            "fixed_pair_blocks":sum(len(set(v))==1 for v in blocks.values()),"blocks":len(blocks),
            "target_familiarity_cross":[[*k,v] for k,v in sorted(target_cross.items())]}
def index_inventory(p):
    # The published workbook has a separate Index worksheet. Only that sheet,
    # not experiment outcomes or demographic columns, is decoded here.
    with zipfile.ZipFile(p) as z:
        path="xl/worksheets/sheet1.xml"
        with z.open(path) as f:
            root=ET.parse(f).getroot()
        raw=[[(c.get("r"),cell(c)) for c in row.iter(M+"c")] for row in root.iter(M+"row")]
        if len(raw)>300 or sum(map(len,raw))>3000:raise ValueError("index bounds")
        dec=resolve(z,[v for row in raw for _,v in row])
        # Index may include unrelated material: retain only bounded source metadata,
        # not any fields labelled response/correctness statistics.
        out=[]
        for row in raw:
            vals=[(k,dec(v)) for k,v in row]
            if any(v is not None and re.search(r"accuracy|response|reaction time|correct|error|mean|percentage",v,re.I) for _,v in vals):
                vals=[(k,v) for k,v in vals if v is not None and re.search(r"accuracy|response|reaction time|correct|error|mean|percentage",v,re.I)]
            if any(v is not None and len(v)>500 for _,v in vals):raise ValueError("index cell bound")
            out.append(vals)
        return out
def code_linkage(rows):
    offsets={}
    for off in (-2,-1,0,1):
        mapping=collections.defaultdict(collections.Counter)
        for r in rows:
            try:
                p=int(float(r["Target Position"]))+off
                if 0<=p<15: mapping[r["Target"]][str(seq(r)[p])]+=1
            except (KeyError,ValueError,TypeError):pass
        offsets[str(off)]={k:dict(v) for k,v in sorted(mapping.items())}
    return {"rsvp_values":histogram(x for r in rows for x in seq(r) if x is not None),
            "target_position_cross":offsets,
            "target_type_cross":[[*k,v] for k,v in sorted(collections.Counter((r["Target"],r.get("Target Type"),r.get("Native Language"),r.get("Familiar Target")) for r in rows).items())]}
def verify_index(p):
    with zipfile.ZipFile(p) as z:
        root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        cells={c.get("r"):c for c in root.iter(M+"c")}
        chosen={k:cell(cells[k]) for k in ("A4","B4","A6","B6") if k in cells}
        dec=resolve(z,chosen.values())
        formulas=[]
        for i in range(16,40):
            c=cells.get("B"+str(i))
            if c is not None:
                f=c.findtext(M+"f") or ""
                formulas.append({"row":i,"formula_function":f.split("(")[0][:80] if f else None,
                                 "value_type":c.get("t"),"cached_error":c.findtext(M+"v") if c.get("t")=="e" else None,
                                 "cell_metadata":c.get("cm"),"value_metadata":c.get("vm")})
        media=[{"path":m.filename,"size":m.file_size} for m in z.infolist()
               if re.fullmatch(r"xl/(?:media|drawings|richData|cellimages|metadata)(?:/.*|\..*)",m.filename)]
        return {"descriptions":{k:dec(v) for k,v in chosen.items()},"stimulus_cells":formulas,"asset_members":media}
def design_admission(rows):
    pairs=collections.Counter();directions=collections.Counter();blocks=collections.defaultdict(set)
    types=collections.Counter();bad=collections.Counter();by_subject=collections.Counter()
    for r in rows:
        try:
            t=int(r["Target"]);p=int(r["Target Position"])-1;s=seq(r)
            if s[p]!=f"LETTER_{t}" or not re.fullmatch(r"LETTER_(?:[0-9]|1[0-5])",s[p+1] or ""):
                bad["target_link"]+=1;continue
            u=int(s[p+1].removeprefix("LETTER_"))
            if t==u:bad["same_identity"]+=1
            if r["Target Type"]!=("H" if t<8 else "E"):bad["target_language"]+=1
            if r["Familiar Target"]!=str(int(r["Target Type"]==r["Native Language"])):bad["target_familiarity"]+=1
            same=(t<8)==(u<8)
            if "Block Type" in r and r["Block Type"]!=("Same Language" if same else "Mixed Language"):
                bad["block_type"]+=1
            if "Distractor Type" in r:
                dt=r["Distractor Type"]
                if dt=="-":
                    if r["Distractor Lag"]!="0" or r["Familiar Distractor"]!="-":bad["absent_distractor"]+=1
                else:
                    d=int(r["Distractor Letter"])
                    if dt!=("H" if d<8 else "E") or r["Distractor Lag"]!="3" or r["Familiar Distractor"]!=str(int(dt==r["Native Language"])):bad["distractor_link"]+=1
            blocks[(r["Subject"],r["Block"])].add(tuple(sorted((t,u))))
            pairs[tuple(sorted((t,u)))]+=1
            directions[(t,u)]+=1
            types[(r["Target Type"],"H" if u<8 else "E",r["Native Language"],r.get("Distractor Type","-"))]+=1
            by_subject[r["Subject"]]+=1
        except (ValueError,KeyError,TypeError,IndexError):bad["malformed"]+=1
    return {"rows":len(rows),"group_sizes":histogram(by_subject.values()),"groups":len(by_subject),
            "failures":dict(bad),"blocks":len(blocks),"fixed_pair_blocks":sum(len(v)==1 for v in blocks.values()),
            "distinct_unordered_pairs":len(pairs),"directed_opportunities":histogram(directions.values()),
            "condition_counts":[[*k,v] for k,v in sorted(types.items())]}
def main(out):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.xlsx";download(p)
        rows,inventory=projection(p)
        obj={"status":"DESIGN_ONLY","sha256":SHA,"workbook_sheets":inventory,
             "outcomes_read":False,"protected_outcomes_read":False,"independent_qualified":False,
             "experiments":{k:dict(audit(v),test_admission=design_admission([r for r in v if r.get("Block Title")=="EXPERIMENT"])) for k,v in rows.items()}, "index":verify_index(p)}
        Path(out).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
