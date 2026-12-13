"""Certify the existing outcome-blind Karami archive without reacquisition."""
import io
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from karami_design import ROOT, RAW_COLS, COLS, LEVELS, blob, digest, geometry, held_groups, require

PRIOR=ROOT/"results/karami-design/karami-design-20261213-03"
REPORT_BLOB="1c4b4cec40ceb7c93df22e84293c38bd0c8dd0b4"
REPORT_SHA="bd6b662386a2110b2f46fb53c3875f8a33dda48585962ab2a6bb619832892c0f"
DESIGN_BLOB="7ce2f8566586ad08c009c8cd11b62a0924469ebc"
DESIGN_SHA="2c7f4a1e4626fb239f17d5c2a47419fd0a7c14a1216c4e6734fd8bba0b0063a6"
ROW_SHA="4802538c62ab75a7f4afc0582e802d177833565208dec9fb2daeaf25f396aebb"
COUNTS={1:(94152,74772,19),2:(81144,69084,18)}

def load_prior():
    raw=(PRIOR/"source.json").read_bytes()
    require(blob(raw)==REPORT_BLOB and digest(raw)==REPORT_SHA,"report pin")
    j=json.loads(raw)
    require(j["status"]=="KARAMI_DESIGN_PARTIAL" and not j["human_outcome_values_read"] and
            not j["response_columns_selected"] and not j["protected_outcomes_read"] and
            j["unvalidated_design"]["columns"]==list(RAW_COLS) and
            j["unvalidated_design"]["sha256"]==DESIGN_SHA and
            not j["unvalidated_design"]["certified_for_prediction"],"prior status")
    raw=(PRIOR/"unvalidated_design.npz").read_bytes()
    require(blob(raw)==DESIGN_BLOB and digest(raw)==DESIGN_SHA,"design pin")
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        require(set(z.files)=={"design","stimulus_grid"},"archive keys")
        d=z["design"]; grid=z["stimulus_grid"]
    require(d.shape==(175296,9) and d.dtype==np.int64 and digest(d.tobytes())==ROW_SHA and
            np.array_equal(grid,j["stimulus_grid"]),"archive parity")
    require(np.array_equal(grid,np.arange(1,37).reshape(6,6)),"grid parity")
    require(set(d[:,0])=={1,2},"experiment support")
    return d,grid

def source_code(stim,coords):
    bits=(coords[stim]>=3).astype(np.int64)
    return bits[:,0]+2*bits[:,1]

def phase_runs(rows):
    # Preserve actual file order. Only design labels are used.
    labels=[(int(ph),int(day),int(block)) for ph,day,block in rows[:,[3,4,7]]]
    runs=[]
    for label in labels:
        if runs and tuple(runs[-1][:3])==label:
            runs[-1][3]+=1
        else:
            runs.append([*label,1])
    return runs

def diagnostic(d,coords):
    exp=int(d[0,0])
    require(np.array_equal(d[:,1],np.arange(len(d))) and np.all(np.isin(d[:,8],[0,1])) and
            np.all(np.isin(d[:,3],np.arange(1,9))),"raw row and phase parity")
    elig=d[(d[:,8]==0)&(d[:,3]>=5)]
    require(len(d)==COUNTS[exp][0] and len(elig)==COUNTS[exp][1] and
            len(np.unique(elig[:,2]))==COUNTS[exp][2],"frozen cohort counts")
    code=source_code(elig[:,5],coords)
    old=2*(coords[elig[:,5],0]>=3).astype(int)+(coords[elig[:,5],1]>=3).astype(int)
    result={"experiment":exp,"source_rows":len(d),"eligible_conjunction_rows":len(elig),
            "excluded_psychometric_rows":int((d[:,3]<5).sum()),
            "documented_encoding_mismatches":int(np.sum(elig[:,6]!=old)),
            "actual_encoding_mismatches":int(np.sum(elig[:,6]!=code)),
            "readers":[]}
    for reader in np.unique(elig[:,2]):
        rows=elig[elig[:,2]==reader]
        all_rows=d[d[:,2]==reader]
        result["readers"].append({"anonymous_group":int(reader),
            "phase_counts":{str(k):int(np.sum(rows[:,3]==k)) for k in (5,6,7,8)},
            "phase_day_block_runs":phase_runs(rows),
            "all_phase_runs":phase_runs(all_rows)})
    return elig,result

