"""Independent constructed same-core and benign-motif comparisons."""
from pathlib import Path
import json
import numpy as np
from shapely import affinity as A
from canonical_fixtures import families
from test_canonical_margin import canonical
from identity_margin import coefficients
from test_native_attenuation import cover
from test_specificity import parts


def main():
    rows=[]
    for split,seed in [('development',110131),('holdout',110141)]:
        for f in families(seed):
            base,weak,strong=[f[k] for k in ('base','weak','strong')];assert len(parts(weak))==len(parts(strong))==2;assert parts(weak)[0].symmetric_difference(f['core']).area<1e-10
            a,b=canonical(base),canonical(f['core']);assert a.symmetric_difference(b).area<1e-8
            shapes=[base,weak,strong];t=[canonical(p) for p in shapes];q=[canonical(parts(p)[0]) for p in shapes]
            for scale in (1,2):
                x=cover(t,scale);y=cover(q,scale)
                for sigma in (.6,1.2):
                    v=coefficients(x,sigma*scale);s=y.reshape(3,-1)@v.reshape(3,-1).T;weak_margin=float(s[1,1]-s[1,0]);strong_margin=float(min(s[2,2]-s[2,0],s[2,2]-s[2,1]));rows.append({'id':f['id'],'split':split,'scale':scale,'sigma':sigma,'weak_margin':weak_margin,'strong_margin':strong_margin,'weak_detected':weak_margin<0,'strong_preserved':strong_margin>0,'core_share':parts(weak)[0].area/weak.area})
    out={'scope':'independent synthetic directional structural stress only','rows':rows};root=Path(__file__).resolve().parents[1];(root/'.ci-output/phase110/canonical_fixtures.json').write_text(json.dumps(out,indent=2)+'\n')
    print(len(rows),sum(r['weak_detected'] for r in rows),sum(r['strong_preserved'] for r in rows),max(r['weak_margin'] for r in rows),min(r['strong_margin'] for r in rows))

if __name__=='__main__':main()
