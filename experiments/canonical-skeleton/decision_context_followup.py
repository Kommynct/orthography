"""Source-only targeted follow-up for Exp2/3 and contextual table mismatches."""
import hashlib,json,re,tempfile,zipfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from decision_context_audit import osf_files,source_table,candidate_words,project,MARKER,CONTEXT,SINGLE
from rtnet_density_source_diagnostics import WSE
from rtnet_source_audit import download

def methods(root):
    inv=osf_files("d2b9v"); result={"tree_complete":inv["complete"],"pages":inv["pages"],"sources":[],"file_counts":{}}
    counts=Counter()
    for f in inv["files"]:
        folder=f["folder"];counts[(folder,f["extension"])]+=1
        if not (folder.startswith(("Experiment 2/","Experiment 3/")) and "organize behavioral responses" in folder and f["extension"]==".m" and f["code_name"] and f["sha256"] and f["download_id"] and isinstance(f["bytes"],int) and 0<f["bytes"]<=250000): continue
        path,prov=download(root,"cleanup_"+str(len(result["sources"])),f["download_id"],f["bytes"],f["sha256"])
        # Author source code only, not raw participant values or file contents.
        lines=path.read_text(encoding="utf-8",errors="replace").splitlines()
        result["sources"].append({"folder":folder,"name":f["code_name"],"download_id":f["download_id"],"provenance":prov,
                                  "source_lines":[{"line":i+1,"code":s[:240]} for i,s in enumerate(lines) if re.search(r"respPattern|resp1|resp2|target|correct|pair|option|response|wrong|condition|nStim|data\.",s,re.I)]})
    result["file_counts"]=[{"folder":k[0],"extension":k[1],"count":v} for k,v in sorted(counts.items())]
    return result

def context(root):
    code,cp=download(root,"code",*WSE["stimulus_code"]);arc,ap=download(root,"archive",*WSE["included_archive"])
    table=source_table(code.read_bytes().decode("latin1"))
    matches=Counter();bad=Counter();blockcounts=Counter();sessions=defaultdict(list);settings=Counter()
    inventory=Counter()
    with zipfile.ZipFile(arc) as z:
        members=[m for m in z.infolist() if not m.is_dir() and PurePosixPath(m.filename).suffix.lower()==".txt"]
        if len(members)!=128 or sum(m.file_size for m in members)>5000000: raise ValueError("archive bounds")
        for m in members:
            rel=PurePosixPath(m.filename)
            if rel.is_absolute() or ".." in rel.parts or m.file_size>100000: raise ValueError("archive path")
            raw=z.read(m); rows=[]; condition=None; has_raw=False
            for line in raw.decode("latin1").splitlines():
                marker=MARKER.fullmatch(line.strip())
                if marker:
                    if condition is not None: sessions[str(rel.parent)].append((condition,rows))
                    condition=marker[1].lower();rows=[];has_raw=True
                    continue
                # Project only source display settings, no identity or demographic lines.
                if re.match(r"^\s*(Font |Letter lum |Nonword format |Pretest delay |This session is for )",line,re.I):
                    settings[line.strip()[:160]]+=1
                if condition is None: continue
                mm=(SINGLE if condition=="single" else CONTEXT).fullmatch(line)
                if not mm: continue
                d=mm.groupdict(); i=int(d["index"]);v=int(d["version"])-1;stim=d["stim"].upper()
                rows.append((i,v,d["side"].lower(),d.get("spacing"),stim))
                if not 0<=i<96: raise ValueError("word index")
                target=stim[2] if len(stim)==4 else stim
                exact=stim in candidate_words(table[i],v,condition)
                # Compare design hypotheses, no response fields. No fit or admission.
                same_target=target==table[i][2+v]
                alternate=stim in candidate_words(table[i],1-v,condition)
                elsewhere=[j for j,b in enumerate(table) if stim in candidate_words(b,v,condition)]
                matches[(condition,"exact")]+=int(exact)
                if not exact:
                    matches[(condition,"target_matches_index")]+=int(same_target)
                    matches[(condition,"alternate_version_matches")]+=int(alternate)
                    matches[(condition,"unique_other_index")]+=int(len(elsewhere)==1)
                    matches[(condition,"any_other_index")]+=int(bool(elsewhere))
                    matches[(condition,"no_table_match")]+=int(not elsewhere)
                    # Source-only stimulus text and C-table alternatives, not a reader record.
                    bad[(condition,i,v,stim,"|".join(sorted(candidate_words(table[i],v,condition))))]+=1
            if condition is not None: sessions[str(rel.parent)].append((condition,rows))
            inventory["raw_text_files" if has_raw else "nonraw_text_files"]+=1
    duplicate=[]
    for values in sessions.values():
        groups=defaultdict(list)
        for c,r in values:
            groups[c].append(r);blockcounts[(c,len(r))]+=1
        for c,rs in groups.items():
            if len(rs)>1:
                sets=[set(v) for v in rs]
                duplicate.append({"condition":c,"block_lengths":[len(r) for r in rs],
                                  "same_design_as_set":all(s==sets[0] for s in sets),
                                  "same_design_in_order":all(r==rs[0] for r in rs),
                                  "pair_overlap":len(sets[0]&sets[1]) if len(sets)==2 else None})
    return {"sources":{"code":cp,"archive":ap},"inventory":dict(inventory),"candidate_parent_groups":len(sessions),
            "mismatch_hypotheses":[{"condition":c,"kind":k,"count":v} for (c,k),v in sorted(matches.items())],
            "distinct_mismatch_designs":[{"condition":c,"index":i,"version":v,"stimulus":s,"source_expected":e,"count":n} for (c,i,v,s,e),n in sorted(bad.items())],
            "block_count_histogram":[{"condition":c,"rows":n,"blocks":v} for (c,n),v in sorted(blockcounts.items())],
            "duplicate_session_design_only":duplicate,"display_setting_histogram":dict(settings),
            "participant_response_values_interpreted":False,"fit_admitted":False}

def main(output):
    result={"status":"DECISION_CONTEXT_FOLLOWUP_SOURCE_ONLY","protected_outcomes_read":False,"sources":{}}
    with tempfile.TemporaryDirectory() as d:
        for n,fn in (("decision_cleanup",methods),("context",context)):
            root=Path(d)/n;root.mkdir()
            try:result["sources"][n]=fn(root)
            except Exception as e:result["sources"][n]={"status":"FAILED","exception_type":type(e).__name__}
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    import sys
    main(sys.argv[1])
