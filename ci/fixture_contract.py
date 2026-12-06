"""Exact toy graph witnesses for observer development, not human similarity labels or synthesis seeds."""
import argparse
import hashlib
import json
import random
from pathlib import Path


def canonical(graph):
    points=[tuple(p) for p in graph['points']]
    if any(len(p)!=2 or any(type(v) is not int for v in p) for p in points) or len(set(points))!=len(points):
        raise ValueError('invalid graph points')
    edges=set()
    for i,j in graph['edges']:
        if type(i) is not int or type(j) is not int or not 0<=i<len(points) or not 0<=j<len(points) or i==j:raise ValueError('invalid graph edge')
        e=tuple(sorted((points[i],points[j])))
        if e in edges:raise ValueError('duplicate edge')
        edges.add(e)
    while True:
        adj={}
        for a,b in edges:adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
        for p,neighbors in sorted(adj.items()):
            if len(neighbors)!=2:continue
            a,b=sorted(neighbors)
            u=(a[0]-p[0],a[1]-p[1]);v=(b[0]-p[0],b[1]-p[1])
            if u[0]*v[1]-u[1]*v[0]==0 and u[0]*v[0]+u[1]*v[1]<0:
                edges.remove(tuple(sorted((a,p))));edges.remove(tuple(sorted((b,p))));edges.add(tuple(sorted((a,b))))
                break
        else:return sorted(edges)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def generate(seed,count,split):
    if type(seed) is not int or not 1<=count<=1000 or split not in ('development','holdout'):
        raise ValueError('invalid fixture generation request')
    rng=random.Random(seed);rows=[]
    for i in range(count):
        n=rng.randrange(4,8)
        points=[[8*j,4*rng.randrange(-6,7)] for j in range(n)]
        trunk=[[j,j+1] for j in range(n-1)]
        attachment=rng.randrange(1,n-1)
        graph={'points':points+[[points[attachment][0],points[attachment][1]+8]],'edges':trunk+[[attachment,n]]}
        a,b=trunk[rng.randrange(len(trunk))]
        mid=[(points[a][k]+points[b][k])//2 for k in range(2)]
        subdiv={'points':graph['points']+[mid],'edges':[e for e in graph['edges'] if e!=[a,b]]+[[a,n+1],[n+1,b]]}
        reversed_edges={'points':graph['points'],'edges':[e[::-1] for e in reversed(graph['edges'])]}
        removed={'points':points,'edges':trunk}
        other=(attachment+1)%(n-2)+1
        if other==attachment:other=1 if attachment!=1 else n-2
        changed={'points':points+[[points[other][0],points[other][1]+8]],'edges':trunk+[[other,n]]}
        family=fingerprint({'seed':seed,'index':i})[:24]
        for relation,variant,same in [('subdivision',subdiv,True),('edge-order',reversed_edges,True),('branch-removal',removed,False),('attachment-change',changed,False)]:
            rows.append({'id':family+'-'+relation,'family':family,'split':split,'relation':relation,'a':graph,'b':variant,'same_native_graph':same})
    result={'schema':1,'scope':'synthetic exact straight graph structure; no human recognition label','split':split,'seed_sha256':fingerprint(seed),'rows':rows}
    validate(result)
    return result


def validate(data):
    if data['schema']!=1 or data['split'] not in ('development','holdout') or not data['rows']:
        raise ValueError('invalid fixture manifest')
    ids=set()
    for row in data['rows']:
        if row['id'] in ids or row['split']!=data['split'] or type(row['same_native_graph']) is not bool:
            raise ValueError('duplicate or invalid fixture row')
        ids.add(row['id'])
        if (canonical(row['a'])==canonical(row['b']))!=row['same_native_graph']:
            raise ValueError('fixture oracle contradiction: '+row['id'])
    return ids


def disjoint(dev,holdout):
    validate(dev);validate(holdout)
    if (dev['split'],holdout['split'])!=('development','holdout') or dev['seed_sha256']==holdout['seed_sha256']:
        raise ValueError('holdout must use independent seed')
    if {r['family'] for r in dev['rows']}&{r['family'] for r in holdout['rows']}:
        raise ValueError('family leakage')
    def geometries(data):
        return {fingerprint(canonical(r[k])) for r in data['rows'] for k in ('a','b')}
    if geometries(dev)&geometries(holdout):raise ValueError('exact geometry leakage')


def evaluate(data,predictions):
    ids=validate(data)
    if set(predictions)!=ids or any(type(v) is not bool for v in predictions.values()):
        raise ValueError('missing, unexpected or invalid predictions')
    errors=[r['id'] for r in data['rows'] if predictions[r['id']]!=r['same_native_graph']]
    return {'scope':'exact synthetic graph invariance only','cases':len(ids),'errors':errors,'release_qualified':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('generate');q.add_argument('--seed',type=int,required=True);q.add_argument('--count',type=int,required=True);q.add_argument('--split',choices=('development','holdout'),required=True);q.add_argument('--out',type=Path,required=True)
    q=sub.add_parser('disjoint');q.add_argument('development',type=Path);q.add_argument('holdout',type=Path)
    q=sub.add_parser('evaluate');q.add_argument('fixtures',type=Path);q.add_argument('predictions',type=Path)
    a=p.parse_args()
    if a.command=='generate':
        with a.out.open('x') as f:json.dump(generate(a.seed,a.count,a.split),f,indent=2)
    elif a.command=='disjoint':disjoint(json.loads(a.development.read_text()),json.loads(a.holdout.read_text()))
    else:
        result=evaluate(json.loads(a.fixtures.read_text()),json.loads(a.predictions.read_text()))
        print(json.dumps(result,indent=2));raise SystemExit(bool(result['errors']))
