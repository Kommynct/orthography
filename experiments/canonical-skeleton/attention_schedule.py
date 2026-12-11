"""AttentionMNIST schedule-only follow-up: strict numeric strings and design labels."""
import json,re,tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from ambiguity_lineage import ATT,ATT_COMMIT,ATT_REPO,verified,GROUPS

def coordinate(x):
    if isinstance(x,bool): raise ValueError("bool coordinate")
    if isinstance(x,(int,float)): a=float(x)
    elif isinstance(x,str) and re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)",x.strip()):
        a=float(x)
    else: raise ValueError("unverified coordinate encoding")
    if not np.isfinite(a): raise ValueError("nonfinite coordinate")
    return a

def audit(root):
    result={"status":"ATTENTION_SCHEDULE_ONLY","participant_outcome_values_interpreted":False,
            "protected_outcomes_read":False,"fit_admitted":False,"datasets":{}}
    for group,file in zip(GROUPS,("mnist","emnist_uppercase","emnist_lowercase")):
        name="Data/"+file+".json"; size,sha=ATT[name]
        p=verified(root,name,f"https://raw.githubusercontent.com/{ATT_REPO}/{ATT_COMMIT}/{name}",size,sha,True)
        rows=json.loads(p.read_text(encoding="utf-8-sig")); coords=[]; first=[]; types=Counter(); labels={}; bad=0; forms=Counter()
        for row in rows:
            key=row["Stimuli"]; lab=row["Label"]
            if key in labels and labels[key]!=lab: raise ValueError("inconsistent target identity")
            labels[key]=lab
            for n in range(1,13):
                e=row["Data"][f"Glimpse_{n}"]
                x,y=e["x-coordinate"],e["y-coordinate"]
                types[f"{type(x).__name__}/{type(y).__name__}"]+=1
                try: a,b=coordinate(x),coordinate(y)
                except ValueError:
                    bad+=1; continue
                coords.append((a,b))
                if n==1: first.append((a,b))
                forms["integer_pair" if a.is_integer() and b.is_integer() else "fractional_pair"]+=1
        arr=np.asarray(coords); f=np.asarray(first)
        bounds={}
        if len(arr):
            for w,h in ((27,25),(25,27),(270,250),(250,270)):
                for offset in (0,1):
                    ok=((arr[:,0]>=offset)&(arr[:,0]<w+offset)&(arr[:,1]>=offset)&(arr[:,1]<h+offset))
                    bounds[f"{w}x{h}_offset{offset}"]=int(ok.sum())
        result["datasets"][group]={"sequences":len(rows),"unique_stimuli":len(labels),
            "target_class_stimulus_counts":dict(Counter(str(v) for v in labels.values())),
            "coordinate_types":dict(types),"coordinate_forms":dict(forms),"invalid_coordinate":bad,
            "coordinates":len(coords),"ranges":([arr.min(axis=0).tolist(),arr.max(axis=0).tolist()] if len(arr) else None),
            "first_glimpse_ranges":([f.min(axis=0).tolist(),f.max(axis=0).tolist()] if len(f) else None),
            "candidate_bounds":bounds,"reader_ids_available":False}
    return result

if __name__=="__main__":
    import sys
    with tempfile.TemporaryDirectory() as t:
        result=audit(Path(t))
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
