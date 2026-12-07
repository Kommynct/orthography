import csv, hashlib, io, json, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd

LETTERS = list("абвгдеёжзийклмнопрстуфхцчшщъыьэюя")
LABELS = LETTERS + ["нет"]
GROUPS = [(f,c) for f in ("courier","georgia") for c in ("crowded","uncrowded")]
N = len(LETTERS)
HASH = "5e1ac009aa5e8c7c28a4b5eb4ea75a95270a4395475b4a3b4e7530b1a4f00766"
OFF = ~np.eye(N, dtype=bool)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_design(z):
    path = "1_preprocessing/mtx_data_fin.txt"
    assert len({digest(z.read(k)) for k in z.namelist() if k.endswith("/mtx_data_fin.txt")}) == 1
    design = pd.read_csv(z.open(path), sep="\t", usecols=lambda c:c not in ["answer_letter","accuracy"], dtype={"s_id":str})
    good = pd.read_csv(z.open("1_preprocessing/good_trials.txt"), sep=r"\s+")
    assert design.subj_trial.is_unique and good.subj_trial.is_unique
    raw = pd.read_csv(z.open("1_preprocessing/reponse_data.txt"), sep=r"\s+", usecols=lambda c:c not in ["answer_letter","accuracy"], dtype={"RECORDING_SESSION_LABEL":str})
    raw["subj_trial"] = raw.RECORDING_SESSION_LABEL+"_"+raw.INDEX.astype(str)
    match = raw[raw.subj_trial.isin(good.subj_trial)].rename(columns={"RECORDING_SESSION_LABEL":"s_id"})
    assert match.reset_index(drop=True).equals(design.reset_index(drop=True))
    assert set(design.letter)==set(LETTERS) and len(design)==14725
    assert (design.groupby("s_id")[["font","condition"]].nunique()==1).all().all()
    eye = pd.read_csv(z.open("1_preprocessing/mes.txt"), sep=r"\s+", usecols=["subj_trial","CURRENT_MSG_TEXT","letter","latin_name","side","font","condition"], low_memory=False)
    eye = eye[eye.CURRENT_MSG_TEXT=="LETTER_SCREEN"]
    assert eye.subj_trial.is_unique
    j = good.merge(eye,on="subj_trial",validate="one_to_one",suffixes=("_good","_eye"))
    assert len(j)==len(good)
    for col in ["font","condition","side","latin_name"]:
        assert (j[col+"_good"]==j[col+"_eye"]).all()
    j = design.merge(eye,on="subj_trial",validate="one_to_one",suffixes=("_pub","_eye"))
    assert len(j)==len(design) and (j.font_pub==j.font_eye).all() and (j.latin==j.latin_name).all()
    target = j.letter_eye.str.strip("*")
    valid = target.isin(LETTERS)
    target_conflict = valid & (target!=j.letter_pub)
    side_conflict = j.side_pub.map({"left":1,"right":2})!=j.side_eye
    excluded = set(j.loc[target_conflict|side_conflict,"subj_trial"])
    audit = {"raw_responses":len(raw),"retained":len(design),"unknown_raw_letter_fields":int((~valid).sum()),
             "target_conflicts":int(target_conflict.sum()),"side_conflicts":int(side_conflict.sum()),"union_conflicts":len(excluded),
             "condition_crosswalk":[]}
    split = {}
    for font, cond in GROUPS:
        g = design[(design.font==font)&(design.condition==cond)]
        ids = sorted(g.s_id.unique(),key=lambda x:digest(("orthography-phase167:"+x).encode()))
        split[(font,cond)] = {"reserve":ids[:3],"dev_eval":ids[3:6],"dev_fit":ids[6:]}
        jj = j[(j.font_pub==font)&(j.condition_pub==cond)]
        audit["condition_crosswalk"].append({"font":font,"published":cond,"eye":jj.condition_eye.value_counts().to_dict(),"readers":len(ids),"trials":len(g)})
    assert sum(len(s["reserve"]) for s in split.values())==12
    assert sum(len(s["dev_fit"]) for s in split.values())==22
    assert sum(len(s["dev_eval"]) for s in split.values())==12
    return design,split,excluded,audit

def read_dev(z,split):
    ids = {x:(k,part) for k,s in split.items() for part in ("dev_fit","dev_eval") for x in s[part]}
    out = []
    with z.open("1_preprocessing/mtx_data_fin.txt") as f:
        for r in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"),delimiter="\t"):
            if r["s_id"] not in ids:
                continue
            group,part=ids[r["s_id"]]
            assert group==(r["font"],r["condition"])
            assert r["letter"] in LETTERS and r["answer_letter"] in LABELS
            assert int(r["accuracy"])==int(r["letter"]==r["answer_letter"])
            out.append((group,part,r["s_id"],r["subj_trial"],LETTERS.index(r["letter"]),LABELS.index(r["answer_letter"])))
    assert len({r[3] for r in out})==len(out)
    return out

def counts(rows,group,part,excluded):
    c=np.zeros((N,N+1),dtype=np.int64)
    for g,p,_,key,i,j in rows:
        if g==group and p==part and key not in excluded:
            c[i,j]+=1
    return c

