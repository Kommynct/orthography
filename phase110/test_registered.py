"""Independent frozen graph tests and historical exact canonical oracle."""
import json
import sys
from pathlib import Path
from registered import compare, full

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ci'))
from fixture_contract import generate, disjoint, evaluate


def classify(result):
    if result['status']!='exact': return 'unavailable'
    if full(result): return 'full'
    if not result['a']['edges'] and result['b']['edges']: return 'a_full_b_partial'
    if result['a']['edges'] and not result['b']['edges']: return 'b_full_a_partial'
    if result['a']['edges'] and result['b']['edges']: return 'both_partial'
    return 'topology_only'


def main():
    rows = json.loads((ROOT/'phase110/fixtures.json').read_text())['rows']
    evidence = []
    for row in rows:
        z = compare(row['a'],row['b'])
        v = compare(row['b'],row['a'])
        actual = classify(z)
        reverse = classify(v)
        expected_reverse = {'a_full_b_partial':'b_full_a_partial','b_full_a_partial':'a_full_b_partial'}.get(actual,actual)
        evidence.append({'id':row['id'],'split':row['split'],'expected':row['expect'],
                         'actual':actual,'reverse':reverse,'pass':actual==row['expect'] and reverse==expected_reverse,
                         'forward':z,'backward':v})
    dev,hold = [generate(seed,32,split) for seed,split in [(110001,'development'),(110002,'holdout')]]
    disjoint(dev,hold)
    oracle = {}
    for data in (dev,hold):
        predictions = {row['id']:full(compare(row['a'],row['b'])) for row in data['rows']}
        oracle[data['split']] = {'evaluation':evaluate(data,predictions),'predictions':predictions}
    out = {'scope':'exact registered synthetic structure only, not perceptual validation',
           'fixtures':evidence,'oracle':oracle,'release_qualified':False}
    dest = ROOT/'.ci-output/phase110'
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'registered.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    errors = [r['id'] for r in evidence if not r['pass']]
    print(json.dumps({'fixtures':len(evidence),'fixture_errors':errors,'oracle':{k:v['evaluation'] for k,v in oracle.items()}}))
    return bool(errors or any(v['evaluation']['errors'] for v in oracle.values()))


if __name__=='__main__': raise SystemExit(main())
