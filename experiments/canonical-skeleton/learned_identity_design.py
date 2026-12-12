"""Design-only certification of public Greeble naming trials; never decode response values."""
import csv
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from defusedxml.ElementTree import fromstring
from PIL import Image
from learned_identity_closure import verified_json
from recognition_source_followup import download, csv_header, metadata_zip

ROOT=Path(__file__).parent
P=ROOT/"results/training-source"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FIELDS=("stim","family","individual","correct")
LOOPS=("trials_8","trials_10")
LOOP_FIELDS=("thisN","thisRepN","thisTrialN","thisIndex","ran")

def excel_table(p):
    with zipfile.ZipFile(p) as z:
        if len(z.infolist())>100 or sum(x.file_size for x in z.infolist())>2_000_000:
            raise ValueError("workbook bound")
        if any("externalLink" in x.filename or x.filename.endswith(".bin") for x in z.infolist()):
            raise ValueError("unsupported workbook")
        sheets=[x for x in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",x)]
        if sheets!=["xl/worksheets/sheet1.xml"]:
            raise ValueError("sheet ambiguity")
        strings=[]
        if "xl/sharedStrings.xml" in z.namelist():
            strings=["".join(t.text or "" for t in x.iter(NS+"t")) for x in fromstring(z.read("xl/sharedStrings.xml"))]
        rows=[]
        for row in fromstring(z.read(sheets[0])).iter(NS+"row"):
            d={}
            for cell in row.findall(NS+"c"):
                col=re.fullmatch(r"([A-Z]+)\d+",cell.attrib["r"])[1]
                if cell.find(NS+"f") is not None:raise ValueError("formula")
                v=cell.findtext(NS+"v","")
                kind=cell.attrib.get("t","")
                if kind=="s":v=strings[int(v)]
                elif kind=="inlineStr":v="".join(t.text or "" for t in cell.iter(NS+"t"))
                if v:d[col]=v
            if d:rows.append(d)
        hdr={k:v for k,v in rows[0].items() if v in FIELDS}
        if len(hdr)!=len(FIELDS) or set(hdr.values())!=set(FIELDS):raise ValueError("condition schema")
        return [{name:row.get(col,"") for col,name in hdr.items()} for row in rows[1:]]

def number(s):
    if not re.fullmatch(r"\d+(?:\.0+)?",s):raise ValueError("noninteger design")
    return int(s.split(".")[0])

def identity(d):
    stim=d["stim"].replace("\\","/")
    if not re.fullmatch(r"stimuli/[1-5]-[1-6]\.png",stim):
        raise ValueError("stimulus path")
    key=d["correct"]
    if not re.fullmatch(r"[a-z]|space",key):raise ValueError("invalid answer key")
    return (stim,number(d["family"]),number(d["individual"]),key)

def audit_csv(p,table):
    count=Counter(); seen=set(); readers=set(); exps=Counter(); problems=Counter()
    with p.open(encoding="utf-8-sig",newline="") as f:
        rr=csv.reader(f); header=next(rr)
        fields=(*FIELDS,"participant","expName",*(l+"."+k for l in LOOPS for k in LOOP_FIELDS))
        if any(header.count(k)!=1 for k in fields):raise ValueError("design columns")
        cols={k:header.index(k) for k in fields}
        for row in rr:
            # Only design cells are retrieved, never .keys/.corr/.rt or other outcome values.
            if not row:continue
            if len(row)!=len(header):problems["row_width"]+=1;continue
            d={k:row[i] for k,i in cols.items()}
            readers.add(d["participant"])
            active=[l for l in LOOPS if d[l+".thisN"].strip() and d[l+".ran"] not in ("","0","0.0")]
            if not active:continue
            if len(active)!=1:problems["multiple_loops"]+=1;continue
            l=active[0]
            try:
                n,rep,trial,i,ran=(number(d[l+"."+k]) for k in LOOP_FIELDS)
                target=identity(d)
            except ValueError:problems["invalid_design"]+=1;continue
            if not (0<=i<len(table) and 0<=rep<2 and 0<=trial<len(table) and n==rep*len(table)+trial and ran==1):
                problems["loop_domain"]+=1;continue
            if target!=table[i]:problems["condition_mismatch"]+=1;continue
            k=(l,n)
            if k in seen:problems["duplicate_loop_trial"]+=1;continue
            seen.add(k)
            count[(l,rep,i)]+=1
            exps[d["expName"] if re.fullmatch(r"creeples[0-9]+",d["expName"]) else "other"]+=1
    expected={(l,r,i) for l in LOOPS for r in range(2) for i in range(len(table))}
    return {"matched_trials":sum(count.values()),"missing_design_cells":len(expected-set(count)),
            "repeated_design_cells":sum(n-1 for n in count.values()),"problems":dict(problems),
            "experiment_names":dict(exps),"single_reader":len(readers)==1 and "" not in readers,
            "complete":set(count)==expected and all(n==1 for n in count.values()) and not problems and len(readers)==1 and "" not in readers,
            "_readers":readers}

def main(out):
    old=verified_json(P/"training-source-20261212-01/source.json","c822a13c04da9babfb0c0b835a33d8cf246bfcc8")
    sources=verified_json(P/"training-source-20261212-02/source.json","d4f8311b3bc5c68f5c7404f19b2dd7ffaff66457")
    closed=verified_json(P/"training-source-20261212-03/source.json","5f30ead4eac539f0d3e727b763c9cd29febc6517")
    g=sources["diel_greeble_training"]; c=closed["greeble"]
    schemas=[s for s in c["schemas"] if {"key_resp_17.keys","key_resp_17.corr","key_resp_17.rt"}.issubset(s["columns"])]
    ids=sorted({i for s in schemas for i in s["ids"]})
    if len(ids)!=21:raise ValueError("naming manifest")
    byid={x["public_file_id"]:x for x in old["diel_greeble_training"]["files"]}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        sheet=next(x for x in g["condition_files"] if x["name"]=="allstim4.xlsx")
        table=[identity(d) for d in excel_table(download(sheet,root))]
        if len(table)!=30 or len(set(t[0] for t in table))!=30:raise ValueError("condition count")
        names=Counter(t[3] for t in table)
        assets=[]
        for stim,fam,ind,key in table:
            name=PurePosixPath(stim).name
            cand=[x for x in g["assets"] if x["name"]==name and x["directory"]=="stimuli/greebles"]
            if len(cand)!=1:raise ValueError("asset ambiguity")
            m=cand[0]; p=download(m,root)
            with Image.open(p) as im:
                size=list(im.size);mode=im.mode; im.verify()
            assets.append({"stim":stim,"family":fam,"individual":ind,"correct":key,"sha256":m["sha256"],"id":m["public_file_id"],"size_px":size,"mode":mode})
        def one(ident):
            try:return audit_csv(download(byid[ident],root),table)
            except Exception as e:return {"exception":type(e).__name__,"complete":False,"_readers":set()}
        with ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(one,ids))
        groups=set()
        for x in results:groups.update(x.pop("_readers"))
        follow=[]
        for m in closed["schmalz_aol"]["files"]:
            if m["extension"]==".csv" or m["extension"]==".zip" and m["size"]<=500000:
                try:
                    info={"header":csv_header(m,root)} if m["extension"]==".csv" else metadata_zip(download(m,root))
                    follow.append({"id":m["public_file_id"],"sha256":m["sha256"],**info})
                except Exception as e:follow.append({"id":m["public_file_id"],"error":type(e).__name__})
        result={"status":"DESIGN_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
                "independent_qualified":False,"source_family_independence":"unresolved; Greeble development family previously exposed",
                "workbook":{"id":sheet["public_file_id"],"sha256":sheet["sha256"],"rows":len(table),"key_multiplicities":dict(names),"unique_named_keys":sum(k!="space" and v==1 for k,v in names.items())},
                "assets":assets,"files":results,"candidate_files":len(ids),"unique_reader_groups":len(groups-{""}),
                "complete_files":sum(x["complete"] for x in results),"matched_trials":sum(x.get("matched_trials",0) for x in results),
                "schmalz_header_and_directory_only":follow}
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
