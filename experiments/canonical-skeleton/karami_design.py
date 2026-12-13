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

def project(exp,raw,excluded,blocks,coords):
    require(raw.ndim==2 and raw.shape[1]==9,"documented choice matrix width")
    # MAT decompression is unavoidable. Select only documented design columns; never inspect 7-9.
    d=np.asarray(raw[:,:6],dtype=float)
    ids=integers(d[:,0],"reader codes")
    phases=integers(d[:,1],"phase codes")
    days=integers(np.where(np.isnan(d[:,2]),-1,d[:,2]),"day codes")
    stim=integers(d[:,3],"stimulus codes")
    bits=integers(d[:,4:6],"target feature bits")
    require(np.all(np.isin(phases,[5,6,7,8])) and np.all((stim>=1)&(stim<=36)),"phase or stimulus support")
    require(np.all(bits==(coords[stim]>=3)),"target feature mapping")
    require(np.all(np.isin(days[phases==6],[1,2,3,4])) and np.all(days[phases!=6]==-1),"phase day mapping")
    ex=set(integers(np.asarray(excluded).ravel(),"source exclusion codes").tolist())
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
          "held_readers":len(held),"eligible_rows":len(table),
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
            report["stage"]="design_projection"
            coords=geometry(a["STIM"])
            report["stimulus_grid"]=a["STIM"].astype(int).tolist()
            tables=[]
            report["experiments"]=[]
            for exp in (1,2):
                i=exp-1
                raw=a["MainChoiceData"][0,i]
                # Report dimensions only on partial failure, not original reader identifiers or choices.
                report.setdefault("source_shapes",{})[str(exp)]={"choice_matrix":list(raw.shape),
                    "block_array":list(a["TrainingBlock_IX"][0,i].shape),"exclusion_array":list(a["ExcludedSubjects"][0,i].shape)}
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
                "stimulus codes","target feature bits","phase or stimulus support","target feature mapping","phase day mapping",
                "source exclusion codes","eligible readers","block codes","source block row parity","reader phase coverage",
                "chronological training days","training before test/transfer","documented choice matrix width","reader support"
            } else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
