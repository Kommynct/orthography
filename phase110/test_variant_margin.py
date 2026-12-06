"""Fresh visible-state families and conventional descriptive controls."""
from pathlib import Path
import json
import numpy as np
from canonical_fixtures import families
from variant_margin import compare
from test_specificity import historical,CH,NAMES,load_font
ROOT=Path(__file__).resolve().parents[1]


def main():
    rows=[];control=[]
    for split,seed in [('development',110151),('holdout',110161)]:
        for f in families(seed):
            for scale in (1,2):
                for sigma in (.6,1.2):
                    z=compare([f['base'],f['weak'],f['strong']],scale,sigma);weak=z[4];r=np.array(weak['margin']);j=weak['rivals'].index(3);strong=np.minimum(np.array(z[2]['margin']).min(0),np.array(z[5]['margin']).min(0));rows.append({'id':f['id'],'split':split,'scale':scale,'sigma':sigma,'weak_copy_margin':r[j].tolist(),'strong_min_margin':strong.tolist(),'weak_detected':bool(abs(r[j,0])<=1e-8),'strong_preserved_at_025':bool(strong[2]>0)})
    for name in NAMES:
        shapes,meta=load_font(name)
        for scale in (1,2):
            for sigma in (.6,1.2):
                z=compare(shapes,scale,sigma);bad=[]
                for r in z:
                    q=np.asarray(r['margin']);j=np.argmin(q[:,2]);
                    if q[j,2]<=0:bad.append((CH[r['identity']],r['query_state'],CH[r['rivals'][j]%36],r['rivals'][j]//36,float(q[j,2])))
                control.append({'bank':name,'meta':meta,'scale':scale,'sigma':sigma,'rows':z,'negative_025':bad});print(name,scale,sigma,len(bad),flush=True)
    h=historical();subset=[]
    for scale in (1,2):
        for sigma in (.6,1.2):subset.append({'bank':'109003-partial','chars':''.join(h),'scale':scale,'sigma':sigma,'rows':compare(list(h.values()),scale,sigma)})
    out={'scope':'centered visible-state margins; no perception calibration','families':rows,'controls':control,'historical_subset':subset};(ROOT/'.ci-output/phase110/variant_margin.json').write_text(json.dumps(out,separators=(',',':'))+'\n');print('families',len(rows),sum(r['weak_detected'] for r in rows),sum(r['strong_preserved_at_025'] for r in rows),min(r['strong_min_margin'][2] for r in rows))

if __name__=='__main__':main()
