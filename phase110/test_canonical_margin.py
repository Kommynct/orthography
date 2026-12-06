"""Centered diameter-normalized dominant component stress, separate from reading optics."""
from pathlib import Path
import json
import numpy as np
from shapely import affinity as A
from registration import describe
from identity_margin import coefficients
from test_native_attenuation import cover
from test_specificity import historical,CH,NAMES,load_font,parts
ROOT=Path(__file__).resolve().parents[1]


def canonical(p):
    q=describe(p).p
    return A.translate(A.scale(q,16.,16.,origin=(0.,0.)),12.,18.)


def main():
    banks=[(name,CH,load_font(name)[0]) for name in NAMES];h=historical();banks.append(('109003-partial',''.join(h),list(h.values())));out=[]
    for bank,chars,shapes in banks:
        full=[canonical(p) for p in shapes];core=[canonical(parts(p)[0]) for p in shapes]
        for scale in (1,2):
            t=cover(full,scale);q=cover(core,scale)
            for sigma in (.6,1.2):
                v=coefficients(t,sigma*scale);s=q.reshape(len(q),-1)@v.reshape(len(v),-1).T;rows=[]
                for i in range(len(q)):
                    rivals=[j for j in range(len(q)) if j!=i];margin=s[i,i]-s[i,rivals];rows.append({'query':chars[i],'rivals':''.join(chars[j] for j in rivals),'margin':margin.tolist()})
                out.append({'bank':bank,'scale':scale,'sigma':sigma,'rows':rows});bad=[(r['query'],r['rivals'][int(np.argmin(r['margin']))],min(r['margin'])) for r in rows if min(r['margin'])<=0];print(bank,scale,sigma,len(bad),bad[:6],flush=True)
    p=ROOT/'.ci-output/phase110/canonical_margin.json';p.write_text(json.dumps(out,separators=(',',':'))+'\n')

if __name__=='__main__':main()
