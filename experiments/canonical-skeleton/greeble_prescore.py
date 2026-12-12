"""Materialize original pre-response weights as a persistent prescore, never naming outcomes."""
import json,sys,tempfile
from pathlib import Path
from greeble_transfer import representation,verified_json,P,require

def main(path):
    old=verified_json(P/"training-source-20261212-01/source.json","c822a13c04da9babfb0c0b835a33d8cf246bfcc8")
    design=verified_json(P/"training-source-20261212-04/source.json","bb4b72d4adf33855489b2d0086d67a746a856f59")
    prior=verified_json(P.parent/"greeble-transfer/greeble-transfer-20261212-01/metrics.json","2fdf7872d43b3860e96b6458ef03d52e5c0ebfb1")
    assets=design["assets"]
    byid={x["public_file_id"]:x for x in old["diel_greeble_training"]["files"]}
    require(len(assets)==30 and design["matched_trials"]==2520,"design parity")
    with tempfile.TemporaryDirectory() as tmp:
        d,proof=representation(assets,byid,Path(tmp),prior["prescore"])
    for k in ("sorting_pairs","training_feature_scale","learned_weights","shuffled_weights","background_min","background_max"):
        require(proof[k]==prior["prescore"][k],"original frozen "+k)
    for k in ("equal","exact","constant"):
        require(proof["distance_sha256"][k]==prior["prescore"]["distance_sha256"][k],"unchanged control "+k)
    out={"status":"PRESCORE_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
         "independent_qualified":False,"original_prescore_blob":"2fdf7872d43b3860e96b6458ef03d52e5c0ebfb1",
         "target_ids":prior["target_ids"],"classes":prior["classes"],"correct_key":prior["correct_key"],
         "prescore":proof,"distances":{k:v.tolist() for k,v in d.items()},
         "prior_distance_hash_matches":{k:proof["distance_sha256"][k]==v for k,v in prior["prescore"]["distance_sha256"].items()}}
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
