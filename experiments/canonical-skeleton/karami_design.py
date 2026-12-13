"""Karami design-only projection; never select response or accuracy columns."""
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from numeral_conjunction_schema import acquire, require, zip_directory, FIG_ID, FIG_SIZE, FIG_MD5
from numeral_conjunction_linkage import ROOT, ZIP_SHA, manifest, digest, mat_metadata

LINK=ROOT/"results/numeral-conjunction-linkage/numeral-conjunction-linkage-20261212-01/source.json"
LINK_BLOB="c0ec5b596e591cd8e3420dc8db3efac5ded5bc39"
LINK_SHA="97f20bf7c7dd77aca82a1952137c7d8fa772258db84ddae7fc3da977f00b3752"
VARIABLES=("MainChoiceData","STIM","ExcludedSubjects","TrainingBlock_IX","SubjectsPerceptualLevels")
DOC_NAMES=("README_DATA.txt","mixedGLM_on_Choice.m","RLDVmodel.m")
COLS=("experiment","source_row","reader","phase","day","stimulus","orientation_level","color_level","held_reader","prior_training","block")
LEVELS=np.array([.2,.3,.4,.6,.7,.8])
SEED="karami-design-v1"

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes(1)+raw).hexdigest()

def pinned_members():
    raw=LINK.read_bytes()
    require(blob(raw)==LINK_BLOB and digest(raw)==LINK_SHA,"linkage pin")
    j=json.loads(raw)
    require(j["status"]=="NUMERAL_CONJUNCTION_LINKAGE_ONLY" and not j["errors"] and
            not j["human_outcome_values_read"] and not j["protected_outcomes_read"],"linkage status")
    k=j["karami"]
    require(not k["errors"] and not k["array_values_read"] and len(k["members"])==26,"linkage members")
    members={}
    for v in VARIABLES:
        hits=[m for m in k["members"] if [x["name"] for x in m.get("variables",[])]==[v]]
        require(len(hits)==1,"unique variable pin")
        members[v]=hits[0]
    return members

def source_statements(z,byhash,prior):
    j=json.loads(LINK.read_bytes())
    result={}
    for name in DOC_NAMES:
        hits=[m for m in j["karami"]["members"] if m.get("source_name")==name]
        require(len(hits)==1,"unique source statement pin")
        pin=hits[0]
        raw=z.read(byhash[pin["path_sha256"]])
        require(len(raw)==pin["bytes"] and digest(raw)==pin["sha256"],"source statement pin")
        lines=raw.decode("utf-8-sig").splitlines()
        if name=="README_DATA.txt":
            # Exact schema lines only, including previously omitted binary code notation.
            numbers=list(range(38,64))+list(range(83,93))+list(range(119,122))
            selected=[(n,lines[n-1]) for n in numbers]
        else:
            # Limited static mapping expressions, not author fitted parameters/results.
            bounds=(15,80) if name=="mixedGLM_on_Choice.m" else (23,65)
            selected=[(i,line.strip()) for i,line in enumerate(lines,1)
                      if bounds[0]<=i<=bounds[1] and len(line)<=250 and
                      any(s in line.lower() for s in ("oricolormat","chc(","chc =","chc=","num2str","dec2bin","str2num","sprintf","str2double","stimx","[o c]","cds=","cds =","cdsp(","secsp","de2bi2"))]
        result[name]={"sha256":pin["sha256"],"lines":[{"line":i,"text":line} for i,line in selected]}
    helpers=[m for m in prior["members"] if m.get("source_name")=="de2bi2.m"]
    require(len(helpers)==1,"helper path pin")
    h=helpers[0]
    raw=z.read(byhash[h["path_sha256"]])
    require(len(raw)==h["bytes"]==301,"helper size pin")
    result["de2bi2.m"]={"sha256":digest(raw),"lines":[{"line":i,"text":v}
        for i,v in enumerate(raw.decode("utf-8-sig").splitlines(),1)]}
    return result

def source(path):
    _,prior=manifest()
    require(zip_directory(path)["members"]==prior["members"],"zip directory parity")
    pins=pinned_members()
    result={}
    with zipfile.ZipFile(path) as z:
        byhash={digest(x.filename.encode()):x for x in z.infolist() if not x.is_dir()}
        for v,m in pins.items():
            require(m["path_sha256"] in byhash,"member path pin")
            raw=z.read(byhash[m["path_sha256"]])
            require(len(raw)==m["bytes"] and digest(raw)==m["sha256"] and
                    mat_metadata(raw)==m["variables"],"member pin")
            if v=="SubjectsPerceptualLevels":
                # Individual psychometric calibration is not an outcome-blind physical observer input.
                continue
            arr=loadmat(io.BytesIO(raw),variable_names=[v],verify_compressed_data_integrity=True)[v]
            require(tuple(arr.shape)==tuple(m["variables"][0]["shape"]),"variable shape")
            result[v]=arr
        result["source_statements"]=source_statements(z,byhash,prior)
    return result

def integers(a,msg):
    a=np.asarray(a)
    require(np.isfinite(a).all() and np.all(a==np.floor(a)),msg)
    return a.astype(np.int64)