def chronology(rows):
    phase=rows[:,3]; day=rows[:,4]; block=rows[:,7]
    train=phase==6
    require(np.any(train) and np.any(phase==5),"training and test support")
    require(np.all(np.isin(day[train],[1,2,3,4,5])) and np.all(day[~train]==-1),"phase day parity")
    require(np.all(np.isin(block,[0,1,2])) and np.all(block[~train]==0),"phase block parity")
    require(np.all(np.diff(day[train])>=0),"chronological training days")
    early=np.flatnonzero(train&(day<=4)); late=np.flatnonzero(train&(day==5))
    tests=np.flatnonzero(phase==5); transfers=np.flatnonzero(np.isin(phase,[7,8]))
    require(len(early)>0 and early[-1]<tests[0],"day1-4 before test")
    if len(transfers):
        require(tests[-1]<transfers[0] and np.flatnonzero(train)[-1]<transfers[0],"test and training before transfer")
    if len(late):
        require(early[-1]<late[0],"day5 after early training")
        require(late[-1]<tests[0] or tests[-1]<late[0],"day5 not interleaved with test")
    # Raw row order defines only earlier scheduled conjunction trials.
    return np.cumsum(train,dtype=np.int64)-train

def certify(elig,coords):
    exp=int(elig[0,0])
    require(np.array_equal(elig[:,6],source_code(elig[:,5],coords)),"actual target parity")
    groups=np.unique(elig[:,2])
    held=held_groups(exp,list(range(len(groups))))
    all_rows=[]
    for r,key in enumerate(groups):
        rows=elig[elig[:,2]==key]
        prior=chronology(rows)
        all_rows.append(np.column_stack([rows[:,:2],np.full(len(rows),r),rows[:,3:6],
            coords[rows[:,5]],np.full(len(rows),int(r in held)),prior,rows[:,7]]))
    a=np.concatenate(all_rows)
    a=a[np.argsort(a[:,1],kind="stable")].astype(np.int64)
    counts={str(k):[int(np.sum((a[:,3]==k)&(a[:,8]==h))) for h in (0,1)] for k in (5,6,7,8)}
    require(all(min(v)>0 for v in counts.values()),"partition phase support")
    return a,{"experiment":exp,"eligible_readers":len(groups),"held_readers":len(held),
              "held_groups":sorted(held),"eligible_rows":len(a),"phase_reader_partition_counts":counts,
              "readers_missing_phase":{str(k):int(sum(not np.any((a[:,2]==r)&(a[:,3]==k)) for r in range(len(groups)))) for k in (5,6,7,8)},
              "training_rows_per_reader_range":[int(min(np.sum((a[:,2]==r)&(a[:,3]==6)) for r in range(len(groups)))),
                  int(max(np.sum((a[:,2]==r)&(a[:,3]==6)) for r in range(len(groups))))]}

def inspect(dest):
    report={"status":"KARAMI_DESIGN_PARTIAL","stage":"pins","errors":[],"human_outcome_values_read":False,
            "response_columns_selected":False,"protected_outcomes_read":False,"independent_qualified":False,
            "source_reacquired":False,"prior_report_blob":REPORT_BLOB,"prior_design_sha256":DESIGN_SHA,
            "columns":list(COLS),"target_code_order":"color MSB, orientation LSB","source_experiments":[1,2]}
    try:
        d,grid=load_prior()
        coords=geometry(grid)
        report["stage"]="chronology_diagnostic"
        report["diagnostics"]=[]
        selected=[]
        for exp in (1,2):
            eligible,info=diagnostic(d[d[:,0]==exp],coords)
            selected.append(eligible)
            report["diagnostics"].append(info)
        report["stage"]="certification"
        report["experiments"]=[]
        arrays=[]
        for eligible in selected:
            a,j=certify(eligible,coords)
            arrays.append(a)
            report["experiments"].append(j)
        design=np.concatenate(arrays)
        path=dest/"design.npz"
        np.savez_compressed(path,design=design,levels=LEVELS,stimulus_grid=grid)
        report["design"]={"sha256":digest(path.read_bytes()),"shape":list(design.shape),
                          "rows_sha256":digest(design.tobytes())}
        report["status"]="KARAMI_DESIGN_ONLY"
        report["stage"]="complete"
    except Exception as e:
        report["errors"].append({"stage":report["stage"],"exception":type(e).__name__,
            "check":str(e) if isinstance(e,ValueError) and str(e) in {
                "report pin","prior status","design pin","archive keys","archive parity","grid parity","experiment support",
                "raw row and phase parity","frozen cohort counts","actual target parity","training and test support",
                "phase day parity","phase block parity","chronological training days","day1-4 before test",
                "test and training before transfer","day5 after early training","day5 not interleaved with test",
                "partition phase support"} else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
