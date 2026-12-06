"""Search retained research reports and inspect static internal import candidates."""
import argparse
import ast
import json
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]


def reports(root=ROOT):
    return sorted(set([root/'history/LESSONS.md',*root.glob('phase*/REPORT.md'),*root.glob('orthography_phase*/REPORT.md'),*root.glob('phase*/*audit.md'),*root.glob('phase*/JOURNAL.md'),*root.glob('docs/decisions/*.md')]))


def sections(path):
    heading=path.name;start=1;lines=[]
    for i,line in enumerate(path.read_text().splitlines(),1):
        if line.startswith('#'):
            if lines:yield heading,start,'\n'.join(lines).strip()
            heading=line.lstrip('# ').strip();start=i;lines=[]
        else:lines.append(line)
    if lines:yield heading,start,'\n'.join(lines).strip()


def index(root=ROOT):
    return [{'path':p.relative_to(root).as_posix(),'sections':[{'heading':h,'line':n,'preview':t[:300]} for h,n,t in sections(p) if t]} for p in reports(root) if p.is_file()]


def search(query,limit,root=ROOT):
    words=query.casefold().split()
    if not words:raise ValueError('empty search')
    rows=[]
    for p in reports(root):
        if not p.is_file():continue
        for heading,line,body in sections(p):
            for paragraph in body.split('\n\n'):
                if all(w in (heading+' '+paragraph).casefold() for w in words):
                    rows.append({'path':p.relative_to(root).as_posix(),'section':heading,'section_line':line,'excerpt':paragraph[:1500]})
                    if len(rows)>=limit:return rows
    return rows


def dependencies(root=ROOT):
    paths=sorted(p for p in root.rglob('*.py') if not any(part.startswith('.') or part=='__pycache__' for part in p.relative_to(root).parts))
    modules=defaultdict(list)
    for p in paths:modules[p.stem].append(p)
    result=[]
    for p in paths:
        try:tree=ast.parse(p.read_text())
        except (SyntaxError,UnicodeError):continue
        names=set()
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):names.update(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom) and node.module:names.add(node.module.split('.')[0])
        edges={}
        for name in sorted(names):
            candidates=modules.get(name,[])
            local=[q for q in candidates if q.parent==p.parent]
            if candidates:edges[name]=[q.relative_to(root).as_posix() for q in (local or candidates)]
        if edges:result.append({'path':p.relative_to(root).as_posix(),'possible_internal_imports':edges})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True);sub.add_parser('index');sub.add_parser('dependencies');q=sub.add_parser('search');q.add_argument('query');q.add_argument('--limit',type=int,default=20);a=p.parse_args()
    data=index() if a.mode=='index' else dependencies() if a.mode=='dependencies' else search(a.query,a.limit)
    print(json.dumps(data,indent=2))