def geometry(stim):
    s=integers(stim,"stimulus integers")
    require(s.shape==(6,6) and np.array_equal(np.sort(s.ravel()),np.arange(1,37)),"stimulus grid")
    coords=np.empty((37,2),dtype=np.int64)
    coords[s.ravel()]=np.column_stack(np.unravel_index(np.arange(36),s.shape))
    return coords

def held_groups(exp,readers):
    # Only source-design reader membership enters partition.
    ordered=sorted(readers,key=lambda r:hashlib.sha256(f"{SEED}|{exp}|{r}".encode()).hexdigest())
    require(len(ordered)>=3,"reader support")
    return set(ordered[:len(ordered)//3])

def target_mapping(stim,packed,coords):
    codes=integers(packed,"target packed codes")
    bits=(coords[stim]>=3).astype(int)
    require(np.array_equal(codes,2*bits[:,0]+bits[:,1]),"exact documented target parity")
    return [{"orientation":o,"color":c,"source_code":2*o+c} for o in (0,1) for c in (0,1)]

RAW_COLS=("experiment","source_row","anonymous_group","phase","day","stimulus","target_code","block","source_excluded")

def raw_projection(exp,raw,excluded,blocks):
    require(raw.ndim==2 and raw.shape[1]==7,"documented choice matrix width")
    d=np.asarray(raw[:,:5],dtype=float)
    ids=integers(d[:,0],"reader codes")
    phase=integers(d[:,1],"phase codes")
    days=integers(np.where(np.isnan(d[:,2]),-1,d[:,2]),"day codes")
    stim=integers(d[:,3],"stimulus codes")
    code=integers(d[:,4],"target packed codes")
    require(np.all((stim>=1)&(stim<=36)),"stimulus support")
    ex=integers(np.asarray(excluded).ravel(),"source exclusion codes")
    b=integers(np.asarray(blocks).ravel(),"block codes")
    require(len(b)==len(d),"source block row parity")
    _,anon=np.unique(ids,return_inverse=True)
    return np.column_stack([np.full(len(d),exp),np.arange(len(d)),anon,phase,days,stim,code,b,np.isin(ids,ex)]).astype(np.int64)

def design_metadata(d,coords):
    phase,days,stim,code,b,excluded=d[:,3:].T
    expected=2*(coords[stim,0]>=3).astype(int)+(coords[stim,1]>=3).astype(int)
    counts=[]
    for (ph,st,k,ex),n in zip(*np.unique(np.column_stack([phase,stim,code,excluded]),axis=0,return_counts=True)):
        counts.append([int(ph),int(st),int(k),int(ex),int(n)])
    summary=[]
    for ph in np.unique(phase):
        for ex in (0,1):
            mask=(phase==ph)&(excluded==ex)
            summary.append({"phase":int(ph),"source_excluded":bool(ex),"rows":int(mask.sum()),
                            "target_mismatches":int(np.sum(mask&(code!=expected))),
                            "observed_target_codes":sorted(set(map(int,code[mask])))})
    return {"phase_target_parity":summary,"phase_stimulus_target_counts":counts,
            "phase_day_counts":[[int(ph),int(day),int(np.sum((phase==ph)&(days==day)))]
                                for ph,day in np.unique(np.column_stack((phase,days)),axis=0)],
            "block_counts":{str(k):int(np.sum(b==k)) for k in np.unique(b)},
            "row_count":len(d)}

def project(exp,raw,excluded,blocks,coords):
    require(raw.ndim==2 and raw.shape[1]==7,"documented choice matrix width")
    # Only columns 1-5: source reader, phase, day, stimulus, packed target.
    # MAT decompression materializes columns 6-7; never select or interpret them.
    d=np.asarray(raw[:,:5],dtype=float)
    ids=integers(d[:,0],"reader codes")
    phases=integers(d[:,1],"phase codes")
    days=integers(np.where(np.isnan(d[:,2]),-1,d[:,2]),"day codes")
    stim=integers(d[:,3],"stimulus codes")
    require(np.all(np.isin(phases,[5,6,7,8])) and np.all((stim>=1)&(stim<=36)),"phase or stimulus support")
    require(np.all(np.isin(days[phases==6],[1,2,3,4])) and np.all(days[phases!=6]==-1),"phase day mapping")
    ex=set(integers(np.asarray(excluded).ravel(),"source exclusion codes").tolist())
    eligible=~np.isin(ids,list(ex))
    mapping=target_mapping(stim[eligible],d[eligible,4],coords)
    groups=sorted(set(ids)-ex)
    require(len(groups)>=3,"eligible readers")
    b=integers(np.asarray(blocks).ravel(),"block codes")
    require(len(b)==len(d) and np.all(np.isin(b,[0,1,2])),"source block row parity")
    held=held_groups(exp,list(range(len(groups))))
    all_rows=[]
    for group,key in enumerate(groups):
        rows=np.flatnonzero(ids==key)
        train=phases[rows]==6
        require(np.any(train) and set(phases[rows])=={5,6,7,8},"reader phase coverage")
        require(np.all(np.diff(days[rows[train]])>=0),"chronological training days")
        # Require training before transfer and test; no inferred reordering.
        require(np.all(train[:int(train.sum())]) and not np.any(train[int(train.sum()):]),"training before test/transfer")
        prior=np.cumsum(train,dtype=np.int64)-train
        all_rows.append(np.column_stack([np.full(len(rows),exp),rows,np.full(len(rows),group),phases[rows],
            days[rows],stim[rows],coords[stim[rows]],np.full(len(rows),int(group in held)),prior,b[rows]]))
    table=np.concatenate(all_rows)
    table=table[np.argsort(table[:,1],kind="stable")]
    info={"experiment":exp,"source_rows":len(d),"source_reader_count":len(set(ids)),
          "source_excluded_reader_count":len(set(ids)&ex),"eligible_readers":len(groups),
          "held_readers":len(held),"eligible_rows":len(table),"target_mapping":mapping,
          "phase_reader_partition_counts":{str(k):[int(np.sum((table[:,3]==k)&(table[:,8]==h))) for h in (0,1)] for k in (5,6,7,8)},
          "training_rows_per_reader_range":[int(min(np.sum((table[:,2]==r)&(table[:,3]==6)) for r in range(len(groups)))),
              int(max(np.sum((table[:,2]==r)&(table[:,3]==6)) for r in range(len(groups))))]}
    return table,info

def inspect(dest):
    report={"status":"KARAMI_DESIGN_PARTIAL","stage":"pins","errors":[],"human_outcome_values_read":False,
            "response_columns_selected":False,"protected_outcomes_read":False,"independent_qualified":False,
            "zip_sha256":ZIP_SHA,"linkage_blob":LINK_BLOB,"columns":list(COLS),"source_experiments":[1,2]}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.zip"
            acquire(f"https://api.figshare.com/v2/file/download/{FIG_ID}",p,FIG_SIZE,sha256=ZIP_SHA,md5=FIG_MD5)
            report["stage"]="member_verification"
            a=source(p)
            report["verified_variables"]=list(VARIABLES)
            report["source_statements"]=a["source_statements"]
            report["stage"]="design_projection"
            coords=geometry(a["STIM"])
            report["stimulus_grid"]=a["STIM"].astype(int).tolist()
            tables=[]
            projections=[]
            report["experiments"]=[]
            for exp in (1,2):
                i=exp-1
                raw=a["MainChoiceData"][0,i]
                report.setdefault("source_shapes",{})[str(exp)]={"choice_matrix":list(raw.shape),
                    "block_array":list(a["TrainingBlock_IX"][0,i].shape),"exclusion_array":list(a["ExcludedSubjects"][0,i].shape)}
                d=raw_projection(exp,raw,a["ExcludedSubjects"][0,i],a["TrainingBlock_IX"][0,i])
                projections.append(d)
                report.setdefault("design_metadata",{})[str(exp)]=design_metadata(d,coords)
            # Preserve exact minimal anonymized design even if a subsequent certification fails.
            raw_design=np.concatenate(projections)
            raw_path=dest/"unvalidated_design.npz"
            np.savez_compressed(raw_path,design=raw_design,stimulus_grid=a["STIM"].astype(np.int64))
            report["unvalidated_design"]={"sha256":digest(raw_path.read_bytes()),"shape":list(raw_design.shape),
                "columns":list(RAW_COLS),"rows_sha256":digest(raw_design.tobytes()),
                "certified_for_prediction":False}
            require(all(v["target_mismatches"]==0 for j in report["design_metadata"].values()
                        for v in j["phase_target_parity"] if not v["source_excluded"]),"exact documented target parity")
            for exp in (1,2):
                i=exp-1
                raw=a["MainChoiceData"][0,i]
                table,info=project(exp,raw,a["ExcludedSubjects"][0,i],a["TrainingBlock_IX"][0,i],coords)
                tables.append(table)
                report["experiments"].append(info)
        design=np.concatenate(tables)
        path=dest/"design.npz"
        np.savez_compressed(path,design=design,levels=LEVELS,stimulus_grid=a["STIM"].astype(np.int64))
        report["design"]={"sha256":digest(path.read_bytes()),"shape":list(design.shape),
            "rows_sha256":digest(design.astype(np.int64).tobytes())}
        report["status"]="KARAMI_DESIGN_ONLY"
        report["stage"]="complete"
    except Exception as e:
        report["errors"].append({"stage":report["stage"],"exception":type(e).__name__,
            "check":str(e) if isinstance(e,ValueError) and str(e) in {
                "linkage pin","linkage status","linkage members","unique variable pin","zip directory parity","member path pin",
                "member pin","variable shape","stimulus integers","stimulus grid","reader codes","phase codes","day codes",
                "stimulus codes","target packed codes","exact documented target parity","phase or stimulus support","stimulus support","phase day mapping",
                "helper path pin","helper size pin","unique source statement pin","source statement pin",
                "source exclusion codes","eligible readers","block codes","source block row parity","reader phase coverage",
                "chronological training days","training before test/transfer","documented choice matrix width","reader support"
            } else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