def pred(c):
    p=c.astype(float)+.5
    return p/p.sum(1,keepdims=True)

def wrong_counts(c):
    w=c[:,:N].copy()
    np.fill_diagonal(w,0)
    return w

def wrong_prob(p):
    w=p[:,:N].copy()
    np.fill_diagonal(w,0)
    return w/w.sum(1,keepdims=True)

def event_matched(c,bias):
    p=pred(c)
    w=p[:,:N].copy()
    np.fill_diagonal(w,0)
    q=np.broadcast_to(bias,(N,N)).copy()
    np.fill_diagonal(q,0)
    q/=q.sum(1,keepdims=True)
    p[:,:N][OFF]=(q*w.sum(1,keepdims=True))[OFF]
    return p

def metrics(c,p):
    assert np.allclose(p.sum(1),1,rtol=0,atol=1e-12) and (p>0).all()
    n=int(c.sum())
    w=wrong_counts(c); q=wrong_prob(p); e=int(w.sum())
    rank=np.zeros_like(q)
    for i in range(N):
        a=q[i,OFF[i]]
        rank[i,OFF[i]]=((a[:,None]>a).sum(1)+.5*((a[:,None]==a).sum(1)-1))/(N-2)
    totals=w.sum(1); has=totals>0
    row=(rank*w).sum(1)
    observed_top=(w==w.max(1,keepdims=True)) & OFF & has[:,None]
    predicted_top=(q==q.max(1,keepdims=True)) & OFF
    tail=(rank*observed_top).sum(1)/np.maximum(observed_top.sum(1),1)
    top=(observed_top*predicted_top).sum(1)/np.maximum(observed_top.sum(1)*predicted_top.sum(1),1)
    expected=p*c.sum(1,keepdims=True)
    d=(c-expected)[:,:N].copy()
    d[~OFF]=-np.inf
    i,j=np.unravel_index(np.argmax(d),d.shape)
    return {"trials":n,"correct":int(np.trace(c[:,:N])),"omit":int(c[:,-1].sum()),"wrong_identity":e,
            "pred_correct":float(np.trace(expected[:,:N])/n),"pred_omit":float(expected[:,-1].sum()/n),
            "full_nll":float(-(c*np.log(p)).sum()/n),"wrong_nll":float(-(w[OFF]*np.log(q[OFF])).sum()/e) if e else None,
            "rank":float(row.sum()/e) if e else None,"macro_rank":float((row[has]/totals[has]).mean()) if e else None,
            "worst_target_rank":float((row[has]/totals[has]).min()) if e else None,
            "targets_with_errors":int(has.sum()),"targets_ge5_errors":int((totals>=5).sum()),
            "directed_pairs_with_errors":int((w>0).sum()),"directed_pairs_ge5_errors":int((w>=5).sum()),
            "tail_rank":float(tail[has].mean()) if e else None,"tail_top1":float(top[has].mean()) if e else None,
            "tail_ge5_rank":float(tail[totals>=5].mean()) if (totals>=5).any() else None,
            "pair_l1_per_trial":float(np.abs(d[OFF]).sum()/n),
            "largest_underprediction":{"target":LETTERS[i],"rival":LETTERS[j],"observed":int(c[i,j]),"expected":float(expected[i,j]),"offers":int(c[i].sum())}}

def compare(rows,excluded):
    fit={g:counts(rows,g,"dev_fit",excluded) for g in GROUPS}
    ev={g:counts(rows,g,"dev_eval",excluded) for g in GROUPS}
    out={}
    for g in GROUPS:
        f,c=g
        altf="georgia" if f=="courier" else "courier"
        altc="uncrowded" if c=="crowded" else "crowded"
        models={"same_group":pred(fit[g]),"same_font_other_group":pred(fit[f,altc]),
                "other_font_same_label":pred(fit[altf,c]),"other_font_opposite_label":pred(fit[altf,altc]),
                "pool_other_groups":pred(sum(fit[k] for k in GROUPS if k!=g)),
                "same_event_uniform":event_matched(fit[g],np.ones(N)),
                "same_event_response_bias":event_matched(fit[g],wrong_counts(fit[g]).sum(0)+.5)}
        out["/".join(g)]={"fit_trials":int(fit[g].sum()),"fit_wrong":int(wrong_counts(fit[g]).sum()),
                            "models":{k:metrics(ev[g],p) for k,p in models.items()}}
    return out

def run(path):
    assert digest(Path(path).read_bytes())==HASH
    with zipfile.ZipFile(path) as z:
        design,split,excluded,audit=read_design(z)
        rows=read_dev(z,split)
        assert len(rows)==10916
        return {"archive_sha256":HASH,"manifest":{k:{"bytes":z.getinfo(k).file_size,"sha256":digest(z.read(k))} for k in z.namelist()},
                "audit":audit,"split":{"/".join(k):v for k,v in split.items()},
                "dev_trials":len(rows),"reserved_trials":len(design)-len(rows),
                "dev_excluded":sum(r[3] in excluded for r in rows),
                "primary":compare(rows,set()),"sensitivity":compare(rows,excluded)}

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
