"""Analytic open-interior topology and all-bank native fragility witnesses."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import numpy as np
import shapely as S
from shapely import affinity as A
from interior_topology import topology,adaptive_raw,persistence,descriptor
from registration import describe as canonical
from audit_general_graph import bank,HIST
from test_specificity import CH,NAMES,parts
from general_graph import compare,descriptor as original
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'.ci-output/phase110'


def independent_count(x,e):
    n=len(x);adj=[[] for _ in x]
    for i,j in e:adj[i].append(j);adj[j].append(i)
    seen=set();c=0
    for i in range(n):
        if i in seen:continue
        c+=1;seen.add(i);q=[i]
        while q:
            for j in adj[q.pop()]:
                if j not in seen:seen.add(j);q.append(j)
    return [c,len(e)-n+c]


def fixtures():
    ext=[(0,0),(10,0),(10,10),(0,10)];loop=S.Polygon(ext,[[(3,3),(7,3),(7,7),(3,7)]]);touch=S.Polygon([*ext,(0,5)],[[(0,5),(3,3),(3,7)]]);two=S.Polygon(ext,[[(1,5),(3,3),(5,5),(3,7)],[(5,5),(7,3),(9,5),(7,7)]]);mp=S.MultiPolygon([S.box(0,0,2,2),S.box(2,2,4,4)]);neck=S.union_all([S.box(0,0,3,4),S.box(6,0,9,4),S.box(3,1.99,6,2.01)]);cases=[('rectangle',S.box(0,0,4,7),[1,0]),('loop',loop,[1,1]),('outer-contact',touch,[1,0]),('touching-holes',two,[1,1]),('point-contact-components',mp,[2,0]),('thin-bridge',neck,[1,0])];rows=[]
    for name,p,expect in cases:
        assert p.is_valid,name
        for angle in (0.,23.,77.):
            q=canonical(A.rotate(p,angle)).p;t=topology(q);assert t['interior']==expect,(name,t);g=adaptive_raw(q);assert g['status']=='ok',(name,g)
            assert independent_count(g['points'],g['edges'])==expect;rows.append({'case':name,'angle':angle,'topology':t,'attempts':g['attempts']})
    # Preserve observed numerical failure in an equivalent un-noded contact.
    un_noded=S.Polygon(ext,[[(0,5),(3,3),(3,7)]]);q=canonical(A.rotate(un_noded,77.)).p
    if not q.is_valid:
        g=adaptive_raw(q);assert g['status']=='unavailable';rows.append({'case':'un-noded-contact','angle':77.,'reason':g['reason'],'validity':S.is_valid_reason(q)})
    assert topology(neck.buffer(-.009))['interior']==[1,0] and topology(neck.buffer(-.011))['interior']==[2,0]
    assert topology(touch.buffer(-1e-5))['interior']==[1,0]
    assert topology(loop.buffer(-.1))['interior']==[1,1]
    return rows


def main():
    DEST.mkdir(parents=True,exist_ok=True);z=fixtures();(DEST/'interior_topology_oracles.json').write_text(json.dumps(z,allow_nan=False)+'\n');print('interior oracles',len(z),flush=True);out=[];repair=[]
    for name in [*NAMES,*HIST]:
        shapes,meta=bank(name);rows=[]
        for ch,p in zip(CH,shapes):rows.append({'query':ch,'result':persistence(p)})
        out.append({'name':name,'source':meta,'rows':rows})
        changes=[r['query'] for r in rows if r['result']['rows'][2]['eroded']!=r['result']['native']['interior']];print(name,'topology changes at .001',changes,flush=True)
        if name not in HIST:continue
        for kind in ('full','core'):
            path=DEST/f'general_{name}_{kind}.json';before=json.loads(path.read_text());missing={m[0] for m in before['missing']};d={}
            for ch,p in zip(CH,shapes):
                if ch not in missing:continue
                q=p if kind=='full' else parts(p)[0];g=descriptor(q);raw=g.get('raw',g);row={'name':name,'kind':kind,'query':ch,'status':g['status'],'topology':raw['native_topology'],'attempts':raw['attempts']}
                if g['status']=='ok':assert independent_count(raw['points'],raw['edges'])==raw['native_topology']['interior'];row['retained_length']=g['graph']['retained_length']
                repair.append(row);print(name,kind,ch,g['status'],raw['attempts'][-1]['spacing'],flush=True)
    (DEST/'native_offset_persistence.json').write_text(json.dumps(out,allow_nan=False,separators=(',',':'))+'\n');(DEST/'adaptive_graph_repairs.json').write_text(json.dumps(repair,allow_nan=False,separators=(',',':'))+'\n')

if __name__=='__main__':main()
