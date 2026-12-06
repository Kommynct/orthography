"""Verify isolated results and publish a new orphan branch, without running research code."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import re
from urllib.parse import quote
from run import ROOT, IDENT, POLICY, atomic_json, check_size, git, read_plan, sha


def collect(source,run_key,commit,dest):
    request,reg,exp,_=read_plan()
    expected={**reg,**exp};rows={}
    if not IDENT.fullmatch(run_key):raise ValueError('invalid run key')
    dest.mkdir(parents=True,exist_ok=False)
    from shards import verify, inheritance, SUCCESS
    inherited=inheritance(source,expected,run_key)
    for name,steps in expected.items():
        folder=source/name
        row={'status':'missing'}
        if folder.exists():
            try:
                origin=inherited.get(name)
                original_key=origin['origin_run_key'] if origin else run_key
                m=verify(folder,request,commit,name,steps,name in reg,original_key)
                if origin and (m['status'] not in SUCCESS or sha(folder/'manifest.json')!=origin['manifest_sha256']):
                    raise ValueError('inherited shard mismatch')
                shutil.copytree(folder,dest/name)
                row={'status':m['status'],'steps':len(m['steps']),'files':len(m['files']),'manifest_sha256':sha(dest/name/'manifest.json'),'origin_run_key':original_key,'inherited':bool(origin)}
            except (OSError,ValueError,KeyError,TypeError) as e:
                row={'status':'invalid','reason':str(e)}
        if name in inherited and row['status']=='missing':
            row={'status':'invalid','reason':'missing inherited shard'}
        rows[name]=row
    if inherited:
        atomic_json(dest/'inheritance.json',{'schema':1,'shards':inherited})
    unexpected=sorted(p.name for p in source.iterdir() if p.name not in expected and p.name!='inheritance.json') if source.exists() else []
    complete=not unexpected and all(rows[k]['status']==('assertions-completed' if k in reg else 'completed-unqualified') for k in expected)
    result={'schema':2,'source_commit':commit,'request_id':request['request_id'],'request_sha256':sha(ROOT/'ci/experiment.json'),'run_key':run_key,
            'status':'completed-unqualified' if complete else 'incomplete-or-failed','release_qualified':False,'shards':rows,'unexpected_entries':unexpected,'inherited_shards':sorted(inherited),'fresh_shards':sorted(k for k,v in rows.items() if v.get('inherited') is False)}
    from metrics import collect_metrics, markdown
    try:
        metric_rows=collect_metrics(dest);atomic_json(dest/'metrics.json',metric_rows)
    except (ValueError,KeyError,TypeError,OSError) as e:
        metric_rows=[];result['status']='incomplete-or-failed';result['metrics_error']=str(e)
    from report_pairs import render
    reports=[];report_errors=[]
    for path in sorted(dest.rglob('independent.json')):
        target=dest/'reports'/path.parent.relative_to(dest)/'worst-pairs.svg'
        try:
            if render(path.parent,target):reports.append(target.relative_to(dest).as_posix())
        except (ValueError,KeyError,TypeError,OSError) as e:
            report_errors.append({'candidate':path.parent.relative_to(dest).as_posix(),'error':type(e).__name__})
    from witnesses import index as witness_index
    try:
        atomic_json(dest/'counterexamples.json',witness_index(dest))
    except (ValueError,KeyError,TypeError,OSError,IndexError) as e:
        result['status']='incomplete-or-failed';result['counterexample_index_error']=type(e).__name__
        atomic_json(dest/'counterexamples.json',[])
    result['derived_reports']=reports
    if report_errors:result['derived_report_errors']=report_errors
    atomic_json(dest/'index.json',result)
    lines=['# Research run '+run_key,'',f'Source commit: `{commit}`; request: `{request["request_id"]}`.', '', '**'+result['status']+'**. No release qualification.', '', '| Shard | Status | Evidence origin |', '|---|---|---|']
    for name,row in rows.items():
        lines.append(f'| {name} | {row["status"]} | {row.get("origin_run_key","-")} {"(inherited)" if row.get("inherited") else ""} |')
    lines += ['', '[Machine-readable index](index.json)', '[Stored diagnostic counterexamples](counterexamples.json)', '', '## Metrics (protocol-specific)', '', *markdown(metric_rows), '', '## Verified evidence']
    for name in expected:
        if not (dest/name/'manifest.json').is_file():continue
        lines += ['', '### '+name, '', f'[Manifest]({quote(name)}/manifest.json)']
        for p in sorted((dest/name).rglob('*')):
            if p.is_file() and p.suffix.lower() in ('.png','.svg','.log','.json') and p.name!='manifest.json':
                rel=str(p.relative_to(dest));label=rel.replace(chr(91),chr(40)).replace(chr(93),chr(41));lines.append(f'- [{label}]({quote(rel)})')
                if p.suffix.lower()=='.png' and ('alphabet' in p.name or 'specimen' in p.name) and p.stat().st_size<2*1024**2:lines.append(f'  ![{label}]({quote(rel)})')
    if reports:
        lines += ['', '## Worst-pair visual witnesses', '']
        lines += [f'- [{p}]({quote(p)})' for p in reports]
    if report_errors:lines += ['', 'Some derived pair reports failed; inspect index.json.']
    (dest/'README.md').write_text('\n'.join(lines)+'\n')
    return result


def publish(stage,run_key,remote):
    if not IDENT.fullmatch(run_key):raise ValueError('invalid run key')
    env=os.environ.copy()
    env.update(GIT_AUTHOR_NAME='Orthography research',GIT_AUTHOR_EMAIL='orthography-research@users.noreply.github.com',GIT_COMMITTER_NAME='Orthography research',GIT_COMMITTER_EMAIL='orthography-research@users.noreply.github.com')
    # A temporary index ensures no modification of the source checkout.
    fd,index=tempfile.mkstemp(prefix='result-index-',dir=stage.parent);os.close(fd);os.unlink(index)
    env['GIT_INDEX_FILE']=index
    def g(*args):return subprocess.check_output(['git','--git-dir='+git('rev-parse','--absolute-git-dir'),'--work-tree='+str(stage),*args],env=env,text=True,cwd=stage).strip()
    g('add','-f','--','results');tree=g('write-tree');commit=g('commit-tree',tree,'-m',f'Research results {run_key} (unqualified)')
    ref='refs/heads/results/'+run_key
    source=json.loads((stage/'results/index.json').read_text()).get('source_commit')
    if not isinstance(source,str) or not re.fullmatch(r'[0-9a-f]{40}',source):raise ValueError('missing source commit for result registry')
    tag=f'refs/tags/research/{source}/{run_key}'
    subprocess.run(['git','-C',str(ROOT),'push','--atomic',f'--force-with-lease={ref}:',f'--force-with-lease={tag}:',remote,f'{commit}:{ref}',f'{commit}:{tag}'],check=True)
    return ref


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--run-key',required=True);p.add_argument('--remote',default='origin');mode=p.add_mutually_exclusive_group();mode.add_argument('--verify-only',action='store_true');mode.add_argument('--prepare-dir',type=Path);a=p.parse_args()
    commit=git('rev-parse','HEAD')
    if os.environ.get('GITHUB_SHA',commit)!=commit:raise ValueError('source SHA mismatch')
    if a.prepare_dir:
        stage=a.prepare_dir.resolve();stage.mkdir(parents=True,exist_ok=False)
        index=collect(a.source.resolve(),a.run_key,commit,stage/'results')
        from connector_bridge import publication_packet
        publication_packet(stage,commit,a.run_key)
        print(json.dumps(index,indent=2))
        return int(index['status']!='completed-unqualified')
    with tempfile.TemporaryDirectory(prefix='orthography-publish-') as d:
        stage=Path(d)/'tree';stage.mkdir()
        index=collect(a.source.resolve(),a.run_key,commit,stage/'results')
        print(json.dumps(index,indent=2))
        if not a.verify_only:
            ref=publish(stage,a.run_key,a.remote)
            print(ref)
            if 'GITHUB_STEP_SUMMARY' in os.environ:
                with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
                    f.write(f'## Research {index["request_id"]}\n\n{index["status"]}; no release qualification.\n\n[Verified result index]({os.environ["GITHUB_SERVER_URL"]}/{os.environ["GITHUB_REPOSITORY"]}/blob/{ref.removeprefix("refs/heads/")}/results/index.json)\n')
        return int(index['status']!='completed-unqualified')


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print(f'publish: {e}',file=sys.stderr);raise SystemExit(2)
