"""Retrospective intervention contrasts from pinned, already interpreted aggregates."""
import csv
import hashlib
import io
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "history/DATA.md": "734cdfc87e8d574282c2fe02c2ef019463e054f4",
    "history/DATA-ARCHIVE-20261213-PRESCORE.md": "5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc",
    "phase121/vbt_br_day1.json": "ac330f41a320c8edda28677a2c7d8ca7969f4dc9",
    "phase121/vbt_br_day2.json": "4482bde8157c07a089d309a2ede1f3d7ee6693d0",
    "phase121/vbt_br_day3.json": "21b6bc7c19e34a93bce450e76b28555bd7139a6c",
    "phase121/vbt_br_day4.json": "d911e820e3910429b7dae7eb2048a2919af8c338",
    "phase121/vbt_cb_day1.json": "cc201fedafd4b1c6b4c68d37af323e0eab44dccc",
    "phase121/vbt_cb_day2.json": "fed77e00cf9fefaec5591b7c907b3d49da7d7c3d",
    "phase121/vbt_cb_day3.json": "4ebf0b51a001887329ef68680d7efb85e3a755cc",
    "phase121/vbt_cb_day4.json": "ab9571fe0fb66f8dff3540c21dbd93a2bac00ff0",
    "phase122/visual_matrices.json": "176a9e2979e16b373b6ca173fdf4d533c84deed2",
    "phase126/evaluation_summary.csv": "98000b8d25bb93dea231e6f8a4ed42898f69b7bb",
    "phase127/evaluation_summary.csv": "74100fa8edfbbcdd343bc517152075b6034f8632",
    "experiments/canonical-skeleton/results/wse-context/wse-context-20261212-01/context.json": "1afc0bcb685e4d0384d81cb9c9de8890417b5d5a",
    "experiments/canonical-skeleton/results/rtnet-density/rtnet-density-20261211-01/results.json": "a2298b1469c35ddfcd61fd91bad9579ce54a96a2"
}
VBT_MODELS = ("independent","shared_difficulty","whole_report","shared_whole_report")
EVENTS = ("exact","anyDot","lengthMismatch","singleDot")
WSE_MODELS = ("identity","context_error","far","adjacent","adjacent_lexical")
RT_MODELS = ("uniform","deformation_exemplar/factorial","deformation_bias/factorial","density_14/factorial","density_14_bias/factorial","density_7/factorial","density_7_bias/factorial","prior_only/factorial","multiscale_centroid/factorial","multiscale_ridge/factorial")
TOL = 1e-10


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def close(a,b):
    return math.isclose(a,b,abs_tol=TOL,rel_tol=TOL)


def rate(x):
    require(type(x) in (float,int) and math.isfinite(x) and 0<=x<=1,"invalid rate")
    return x


def sign(x):
    return 1 if x>TOL else -1 if x < -TOL else 0


def contrast(control,treatment,pc=None,pt=None,**meta):
    o=rate(treatment)-rate(control)
    require((pc is None)==(pt is None),"incomplete prediction")
    out={"observed_control":control,"observed_treatment":treatment,"observed_delta":o,**meta}
    if pc is not None:
        p=rate(pt)-rate(pc)
        out.update(predicted_control=pc,predicted_treatment=pt,predicted_delta=p,
                   absolute_effect_error=abs(p-o),zero_effect_error=abs(o),
                   direction_agrees=None if sign(o)==0 else sign(p)==sign(o))
    return out


def summarize(rows):
    require(bool(rows) and all("predicted_delta" in r for r in rows),"empty/incomplete contrasts")
    eligible=[r for r in rows if r["direction_agrees"] is not None]
    return {"contrasts":len(rows),"nonzero_observed":len(eligible),
            "direction_agreement":None if not eligible else sum(r["direction_agrees"] for r in eligible)/len(eligible),
            "mean_observed_delta":statistics.mean(r["observed_delta"] for r in rows),
            "mean_predicted_delta":statistics.mean(r["predicted_delta"] for r in rows),
            "effect_mae":statistics.mean(r["absolute_effect_error"] for r in rows),
            "zero_effect_mae":statistics.mean(r["zero_effect_error"] for r in rows)}


def pinned():
    files={}
    for path,expected in PINS.items():
        raw=(ROOT/path).read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        require(blob==expected,"input pin mismatch: "+path)
        files[path]=raw
    return files


