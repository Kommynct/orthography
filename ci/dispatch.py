"""Explicit routing intent, separate from the immutable scientific request.

Writing an experiment does not submit hosted compute. Only a matching hosted
marker on main or a deliberate manual workflow dispatch can do that.
"""
import argparse
import json
from pathlib import Path
import sys
from run import ROOT, atomic_json, read_plan, require_active, sha

MARKERS={'hosted':'hosted-request.json','self-hosted':'hosted-request.json','local':'owner-worker-request.json'}


def expected(request_path, backend, export_source=False, source_only=False):
    if backend not in MARKERS:raise ValueError('invalid dispatch backend')
    request,_,_,_=read_plan(request_path)
    if type(export_source) is not bool or type(source_only) is not bool or (export_source and backend!='hosted') or (source_only and not export_source):raise ValueError('source-only requires explicit hosted export')
    if not source_only:require_active(request)
    value={'schema':1,'backend':backend,'request_id':request['request_id'],'request_sha256':sha(request_path)}
    if export_source:value['export_source']=True
    if source_only:value['source_only']=True
    return value


def verify(request_path,marker_path,backend):
    if marker_path.is_symlink() or not marker_path.is_file():raise ValueError('explicit dispatch marker missing')
    actual=json.loads(marker_path.read_text())
    if not isinstance(actual,dict):raise ValueError('invalid dispatch marker')
    wanted=expected(request_path,backend,actual.get('export_source',False),actual.get('source_only',False))
    if actual!=wanted:raise ValueError('dispatch marker does not match exact request and backend')
    return wanted


def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=('write','verify'))
    p.add_argument('backend',choices=tuple(MARKERS))
    p.add_argument('--export-source',action='store_true')
    p.add_argument('--source-only',action='store_true',help='export source without executing any research tasks')
    a=p.parse_args()
    request=ROOT/'ci/experiment.json';marker=ROOT/'ci'/MARKERS[a.backend]
    if a.command=='write':
        value=expected(request,a.backend,a.export_source or a.source_only,a.source_only)
        if marker.exists() and json.loads(marker.read_text())==value:
            raise ValueError('unchanged dispatch; inspect previous run, do not automatically retry')
        atomic_json(marker,value)
        print(marker.relative_to(ROOT))
    else:
        value=verify(request,marker,a.backend)
        import os
        if 'GITHUB_OUTPUT' in os.environ:
            with open(os.environ['GITHUB_OUTPUT'],'a') as out:
                out.write('export_source='+str(value.get('export_source',False)).lower()+'\n'+'source_only='+str(value.get('source_only',False)).lower()+'\n')
        print(json.dumps(value,sort_keys=True))


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError) as e:print(f'dispatch: {e}',file=sys.stderr);raise SystemExit(2)
