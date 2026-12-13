"""Certify the existing outcome-blind Karami archive without reacquisition."""
import io
import json
import sys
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
CHRON_REPORT=ROOT/"results/karami-design/karami-design-20261213-04/source.json"
CHRON_BLOB="5727945838cd063646f44ca299794c62258befc6"
CHRON_SHA="b8e42f846e34d042f2fc03443bf002e0294996125de30b8a826383b00fabeb54"
SCENARIOS=("conservative","through_day4","all_scheduled")

def load_prior():
    raw=CHRON_REPORT.read_bytes()
    require(blob(raw)==CHRON_BLOB and digest(raw)==CHRON_SHA,"chronology report pin")
    c=json.loads(raw)
    require(c["status"]=="KARAMI_DESIGN_PARTIAL" and not c["human_outcome_values_read"] and
            not c["protected_outcomes_read"] and c["errors"]==[{"stage":"certification","exception":"ValueError","check":"day1-4 before test"}],
            "chronology report status")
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
    """Conditional schedule scenarios; file phase order is not chronological."""
    phase=rows[:,3]; day=rows[:,4]; block=rows[:,7]
    train=phase==6
    test=phase==5
    transfer=np.isin(phase,[7,8])
    require(np.all(np.isin(phase,[5,6,7,8])) and np.any(train) and np.any(test) and np.any(transfer),"phase support")
    require(len(set(phase[transfer]))==1,"one transfer phase per reader")
    require(np.all(np.isin(day[train],[1,2,3,4,5])) and np.all(day[~train]==-1),"phase day parity")
    require(np.all(np.isin(block,[0,1,2])) and np.all(block[~train]==0),"phase block parity")
    require(np.all(np.diff(day[train])>=0) and {1,2,3,4}.issubset(set(day[train])),"chronological training days")
    # The original file is grouped by phase: 5, then 6, then exactly one transfer.
    # Author README establishes day4 reminder before test, not file order.
    require(np.array_equal(phase,np.sort(phase,kind="stable")),"source phase grouping")
    total=int(train.sum())
    through3=int(np.sum(train&(day<=3)))
    through4=int(np.sum(train&(day<=4)))
    unusual=bool(np.any(train&(day==5)))
    # Within training, prior scheduled exposure uses source training row order;
    # no actual prior response, choice or correctness is a feature.
    result=np.tile(np.cumsum(train,dtype=np.int64)-train,(3,1))
    if unusual:
        result[:,~train]=np.array([through3,through4,total])[:,None]
    else:
        result[:,~train]=total
    return result

def reader_partitions(elig):
    """Hash-rank within experiment and assigned transfer, never outcomes."""
    exp=int(elig[0,0])
    groups=np.unique(elig[:,2])
    strata={7:[],8:[]}
    membership=[]
    for r,key in enumerate(groups):
        phases=np.unique(elig[(elig[:,2]==key)&np.isin(elig[:,3],[7,8]),3])
        require(len(phases)==1,"one transfer phase per reader")
        phase=int(phases[0])
        strata[phase].append(r)
        membership.append({"reader":r,"anonymous_group":int(key),"transfer_phase":phase})
    original=held_groups(exp,list(range(len(groups))))
    # Six held readers total; nearest proportional allocation with one held
    # and one development reader in each stratum. Ties prefer fewer phase7.
    total=len(original)
    require(total==6,"six held readers")
    n7,n8=len(strata[7]),len(strata[8])
    feasible=[k for k in range(1,n7) if 1<=total-k<n8]
    require(bool(feasible),"stratified allocation support")
    k=min(feasible,key=lambda k:(abs(k*(n7+n8)-total*n7),k))
    # Same seed and compact reader key as the original; filter the original
    # hash ranking by phase, not by any response or performance.
    import hashlib
    from karami_design import SEED
    rank=lambda r:hashlib.sha256(f"{SEED}|{exp}|{r}".encode()).hexdigest()
    held=set(sorted(strata[7],key=rank)[:k]+sorted(strata[8],key=rank)[:total-k])
    for row in membership:
        row["original_held"]=row["reader"] in original
        row["held"]=row["reader"] in held
    return held,{"experiment":exp,"rule":"proportional constrained hash ranking by transfer phase",
                 "held_groups":sorted(held),"original_held_groups":sorted(original),
                 "reader_membership":membership,
                 "transfer_reader_counts":{str(p):{
                     "original":[sum(r not in original for r in strata[p]),sum(r in original for r in strata[p])],
                     "stratified":[sum(r not in held for r in strata[p]),sum(r in held for r in strata[p])]}
                     for p in (7,8)}}

