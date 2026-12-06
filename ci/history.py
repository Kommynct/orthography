"""Bounded historical retrieval: paths and line ranges before bulk reading."""
import argparse
import ast
import json
from pathlib import Path
from collections import defaultdict
import re

ROOT=Path(__file__).resolve().parents[1]


def selected(root, prefix=None):
    paths={root/'history/LESSONS.md',*root.glob('phase*/*.md'),*root.glob('orthography_phase*/*.md')}
    if prefix:
        target=(root/prefix).resolve()
        if not target.is_relative_to(root.resolve()):raise ValueError('path outside repository')
        paths={p for p in paths if p==target or p.is_relative_to(target)}
    return sorted(p for p in paths if p.is_file())


def sections(path):
    heading=path.name;start=1;lines=[]
    for i,line in enumerate(path.read_text().splitlines(),1):
        if re.match(r'^#{1,6} ',line):
            if lines:yield heading,start,lines
            heading=line.lstrip('# ').strip();start=i+1;lines=[]
        else:lines.append(line)
    if lines:yield heading,start,lines


def index(root=ROOT,prefix=None):
    if not prefix:return [p.relative_to(root).as_posix() for p in selected(root)]
    return [{'path':p.relative_to(root).as_posix(),'sections':[{'heading':h,'body_line':n} for h,n,_ in sections(p)]} for p in selected(root,prefix)]


def search(query,limit=6,root=ROOT,prefix=None):
    words=query.casefold().split()
    if not words or not 1<=limit<=50:raise ValueError('nonempty query and limit 1–50 required')
    matches=[]
    for p in selected(root,prefix):
        rel=p.relative_to(root).as_posix();phase=re.match(r'(?:orthography_)?phase(\d+)',rel)
        recent=int(phase[1]) if phase else 0
        for heading,start,lines in sections(p):
            offset=0
            while offset<len(lines):
                if not lines[offset].strip():offset+=1;continue
                end=offset+1
                # Treat each Markdown table row as its own finding, not one enormous paragraph.
                if not lines[offset].startswith('|'):
                    while end<len(lines) and lines[end].strip() and not lines[end].startswith('|'):end+=1
                paragraph='\n'.join(lines[offset:end]);hay=(heading+' '+paragraph).casefold()
                if all(w in hay for w in words):
                    # Favor exact phrase and actual body matches; recency breaks ties.
                    body=paragraph.casefold();score=(query.casefold() in body,sum(w in body for w in words),sum(min(body.count(w),3) for w in words),recent)
                    hit=min((body.index(w) for w in words if w in body),default=0);left=max(0,hit-120);excerpt=paragraph[left:left+650]
                    if left:excerpt='…'+excerpt
                    if left+650<len(paragraph):excerpt+='…'
                    matches.append((score,{'path':rel,'section':heading,'lines':[start+offset,start+end-1],'excerpt':excerpt}))
                offset=end
    matches.sort(key=lambda x:x[0],reverse=True)
    return [row for _,row in matches[:limit]]


def dependencies(targets,root=ROOT):
    paths=sorted(p for p in root.rglob('*.py') if not any(part.startswith('.') or part=='__pycache__' for part in p.relative_to(root).parts))
    modules=defaultdict(list)
    for p in paths:modules[p.stem].append(p)
    result=[]
    for target in targets:
        p=(root/target).resolve()
        if not p.is_relative_to(root.resolve()) or p not in paths:raise ValueError('expected repository Python file: '+target)
        tree=ast.parse(p.read_text());names=set()
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):names.update(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom) and node.module:names.add(node.module.split('.')[0])
        edges={}
        for name in sorted(names):
            candidates=modules.get(name,[]);local=[q for q in candidates if q.parent==p.parent]
            if candidates:edges[name]=[q.relative_to(root).as_posix() for q in (local or candidates)]
        result.append({'path':p.relative_to(root).as_posix(),'possible_internal_imports':edges})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    q=sub.add_parser('index');q.add_argument('--path')
    q=sub.add_parser('dependencies');q.add_argument('paths',nargs='+')
    q=sub.add_parser('search');q.add_argument('query');q.add_argument('--limit',type=int,default=6);q.add_argument('--path');a=p.parse_args()
    data=index(prefix=a.path) if a.mode=='index' else dependencies(a.paths) if a.mode=='dependencies' else search(a.query,a.limit,prefix=a.path)
    print(json.dumps(data,indent=2,ensure_ascii=False))