def geometry(j):
    require(j["source_commit"]=="ec2078a91dd488ce28c90d453c81e631321215f4" and len(j["feature_names"])==4 and len(set(j["feature_names"]))==4 and len(j["scales"])==4 and all(x>0 and math.isfinite(x) for x in j["scales"]) and set(j["matrices"])=={"br","cb"},"geometry schema")
    out={}
    for k,feature in enumerate(j["feature_names"]):
        values={}
        for script in ("br","cb"):
            m=j["matrices"][script]
            require(len(m)==26 and all(len(row)==26 and all(len(v)==4 for v in row) for row in m),"matrix dimensions")
            require(all(math.isfinite(m[i][l][k]) and m[i][l][k]>=0 and close(m[i][l][k],m[l][i][k]) for i in range(26) for l in range(26)) and all(close(m[i][i][k],0) for i in range(26)),"distance symmetry/diagonal")
            pairs=[m[i][l][k] for i in range(26) for l in range(i+1,26)]
            nearest=[min(m[i][l][k] for l in range(26) if l!=i) for i in range(26)]
            values[script]={"min_pair":min(pairs),"median_nearest":statistics.median(nearest),"median_pair":statistics.median(pairs)}
        out[feature]={"values":values,"connected_minus_dotted":{k:values["cb"][k]-v for k,v in values["br"].items()}}
    return out


def vbt(files):
    data={}
    for script in ("br","cb"):
        for day in range(1,5):
            j=json.loads(files[f"phase121/vbt_{script}_day{day}.json"])
            require(j["source_commit"]=="c3407a1711701fc7d1f7fc39ea8e3d7c3daecc0e" and j["source_blob"]=="c2b4cdd76d004172c3f3a4b14555d5e4cd38173b" and j["script"]==script and j["day"]==day,"VBT source parity")
            by={x["name"]:x["evaluation"] for x in j["results"]}
            require(set(by)==set(VBT_MODELS) and len(j["results"])==4,"VBT model roster")
            data[script,day]=by
    out={"geometry":geometry(json.loads(files["phase122/visual_matrices.json"])),
         "script_effects":{},"session_associations":{}}
    for split,expected_total in (("readerOnly",1348),("joint",258)):
        require(sum(data[s,d]["independent"][split]["n"] for s,d in data)==expected_total,"VBT split totals")
        rows=[]
        sessions=[]
        for d in range(1,5):
            for s in ("br","cb"):
                reference=data[s,d]["independent"][split]
                blocks=reference["by_block"]
                require(sum(z["n"] for z in blocks.values())==reference["n"],"VBT block counts")
                for model in VBT_MODELS:
                    x=data[s,d][model][split]
                    require(x["n"]==reference["n"] and set(x["by_block"])==set(blocks),"VBT block support")
                    for block,b in blocks.items():
                        z=x["by_block"][block]
                        require(z["n"]==b["n"] and z["n"]>0,"VBT observation support")
                        for e in EVENTS:
                            rate(z["events"][e]["predicted"])
                            o=rate(z["events"][e]["observed"])
                            require(close(o,b["events"][e]["observed"]) and close(o*z["n"],round(o*z["n"])),"VBT event count parity")
            a=data["br",d]["independent"][split]["by_block"]
            b=data["cb",d]["independent"][split]["by_block"]
            require(set(a)==set(b),"VBT matched script blocks")
            for block in sorted(a):
                for e in EVENTS:
                    for model in VBT_MODELS:
                        x=data["br",d][model][split]["by_block"][block]
                        y=data["cb",d][model][split]["by_block"][block]
                        rows.append(contrast(x["events"][e]["observed"],y["events"][e]["observed"],x["events"][e]["predicted"],y["events"][e]["predicted"],day=d,block=block,event=e,model=model,n_control=x["n"],n_treatment=y["n"]))
        for script in ("br","cb"):
            for model in VBT_MODELS:
                a=data[script,1][model][split]["by_block"]
                b=data[script,4][model][split]["by_block"]
                require(set(a)&set(b)=={"novel","pseudo"},"VBT session block linkage")
                for block in sorted(set(a)&set(b)):
                    for e in EVENTS:
                        x,y=a[block],b[block]
                        sessions.append(contrast(x["events"][e]["observed"],y["events"][e]["observed"],x["events"][e]["predicted"],y["events"][e]["predicted"],script=script,block=block,event=e,model=model,n_control=x["n"],n_treatment=y["n"]))
        out["script_effects"][split]={"rows":rows,"by_event_model":{e:{m:summarize([r for r in rows if r["event"]==e and r["model"]==m]) for m in VBT_MODELS} for e in EVENTS}}
        out["session_associations"][split]={"rows":sessions,"by_event_model":{e:{m:summarize([r for r in sessions if r["event"]==e and r["model"]==m]) for m in VBT_MODELS} for e in EVENTS}}
    return out


