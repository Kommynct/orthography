"""Response grammar diagnosis of already admitted developmental naming rows; no model fitting."""
import ast
import csv
import json
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path
from greeble_transfer import key
from learned_identity_design import P, LOOPS, FIELDS, audit_csv, identity, number
from learned_identity_closure import verified_json
from recognition_source_followup import download

def candidate(s,classes):
    # Return only grammar classes, not key values or trial identifiers.
    if not s.strip():return "empty",None
    s=s.strip()
    if s.lower() in ("none","na","nan","[]"):return "missing",None
    try:x=ast.literal_eval(s)
    except (ValueError,SyntaxError):x=None
    if isinstance(x,str):return "quoted_single",x
    if isinstance(x,(list,tuple)):
        if len(x)==1 and isinstance(x[0],str):return "singleton_container",x[0]
        if all(isinstance(t,str) for t in x):return "multiple_string_container_"+str(min(9,len(x))),None
        return "nonstring_container",None
    if re.fullmatch(r"[A-Za-z0-9_]+",s):return "plain_token",s
    if len(s)==1:return "single_codepoint_"+unicodedata.category(s),s
    if all(c.isprintable() and not c.isspace() for c in s) and len(s)<=40:
        return "printable_nonspace_token",s
    return "unresolved_"+str(min(40,len(s))),None

def audit(paths,table,classes):
    enc=Counter();failure=Counter();parity=Counter();unresolved=Counter();raw_count=0
    for p in paths:
        if not audit_csv(p,table)["complete"]:raise ValueError("design mismatch")
        with p.open(encoding="utf-8-sig",newline="") as f:
            rr=csv.DictReader(f)
            for row in rr:
                active=[l for l in LOOPS if row[l+".thisN"].strip() and row[l+".ran"] not in ("","0","0.0")]
                if not active:continue
                if len(active)!=1:raise ValueError("loop overlap")
                i=number(row[active[0]+".thisIndex"])
                if identity({k:row[k] for k in FIELDS})!=table[i]:raise ValueError("condition mismatch")
                raw_count+=1
                raw=row["key_resp_17.keys"];corr=row["key_resp_17.corr"].strip()
                grammar,parsed=candidate(raw,classes);enc[grammar]+=1
                try:key(raw);old=True
                except ValueError:old=False;failure[grammar]+=1
                stored=None if corr.lower() in ("","none","na","nan") else number(corr)
                if parsed is None and grammar not in ("empty","missing"):
                    unresolved[(grammar,"correct" if stored==1 else "wrong" if stored==0 else "missing")]+=1
                elif parsed is None and stored is None:parity[(grammar,"missing_key_and_corr")]+=1
                else:
                    outcome="agree" if stored==int(parsed==table[i][3]) else "disagree"
                    parity[(grammar,outcome)]+=1
    return {"opportunities":raw_count,"encoding_counts":dict(enc),"old_parser_failure_counts":dict(failure),
            "candidate_parity":[{"grammar":g,"status":s,"n":n} for (g,s),n in sorted(parity.items())],
            "unresolved":[{"grammar":g,"stored_correctness":s,"n":n} for (g,s),n in sorted(unresolved.items())]}

def main(out):
    old=verified_json(P/"training-source-20261212-01/source.json","c822a13c04da9babfb0c0b835a33d8cf246bfcc8")
    closed=verified_json(P/"training-source-20261212-03/source.json","5f30ead4eac539f0d3e727b763c9cd29febc6517")
    design=verified_json(P/"training-source-20261212-04/source.json","bb4b72d4adf33855489b2d0086d67a746a856f59")
    table=[(a["stim"],a["family"],a["individual"],a["correct"]) for a in design["assets"]]
    classes={t[3] for t in table}
    ids=sorted({i for s in closed["greeble"]["schemas"] if "key_resp_17.keys" in s["columns"] for i in s["ids"]})
    byid={x["public_file_id"]:x for x in old["diel_greeble_training"]["files"]}
    if len(ids)!=21:raise ValueError("manifest")
    with tempfile.TemporaryDirectory() as tmp:
        paths=[download(byid[i],Path(tmp)) for i in ids]
        result=audit(paths,table,classes)
    result.update(status="DEVELOPMENT_EXPOSED_GRAMMAR_ONLY",protected_outcomes_read=False,independent_qualified=False,models_fit=False)
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
