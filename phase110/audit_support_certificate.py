"""Selected native diagnostic checks, inherited graph witnesses unchanged."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from audit_general_graph import bank,parts,CH,HIST,NAMES
from interior_topology import descriptor
from support_certificate import Support,compare

DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'

def one(t):
    pair,a,b,m=t;z=compare(a,b,.05,[m],max_boxes=3000);return {'pair':pair,'certificate':z}


def main():
    output=[]
    for name in (*HIST,*NAMES):
        p,_=bank(name);d=[descriptor(parts(x)[0]) for x in p];support={c:Support(x['graph']) for c,x in zip(CH,d) if x['status']=='ok'};key=name.replace(' ','_');z=json.loads((DEST/f'general_{key}_core.json').read_text());extra=DEST/f'adaptive_{key}_core.json';r={x['pair']:x for x in json.loads(extra.read_text())['replacements']} if extra.exists() else {};rows=[r.get(x['pair'],x) for x in z['pairs']];rows=[x for x in rows if x['result']['status']=='witness'];rows.sort(key=lambda x:(x['result']['proposal_rms'],x['pair']));indices=list(range(12))+list(range(12,630,77));tasks=[(rows[i]['pair'],support[rows[i]['pair'][0]],support[rows[i]['pair'][1]],rows[i]['result']['matrix']) for i in indices];results=[]
        with ProcessPoolExecutor(max_workers=4) as pool:
            for x in pool.map(one,tasks,chunksize=1):results.append(x)
        output.append({'bank':name,'selection':'12 closest RMS and every 77th remaining pair','rows':results});print(name,{s:sum(x['certificate']['status']==s for x in results) for s in ('witness','absent','unknown')},flush=True);(DEST/'native_support_certificates.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':main()