def wse(j):
    require(j["status"]=="WSE_CONTEXTUAL_DEVELOPMENT_EXPOSED" and not j["protected_outcomes_read"] and not j["independent_qualified"],"WSE scope")
    rows={(v["condition"],v["spacing"],v["side"]):v for v in j["empirical"]}
    require(len(rows)==len(j["empirical"])==18 and sum(v["n"] for v in rows.values())==5278,"WSE complete cells")
    for v in rows.values():
        require(v["n"]>0 and type(v["wrong_letter"]) is int and 0<=v["wrong_letter"]<=v["n"] and v["reject"]==0,"WSE support")
    spacing=[]
    levels=(.2,.27,.33,.4)
    for c in ("word","nonword"):
        for side in ("left","right"):
            for a,b in [(levels[0],levels[-1]),*zip(levels,levels[1:])]:
                x,y=rows[c,a,side],rows[c,b,side]
                spacing.append(contrast(x["wrong_letter"]/x["n"],y["wrong_letter"]/y["n"],condition=c,side=side,spacing_control=a,spacing_treatment=b,n_control=x["n"],n_treatment=y["n"],prediction_available=False))
    conditions=j["by_condition"]
    require(set(conditions)=={"single","word","nonword"},"WSE condition set")
    for c,models in conditions.items():
        require(set(models)==set(WSE_MODELS),"WSE model coverage")
        n=sum(v["n"] for k,v in rows.items() if k[0]==c)
        wrong=sum(v["wrong_letter"] for k,v in rows.items() if k[0]==c)
        for z in models.values():
            require(z["n"]==n and z["wrong_letter_count"]==wrong and close(z["observed_wrong_probability"],wrong/n),"WSE count parity")
    effects=[]
    for a,b in (("nonword","word"),("single","word"),("single","nonword")):
        for m in WSE_MODELS:
            x,y=conditions[a][m],conditions[b][m]
            effects.append(contrast(x["observed_wrong_probability"],y["observed_wrong_probability"],x["predicted_wrong_probability"],y["predicted_wrong_probability"],condition_control=a,condition_treatment=b,model=m,n_control=x["n"],n_treatment=y["n"]))
    return {"spacing_empirical_only":spacing,"condition_effects":effects,"limitation":"No archived model predictions by spacing/side; context changes are not a pure geometry intervention."}


def sloan(files):
    def csvrows(p):
        return list(csv.DictReader(io.StringIO(files[p].decode())))
    first={r["split"]:r for r in csvrows("phase126/evaluation_summary.csv")}
    require(set(first)=={"s1_e5","s1_e10","s2_e5","s2_e10"} and all(int(r["n"])==1400 for r in first.values()),"Sloan126 cells")
    rows=[]
    for s in ("s1","s2"):
        a,b=first[s+"_e5"],first[s+"_e10"]
        for m in ("A","B_absolute","C_ratio"):
            rows.append(contrast(1-float(a["observed_correct"]),1-float(b["observed_correct"]),1-float(a["predicted_correct_"+m]),1-float(b["predicted_correct_"+m]),phase=126,session=s,model=m,n_control=1400,n_treatment=1400))
    second={}
    for r in csvrows("phase127/evaluation_summary.csv"):
        key=(r["split"],r["model"])
        require(key not in second,"Sloan127 duplicate")
        second[key]=r
    for s in ("same","held_target"):
        a={m:r for (k,m),r in second.items() if k==s+"_5"}
        b={m:r for (k,m),r in second.items() if k==s+"_10"}
        require(set(a)==set(b) and len(a)==(9 if s=="same" else 8),"Sloan127 matched models")
        require(len(set(r["actual_correct"] for r in a.values()))==len(set(r["actual_correct"] for r in b.values()))==1,"Sloan127 observation parity")
        for m in sorted(a):
            x,y=a[m],b[m]
            rows.append(contrast(1-float(x["actual_correct"]),1-float(y["actual_correct"]),1-float(x["pred_correct"]),1-float(y["pred_correct"]),phase=127,stratum=s,model=m,n_control=1400,n_treatment=1400))
    return {"effects":rows,"limitation":"Eccentricity, target size and spacing coupled; same source; no spacing-only or geometry-specific inference."}


