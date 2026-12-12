"""Audit two newly identified public complementary sources without outcomes."""
import json
import sys
from pathlib import Path
from recognition_sources import audit_osf

SOURCES={"frank_hierarchical_shapes":"eyz3c","things_mooney_trials":"mzp23"}

def audit(fetch=None):
    result={"status":"SOURCE_METADATA_ONLY","human_outcomes_read":False,
            "protected_outcomes_read":False,"independent_qualified":False,"sources":{}}
    for name,root in SOURCES.items():
        try:
            result["sources"][name]=audit_osf(root) if fetch is None else audit_osf(root,fetch)
        except Exception as e:
            result["sources"][name]={"root":root,"exception":type(e).__name__,"outcomes_read":False}
    return result

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(),indent=2,allow_nan=False)+"\n")
