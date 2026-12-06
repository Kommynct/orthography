"""Independent structural invariance and common-template counterexamples."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as S
from coherent import describe,compare,apply,inverse,evidence,region_evidence
from whole_audit import common
import loop_alignment as loop


def main():
    ring=S.Point(0,0).buffer(.45,quad_segs=32).difference(S.Point(0,0).buffer(.30,quad_segs=32))
    base=ring.union(S.box(.40,-.06,.54,.06));short=ring.union(S.box(.40,-.025,.53,.025));long=ring.union(S.box(.40,-.025,.99,.025));top=ring.union(S.box(-.025,.40,.025,.99))
    out={};rows={}
    for name,p in [('copy',base),('small_attachment',short),('long_attachment',long),('rotated_long_attachment',top)]:
        a,b=describe(base),describe(p);x,y=compare(a,b),compare(b,a);u=loop.compare(loop.describe(base),loop.describe(p));assert u is not None and u['partition_error']<1e-9
        err=max(abs(x[k]-y[k]) for k in ('dice','near','boundary_near'));assert err<1e-8
        rows[name]={'whole':{k:x[k] for k in ('dice','near','boundary_near')},'reverse_error':err,'loop':u}
    assert rows['copy']['whole']['dice']>1-1e-8
    assert rows['small_attachment']['loop']['loop_near']>.95
    assert rows['long_attachment']['whole']['boundary_near']<rows['small_attachment']['whole']['boundary_near']-.1
    assert max(rows['long_attachment']['loop']['attachment_unmatched'])>max(rows['small_attachment']['loop']['attachment_unmatched'])
    out['attachment_fixtures']=rows
    copies=[]
    for angle in (.17,.69,1.22,2.07):
        t=np.array([angle,1.3,-1,8.5,-4.3]);p=apply(base,t);err=base.symmetric_difference(apply(p,inverse(t))).area;assert err<1e-10
        x=compare(describe(base),describe(p));assert x['dice']>.99;copies.append({'angle':angle,'dice':x['dice'],'near':x['near'],'boundary_near':x['boundary_near'],'inverse_area_error':err})
    out['transformed_copies']=copies
    p=S.Point(-1,0).buffer(.3);q=S.Point(1,0).buffer(.3);r=S.Point(0,2).buffer(.3);s=S.Point(0,-2).buffer(.3)
    A,B,C=p.union(q),p.union(r),q.union(s);assert A.intersection(B).area>0 and A.intersection(C).area>0
    z=[common(A,[(B,1),(C,1)],tol) for tol in (0,.05)];assert z==[(0.,0.),(0.,0.)]
    small=common(p,[(B,1),(A,1)],0);assert abs(small[0]-1)<1e-8 and abs(small[1]-.5)<1e-8
    out['family']={'different_pair_witnesses':z,'small_anchor':small,'pairwise_overlap':[A.intersection(B).area,A.intersection(C).area]}
    assert region_evidence([],[])==[None,None,None,None];assert region_evidence([p],[])[0]==0
    # Region matching cannot count one region twice.
    multi=region_evidence([p.union(q).convex_hull],[p,q]);assert multi[3]==1
    out['missing_and_assignment']={'both_absent':region_evidence([],[]),'one_absent':region_evidence([p],[]),'one_to_many':multi}
    # Archive evidence retains original mass partition and all eligible pairs.
    D=Path(__file__).parent;loop_rows=[]
    for f in sorted(D.glob('loop_witness_*.json')):loop_rows.extend(json.loads(f.read_text()))
    assert len(loop_rows)==514 and max(r['partition_error'] for r in loop_rows)<1e-8
    out['historical_loop_pairs']={'count':len(loop_rows),'max_partition_error':max(r['partition_error'] for r in loop_rows)}
    (D/'correspondence_tests.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':main()