def pair_map(condition):
    pairs={}
    for r in condition["pairs"]:
        k=(r["target"],r["rival"])
        require(k[0]!=k[1] and k not in pairs and r["offers"]>0,"RTNet pair roster")
        require(0<=r["observed_count"]<=r["offers"] and 0<=r["expected_count"]<=r["offers"] and close(rate(r["observed_risk"]),r["observed_count"]/r["offers"]) and close(rate(r["predicted_risk"]),r["expected_count"]/r["offers"]),"RTNet pair risk parity")
        pairs[k]=r
    labels={a for a,b in pairs}
    require(len(labels)==8 and set(pairs)=={(a,b) for a in labels for b in labels if a!=b},"RTNet complete directed pairs")
    require(all(len({pairs[a,b]["offers"] for b in labels if a!=b})==1 for a in labels),"RTNet unequal target offers")
    require(sum(next(pairs[a,b]["offers"] for b in labels if a!=b) for a in labels)==condition["n"] and sum(r["observed_count"] for r in pairs.values())==condition["errors"] and close(sum(r["expected_count"] for r in pairs.values())/condition["n"],condition["predicted_error"]),"RTNet condition count parity")
    return pairs


def rtnet(j):
    require(j["status"]=="RTNET_DENSITY_COMPETITION_DEVELOPMENT_ONLY" and not j["protected_outcomes_read"] and not j["independent_qualified"] and set(j["cohorts"])=={"published_zero_exclusions","literal_preregistered_thresholds"},"RTNet scope")
    out={}
    for cohort,c in j["cohorts"].items():
        require(set(c["models"])==set(RT_MODELS),"RTNet model set")
        reference=c["models"]["uniform"]["conditions"]
        require(set(reference)=={"0","1","2","3"},"RTNet condition keys")
        for k,v in reference.items():
            n,speed=divmod(int(k),2)
            sample=c["sample_summary"][f"noise{n}_speed{speed}"]
            require(v["n"]==sample["n"] and close(rate(v["observed_error"]),1-rate(sample["accuracy"])) and close(v["observed_error"],v["errors"]/v["n"]),"RTNet condition mapping")
        rows=[]
        for model in RT_MODELS:
            cond=c["models"][model]["conditions"]
            require(set(cond)==set(reference),"RTNet matched conditions")
            maps={}
            for k,v in cond.items():
                maps[k]=pair_map(v)
                ref=pair_map(reference[k])
                require(set(maps[k])==set(ref) and v["n"]==reference[k]["n"] and v["errors"]==reference[k]["errors"] and close(v["observed_error"],reference[k]["observed_error"]),"RTNet observation parity")
                require(all(maps[k][p]["offers"]==ref[p]["offers"] and maps[k][p]["observed_count"]==ref[p]["observed_count"] for p in ref),"RTNet directed observation parity")
            for name,a,b in (("noise_at_accuracy","0","2"),("noise_at_speed","1","3"),("speed_at_easy","0","1"),("speed_at_difficult","2","3")):
                x,y=cond[a],cond[b]
                require(set(maps[a])==set(maps[b]),"RTNet contrast pair coverage")
                pair_rows=[]
                for i,l in sorted(maps[a]):
                    u,v=maps[a][i,l],maps[b][i,l]
                    pair_rows.append(contrast(u["observed_risk"],v["observed_risk"],u["predicted_risk"],v["predicted_risk"],target=i,rival=l,n_control=u["offers"],n_treatment=v["offers"],count_control=u["observed_count"],count_treatment=v["observed_count"]))
                rows.append({"model":model,"intervention":name,"aggregate":contrast(x["observed_error"],y["observed_error"],x["predicted_error"],y["predicted_error"],n_control=x["n"],n_treatment=y["n"]),"directed":summarize(pair_rows),"largest_observed_effect":max(pair_rows,key=lambda p:abs(p["observed_delta"])),"largest_residual":max(pair_rows,key=lambda p:p["absolute_effect_error"]),"pairs":pair_rows})
        out[cohort]=rows
    return out


def main(output):
    f=pinned()
    report={"status":"RETROSPECTIVE_INTERVENTION_DIAGNOSTIC_ONLY","pins":PINS,
            "new_outcomes_read":False,"protected_outcomes_read":False,"fit_performed":False,"independent_qualified":False,"formal_synthesis_authorized":False,
            "uncertainty":"Aggregate descriptive contrasts only. No valid clustered effect intervals in these retained summaries.",
            "vbt":vbt(f),"wse":wse(json.loads(f["experiments/canonical-skeleton/results/wse-context/wse-context-20261212-01/context.json"])),
            "sloan":sloan(f),"rtnet":rtnet(json.loads(f["experiments/canonical-skeleton/results/rtnet-density/rtnet-density-20261211-01/results.json"])),
            "decision":"No design constraint or predictor admitted automatically. Review effects, specificity and missing linkage."}
    Path(output).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: intervention_audit.py OUTPUT")
    main(sys.argv[1])
