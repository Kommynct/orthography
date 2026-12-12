"""Strict source-consistent WSE development cohort; no outcome-based admission."""
import hashlib,json,re,tempfile,zipfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from decision_context_audit import source_table,candidate_words,MARKER,CONTEXT,SINGLE
from rtnet_density_source_diagnostics import WSE
from rtnet_source_audit import download

def raw_blocks(raw):
    blocks=[];cur=None;setting=None
    for line in raw.decode("latin1").splitlines():
        s=line.strip()
        m=re.fullmatch(r"This session is for (Word|NonWord|Single Letter) trials only",s,re.I)
        if m: setting=m[1].lower().replace(" letter","")
        marker=MARKER.fullmatch(s)
        if marker:
            cur={"condition":marker[1].lower(),"setting":setting,"rows":[],"bad_prefix":0,"header":False}
            blocks.append(cur);continue
        if cur is None or not s: continue
        if "Correct" in s and "Word#" in s and "Response" in s:
            cur["header"]=True;continue
        c=cur["condition"];pat=SINGLE if c=="single" else CONTEXT
        m=pat.fullmatch(line)
        if not m:
            # Raw row-like prefixes, not footer summary lines.
            if re.match(r"^\s*(?:[+-]?\d+(?:\.\d+)?\s+)?Word\s+[12]\s+(?:Left|Right)\b",line,re.I):
                cur["bad_prefix"]+=1
            continue
        d=m.groupdict();i=int(d["index"]);v=int(d["version"])-1
        cur["rows"].append((i,v,d["side"].lower(),float(d["spacing"]) if c!="single" else None,d["stim"].upper(),line))
    return blocks

def expected(base,v,c):
    t=base[2+v]
    if c=="single": return t
    if c=="word": return base[:2]+t+base[4]
    # Documented format 4-1-3-2, not an outcome-selected permutation.
    return base[4]+base[0]+t+base[1]

def classify(b,table):
    c=b["condition"];r=b["rows"]; reasons=[]
    if not b["header"] or b["bad_prefix"]: reasons.append("raw_header_or_unparsed_row")
    if b["setting"] not in (None,c): reasons.append("declared_session_disagrees")
    if not r or len(r)>(24 if c=="single" else 96): reasons.append("row_count")
    if len(set(v[0] for v in r))!=len(r): reasons.append("duplicate_word_index")
    cells=Counter((v[1],v[2],v[3]) for v in r)
    if any(n>6 for n in cells.values()): reasons.append("cell_overflow")
    mismatch=0;opposite=0
    for i,v,side,g,stim,_ in r:
        if not (0<=i<96 and v in (0,1) and side in ("left","right") and (g is None if c=="single" else g in (.2,.27,.33,.4))):
            reasons.append("design_domain");continue
        if stim!=expected(table[i],v,c):
            mismatch+=1
            if c!="single" and stim==expected(table[i],v,"nonword" if c=="word" else "word"): opposite+=1
    if mismatch: reasons.append("source_table_disagrees")
    return sorted(set(reasons)),{"rows":len(r),"mismatch":mismatch,"opposite_condition_exact":opposite}

def admit(groups,table):
    eligible=[];reasons=Counter();block_reasons=Counter();duplicates=Counter();matches=Counter();hist=Counter()
    for key,blocks in sorted(groups.items()):
        unique=[];seen={}
        for b in blocks:
            c=b["condition"]
            digest=hashlib.sha256("\n".join(r[-1] for r in b["rows"]).encode("latin1")).digest()
            key_=(c,digest)
            if key_ in seen:
                duplicates[c]+=1
                continue
            seen[key_]=True;unique.append(b)
        group_bad=[];by=Counter(b["condition"] for b in unique)
        if by["word"]!=1 or by["nonword"]!=1 or by["single"]>1: group_bad.append("ambiguous_session_inventory")
        for b in unique:
            c=b["condition"];bad,s=classify(b,table)
            for k in bad: block_reasons[(c,k)]+=1
            matches[(c,"rows")]+=s["rows"];matches[(c,"mismatches")]+=s["mismatch"]
            matches[(c,"opposite_condition_matches")]+=s["opposite_condition_exact"]
            group_bad.extend(bad)
        if group_bad:
            for k in set(group_bad): reasons[k]+=1
            continue
        eligible.append((key,unique))
        for b in unique: hist[b["condition"]]+=len(b["rows"])
    return eligible,{"candidate_parents":len(groups),"admitted_parents":len(eligible),
                     "excluded_parents":len(groups)-len(eligible),"group_exclusion_reasons":dict(reasons),
                     "block_exclusion_reasons":[{"condition":c,"reason":r,"count":n} for (c,r),n in sorted(block_reasons.items())],
                     "duplicate_exact_row_byte_blocks":dict(duplicates),
                     "design_match_diagnostics":[{"condition":c,"kind":k,"count":n} for (c,k),n in sorted(matches.items())],
                     "admitted_rows":dict(hist),"published_exact_cohort_verified":False,
                     "raw_response_values_interpreted":False}

def load(root):
    code,cp=download(root,"code",*WSE["stimulus_code"]);arc,ap=download(root,"archive",*WSE["included_archive"])
    table=source_table(code.read_bytes().decode("latin1"));groups=defaultdict(list);counts=Counter()
    with zipfile.ZipFile(arc) as z:
        members=[m for m in z.infolist() if not m.is_dir() and PurePosixPath(m.filename).suffix.lower()==".txt"]
        if len(members)!=128 or sum(m.file_size for m in members)>5000000: raise ValueError("archive inventory")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or m.file_size>100000: raise ValueError("ZIP member bound")
            raw=z.read(m);blocks=raw_blocks(raw)
            if blocks: groups[str(rel.parent)].extend(blocks)
            for b in blocks: counts[b["condition"]]+=len(b["rows"])
    if dict(counts)!={"nonword":3084,"word":3095,"single":676} or len(groups)!=32: raise ValueError("locked archive design counts")
    cohort,report=admit(groups,table)
    return table,cohort,{"sources":{"code":cp,"archive":ap},"source_row_counts":dict(counts),**report}

def main(output):
    with tempfile.TemporaryDirectory() as t:
        table,cohort,report=load(Path(t))
    report["status"]="WSE_SOURCE_ADMISSION_ONLY";report["fit_admitted"]=False;report["protected_outcomes_read"]=False
    Path(output).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":
    import sys
    main(sys.argv[1])
