"""Analytic Fréchet and fixed-registration route differential tests."""
import json
from pathlib import Path
import numpy as np
from route import compress,compare,frechet

ROOT=Path(__file__).resolve().parents[1]


def graph(g):return compress(g['points'],g['edges'])


def analytic():
    a=np.array([[0.,0.],[4.,0.]])
    tests=[('parallel_at_boundary',a,a+[0.,1.],1.,True),('parallel_outside',a,a+[0.,1.],.99,False),
           ('subdivision',a,np.array([[0.,0.],[.5,0.],[2.,0.],[4.,0.]]),1e-8,True),
           ('backtracking_reject',a,np.array([[0.,0.],[3.,0.],[1.,0.],[4.,0.]]),.99,False),
           ('backtracking_accept',a,np.array([[0.,0.],[3.,0.],[1.,0.],[4.,0.]]),1.01,True),
           ('reverse',a,a[::-1],.5,False),('bend',np.array([[0.,0.],[4.,0.],[4.,4.]]),np.array([[0.,0.],[2.,0.],[4.,0.],[4.,1.],[4.,4.]]),1e-8,True)]
    return [{'id':name,'expected':expected,'actual':frechet(p,q,e),'reverse':frechet(q,p,e)} for name,p,q,e,expected in tests]


def classify(r):
    if r['status']=='unavailable':return 'unavailable'
    a=bool(r['a']['unmatched_paths']);b=bool(r['b']['unmatched_paths'])
    return {(False,False):'full',(True,True):'both_partial',(False,True):'a_full_b_partial',(True,False):'b_full_a_partial'}[a,b]


def main():
    tests=analytic();rows=[]
    for r in json.loads((ROOT/'phase110/fixtures.json').read_text())['rows']:
        a,b=graph(r['a']),graph(r['b']);z=compare(a,b,1e-7);w=compare(b,a,1e-7);actual=classify(z);back=classify(w)
        rev={'a_full_b_partial':'b_full_a_partial','b_full_a_partial':'a_full_b_partial'}.get(r['expect'],r['expect'])
        rows.append({'id':r['id'],'expected':r['expect'],'actual':actual,'reverse':back,'pass':actual==r['expect'] and back==rev,'forward':z,'backward':w})
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True)
    (dest/'routes.json').write_text(json.dumps({'analytic':tests,'fixtures':rows,'scope':'development, finite proposals only'},indent=2)+'\n')
    errors=[r['id'] for r in rows if not r['pass']];bad=[r['id'] for r in tests if r['expected']!=r['actual'] or r['expected']!=r['reverse']]
    print(json.dumps({'analytic_errors':bad,'fixture_errors':errors,'analytic':len(tests),'fixtures':len(rows)}));return bool(errors or bad)


if __name__=='__main__':raise SystemExit(main())
