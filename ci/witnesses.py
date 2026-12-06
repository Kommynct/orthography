"""Index stored diagnostic witnesses by candidate and protocol, never combine scores."""
import argparse
import json
from pathlib import Path
import math


def index(root):
    rows=[]
    def add(path,protocol,condition,a,b,value):
        if not isinstance(a,str) or not isinstance(b,str) or type(value) not in (int,float) or not math.isfinite(value):raise ValueError('invalid diagnostic witness')
        rows.append({'evidence':path.relative_to(root).as_posix(),'candidate':path.parent.relative_to(root).as_posix(),'protocol':protocol,'condition':condition,'a':a,'b':b,'value':value})
    for path in sorted(root.rglob('independent.json')):
        data=json.loads(path.read_text())
        if not isinstance(data,dict) or not isinstance(data.get('scope'),str) or 'independent historical optical and shape audit' not in data['scope']:continue
        for scale,info in data.get('optical',{}).items():
            for pair,v in info.get('closest',[]):add(path,'phase109-independent-aligned-v1','optical-'+scale,pair[0],pair[1],v)
        for mode,info in data.get('shape',{}).items():
            for a,b,v in info.get('worst',[]):add(path,'phase109-independent-aligned-v1','shape-'+mode,a,b,v)
    for path in sorted(root.rglob('whole_summary.json')):
        data=json.loads(path.read_text())
        if not isinstance(data,dict) or 'Phase108 complete bidirectional alignment' not in data.get('scope',''):continue
        for pair,v in data.get('worst',[]):add(path,'phase108-whole-outline-v1','near',pair[0],pair[1],v)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
    print(json.dumps({'scope':'stored selected diagnostic witnesses, not human labels or acceptance gates','rows':index(a.root)},indent=2))
