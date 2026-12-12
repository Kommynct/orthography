"""Public metadata discovery only; no view-only tokens, participant files or private access."""
import json,sys
from pathlib import Path
from recognition_sources import audit_osf

ROOTS={"jacoby_face":"gt724","ong_referent":"j4qev","janini_letter":"8s3vy"}
def main(path):
    out={"status":"SOURCE_METADATA_ONLY","human_outcomes_read":False,"protected_outcomes_read":False,"independent_qualified":False}
    for name,root in ROOTS.items():
        try:out[name]=audit_osf(root)
        except Exception as e:out[name]={"error":type(e).__name__,"outcomes_read":False}
    Path(path).write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
