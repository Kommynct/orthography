"""Strict source-consistent WSE development cohort; no outcome-based admission."""
import hashlib,json,re,tempfile,zipfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from decision_context_audit import source_table,candidate_words,MARKER,CONTEXT,SINGLE
from rtnet_density_source_diagnostics import WSE
from rtnet_source_audit import download

# Original C source lines 291, 309 and 312: summary records contain
# separation, version, side, trial count, and decimal percentage or "no data".
# Recognize only within an explicitly introduced summary after the raw rows.
SUMMARY_HEADER=re.compile(r"^Separation\s+Version\s+Side\s+Trials\s+Correct$")
SUMMARY_ROW=re.compile(r"^\s*\d+\.\d{2}\s+Word\s+[12]\s+(?:Left|Right)\s+\d+\s+(?:\d+\.\d|no data)\s*$")
PREFIX=re.compile(r"^\s*(?:[+-]?\d+(?:\.\d+)?\s+)?Word\s+[12]\s+(?:Left|Right)\b",re.I)

def token_kind(token):
    # Grammar classes only; no numerical or response values emitted.
    if re.fullmatch(r"[A-Za-z]{4}",token): return "letters4"
    if re.fullmatch(r"\d+",token): return "integer"
    if re.fullmatch(r"[+-]?\d+\.\d+",token): return "decimal"
    if len(token)==1: return "single_character"
    return "other"

def raw_blocks(raw):
    blocks=[];cur=None;setting=None;summary=False
    for line in raw.decode("latin1").splitlines():
        s=line.strip()
        m=re.fullmatch(r"This session is for (Word|NonWord|Single Letter) trials only",s,re.I)
        if m: setting=m[1].lower().replace(" letter","")
        marker=MARKER.fullmatch(s)
        if marker:
            cur={"condition":marker[1].lower(),"setting":setting,"rows":[],"bad_prefix":0,"header":False,
                 "footer_candidates":[],"unmatched_shapes":[],"summary_headers":0,"footer_rows":0}
            blocks.append(cur);summary=False;continue
        if cur is None or not s: continue
        if SUMMARY_HEADER.fullmatch(s):
            summary=True;cur["summary_headers"]+=1;continue
        if "Correct" in s and "Word#" in s and "Response" in s:
            cur["header"]=True;summary=False;continue
        c=cur["condition"];pat=SINGLE if c=="single" else CONTEXT
        m=pat.fullmatch(line)
        if not m:
            p=PREFIX.match(line)
            if p:
                # Do not parse summary correctness, raw correctness or response values.
                cur["footer_candidates"].append((len(cur["rows"]),summary and cur["header"] and bool(SUMMARY_ROW.fullmatch(line)),
                    tuple(token_kind(t) for t in line[p.end():].split())))
            continue
        d=m.groupdict();i=int(d["index"]);v=int(d["version"])-1
        cur["rows"].append((i,v,d["side"].lower(),float(d["spacing"]) if c!="single" else None,d["stim"].upper(),line))
        summary=False
    for b in blocks:
        n=len(b["rows"])
        for before,certified,shape in b.pop("footer_candidates"):
            where="before_first" if before==0 else ("after_last" if before==n else "between")
            if certified and where=="after_last":
                b["footer_rows"]+=1
            else:
                b["bad_prefix"]+=1
                b["unmatched_shapes"].append((where,certified,shape))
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
                # Same raw rows cannot hide a conflicting declaration or malformed record.
                if (b["setting"], b["header"], b["bad_prefix"]) != seen[key_]:
                    unique.append(b)
                continue
            seen[key_]=(b["setting"], b["header"], b["bad_prefix"]);unique.append(b)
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
    table=source_table(code.read_bytes().decode("latin1"));groups=defaultdict(list);counts=Counter();footer=Counter();unmatched=Counter();headers=Counter()
    with zipfile.ZipFile(arc) as z:
        members=[m for m in z.infolist() if not m.is_dir() and PurePosixPath(m.filename).suffix.lower()==".txt"]
        if len(members)!=128 or sum(m.file_size for m in members)>5000000: raise ValueError("archive inventory")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or m.file_size>100000: raise ValueError("ZIP member bound")
            raw=z.read(m);blocks=raw_blocks(raw)
            if blocks: groups[str(rel.parent)].extend(blocks)
            for b in blocks:
                c=b["condition"];counts[c]+=len(b["rows"]);footer[c]+=b["footer_rows"];headers[c]+=b["summary_headers"]
                for where,certified,shape in b["unmatched_shapes"]: unmatched[(c,where,certified,shape)]+=1
    if dict(counts)!={"nonword":3084,"word":3095,"single":676} or len(groups)!=32: raise ValueError("locked archive design counts")
    cohort,report=admit(groups,table)
    return table,cohort,{"sources":{"code":cp,"archive":ap},"source_row_counts":dict(counts),
                         "certified_footer_rows":dict(footer),"summary_headers":dict(headers),
                         "unresolved_prefix_grammar":[{"condition":c,"position":w,"matches_summary":v,"token_kinds":list(k),"count":n} for (c,w,v,k),n in sorted(unmatched.items())],**report}

def main(output):
    with tempfile.TemporaryDirectory() as t:
        table,cohort,report=load(Path(t))
    report["status"]="WSE_SOURCE_ADMISSION_ONLY";report["fit_admitted"]=False;report["protected_outcomes_read"]=False
    Path(output).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":
    import sys
    main(sys.argv[1])