def certify(elig,coords):
    exp=int(elig[0,0])
    require(np.array_equal(elig[:,6],source_code(elig[:,5],coords)),"actual target parity")
    groups=np.unique(elig[:,2])
    held,partition=reader_partitions(elig)
    all_rows=[]
    scenario_rows=[]
    uncertain_readers=0
    for r,key in enumerate(groups):
        rows=elig[elig[:,2]==key]
        priors=chronology(rows)
        uncertain_readers+=int(np.any(rows[:,4]==5))
        scenario_rows.append(priors.T)
        all_rows.append(np.column_stack([rows[:,:2],np.full(len(rows),r),rows[:,3:6],
            coords[rows[:,5]],np.full(len(rows),int(r in held)),priors[0],rows[:,7]]))
    a=np.concatenate(all_rows)
    order=np.argsort(a[:,1],kind="stable")
    a=a[order].astype(np.int64)
    scenarios=np.concatenate(scenario_rows)[order].T.astype(np.int64)
    require(np.array_equal(scenarios[0],a[:,9]) and np.all(np.diff(scenarios,axis=0)>=0),"scenario parity")
    counts={str(k):[int(np.sum((a[:,3]==k)&(a[:,8]==h))) for h in (0,1)] for k in (5,6,7,8)}
    require(all(min(v)>0 for v in counts.values()),"partition phase support")
    return a,scenarios,{"experiment":exp,"uncertain_schedule_readers":uncertain_readers,"eligible_readers":len(groups),"held_readers":len(held),
              "held_groups":sorted(held),"partition":partition,"eligible_rows":len(a),"phase_reader_partition_counts":counts,
              "readers_missing_phase":{str(k):int(sum(not np.any((a[:,2]==r)&(a[:,3]==k)) for r in range(len(groups)))) for k in (5,6,7,8)},
              "training_rows_per_reader_range":[int(min(np.sum((a[:,2]==r)&(a[:,3]==6)) for r in range(len(groups)))),
                  int(max(np.sum((a[:,2]==r)&(a[:,3]==6)) for r in range(len(groups))))]}

def inspect(dest):
    report={"status":"KARAMI_DESIGN_PARTIAL","stage":"pins","errors":[],"human_outcome_values_read":False,
            "response_columns_selected":False,"protected_outcomes_read":False,"independent_qualified":False,
            "source_reacquired":False,"exact_cross_phase_chronology_verified":False,
            "schedule_scenarios":list(SCENARIOS),"chronology_report_blob":CHRON_BLOB,"prior_report_blob":REPORT_BLOB,"prior_design_sha256":DESIGN_SHA,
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
        # Record both partitions before the original phase-support gate.
        report["partitions"]=[reader_partitions(eligible)[1] for eligible in selected]
        report["failed_original_partition_run"]=49107762322
        report["experiments"]=[]
        arrays=[]
        prior_scenarios=[]
        for eligible in selected:
            a,sc,j=certify(eligible,coords)
            arrays.append(a)
            prior_scenarios.append(sc)
            report["experiments"].append(j)
        design=np.concatenate(arrays)
        path=dest/"design.npz"
        scenarios=np.concatenate(prior_scenarios,axis=1)
        require(design.shape==(143856,11) and scenarios.shape==(3,143856) and
                sum(j["uncertain_schedule_readers"] for j in report["experiments"])==6,"scenario coverage")
        np.savez_compressed(path,design=design,levels=LEVELS,stimulus_grid=grid,prior_scenarios=scenarios)
        report["design"]={"sha256":digest(path.read_bytes()),"shape":list(design.shape),
                          "rows_sha256":digest(design.tobytes()),"scenario_sha256":digest(scenarios.tobytes()),"scenario_shape":list(scenarios.shape)}
        report["status"]="KARAMI_DESIGN_ONLY"
        report["stage"]="complete"
    except Exception as e:
        report["errors"].append({"stage":report["stage"],"exception":type(e).__name__,
            "check":str(e) if isinstance(e,ValueError) and str(e) in {
                "chronology report pin","chronology report status","report pin","prior status","design pin","archive keys","archive parity","grid parity","experiment support",
                "raw row and phase parity","frozen cohort counts","actual target parity","training and test support",
                "phase day parity","phase block parity","chronological training days","day1-4 before test",
                "test and training before transfer","day5 after early training","day5 not interleaved with test",
                "partition phase support","phase support","one transfer phase per reader","source phase grouping","scenario parity","scenario coverage","six held readers","stratified allocation support"} else None})
    (dest/"source.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    inspect(Path(sys.argv[1]))
