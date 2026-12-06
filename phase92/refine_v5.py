"""Reevaluate active contexts while optimizing coordinates and shape fields."""
import json,sys
from pathlib import Path
import search_v5 as V
import assign as A
from search import CH,export

def main(src,dst):
    j=json.loads((src/'programs.json').read_text());g=[j['mapping'][c] for c in CH];arrays=[A.stats(k,30000) for k in ('word','number_strict','mixed')];g,rec=A.refine(g,arrays,j['meta']['seed']+1);dst.mkdir(exist_ok=True);(dst/'context_refinement.json').write_text(json.dumps(rec,indent=2));j['meta']['context_refinement']={k:v for k,v in rec.items() if k not in ('contexts','weights_within_identity','per_context_before','per_context_after')};export(g,dst,j['meta'])
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
