"""Offline, filterable research evidence dashboard. No server, external assets or scalar rankings."""
import argparse
import html
import json
from pathlib import Path
from collections import defaultdict
from urllib.parse import quote
from run import check_size, sha, IDENT
from metrics import collect_metrics, comparable

STYLE="""body{font:15px system-ui,sans-serif;max-width:1150px;margin:2rem auto;padding:0 1rem;background:#121417;color:#e7e9ed}h1,h2{font-weight:600}p{color:#b4bdc8}a{color:#8dccff}table{border-collapse:collapse;width:100%;margin:1rem 0}td,th{padding:.55rem;text-align:left;border-bottom:1px solid #383d45;vertical-align:top}th{color:#a6b5c5}code{overflow-wrap:anywhere}select,input{color:inherit;background:#20252c;border:1px solid #545d68;padding:.5rem;max-width:100%}section{margin:2rem 0}small{color:#a6b5c5}.number{font-variant-numeric:tabular-nums}.scroll{overflow:auto}.warn{color:#ffca91}.controls{display:flex;flex-wrap:wrap;gap:1rem;align-items:center}details{margin:.7rem 0}"""
SCRIPT="""const filter=()=>{const q=document.getElementById('query').value.toLowerCase(),p=document.getElementById('protocol').value;for(const row of document.querySelectorAll('[data-search]'))row.hidden=!(row.dataset.search.toLowerCase().includes(q)&&(!p||!row.dataset.protocol||row.dataset.protocol===p));};for(const x of document.querySelectorAll('input,select'))x.addEventListener('input',filter);"""


def escape(value):
    return html.escape(str(value),quote=True)


def read(root):
    root=root.resolve()
    index_path=root/'index.json'
    if index_path.is_symlink() or not index_path.is_file():raise ValueError('missing regular run index')
    index=json.loads(index_path.read_text())
    run_key=index.get('run_key');source=index.get('source_commit')
    if not isinstance(run_key,str) or not IDENT.fullmatch(run_key) or not isinstance(source,str) or len(source)!=40 or any(c not in '0123456789abcdef' for c in source) or index.get('release_qualified') is not False:
        raise ValueError('invalid index provenance')
    rows=[]
    for name,row in index['shards'].items():
        if not IDENT.fullmatch(name):raise ValueError('invalid shard name')
        folder=root/name
        if not folder.exists():
            if row['status'] not in ('missing','invalid'):raise ValueError('shard evidence missing')
            rows.append({'shard':name,'status':row['status'],'origin':None,'steps':[]});continue
        if folder.is_symlink() or not folder.is_dir():raise ValueError('invalid shard directory')
        path=folder/'manifest.json'
        if path.is_symlink() or not path.is_file() or sha(path)!=row.get('manifest_sha256'):raise ValueError('shard manifest differs from index')
        m=json.loads(path.read_text())
        if m.get('source_commit')!=source or m.get('request_sha256')!=index.get('request_sha256') or m.get('shard')!=name or m.get('status')!=row['status'] or m.get('run_key')!=row.get('origin_run_key',run_key) or m.get('release_qualified') is not False or check_size(folder)!=m.get('files'):
            raise ValueError('shard provenance or inventory mismatch')
        rows.append({'shard':name,'status':m['status'],'origin':m['run_key'],'steps':m['steps']})
    # Compare only completed, integrity-checked run metrics; failed evidence is retained but not ranked.
    data=[]
    if index['status']=='completed-unqualified':
        data=collect_metrics(root)
        stored=root/'metrics.json'
        if stored.is_symlink() or not stored.is_file() or json.loads(stored.read_text())!=data:raise ValueError('aggregate metric mismatch')
    return {'root':root,'index':index,'shards':rows,'metrics':data}


def render(runs):
    groups=defaultdict(list)
    for data in runs:
        for key,rows in comparable(data['metrics']).items():
            groups[key].extend((data,r) for r in rows)
    protocols=sorted({key[0] for key in groups})
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Orthography evidence</title><style>'+STYLE+'</style><h1>Orthography research evidence</h1>',
         '<p>Offline integrity-checked exports. Execution and diagnostic metrics are not scientific qualification. Inherited shards are not independent replications.</p><div class="controls"><label>Search <input id="query" placeholder="Run, source, candidate, metric"></label><label>Protocol <select id="protocol"><option value="">All protocols</option>']
    out.extend('<option>'+escape(p)+'</option>' for p in protocols)
    out.append('</select></label></div><section><h2>Runs and shard lineage</h2><div class="scroll"><table><thead><tr><th>Run / source</th><th>Status</th><th>Shard origin</th><th>Task runtime</th></tr></thead><tbody>')
    seen=set()
    for data in runs:
        index=data['index'];key=index['run_key'];source=index['source_commit']
        if (source,key) in seen:raise ValueError('duplicate run export')
        seen.add((source,key))
        root=data['root'];url=(root/'index.json').as_uri()
        for row in data['shards']:
            origin=row['origin'];description='inherited from '+origin if origin and origin!=key else (origin or 'no evidence')
            elapsed=sum(s.get('seconds',0) for s in row['steps'])
            out.append(f'<tr data-search="{escape(key+" "+source+" "+row["shard"]+" "+row["status"]+" "+description)}"><td><a href="{escape(url)}">{escape(key)}</a><br><small>{escape(source)}</small></td><td>{escape(index["status"])}<br>{escape(row["shard"])}: {escape(row["status"])}</td><td>{escape(description)}</td><td class="number">{elapsed:.3f} s recorded</td></tr>')
    out.append('</tbody></table></div></section><section><h2>Comparable metric groups</h2><p>Each group is one protocol, metric, unit and direction. No cross-protocol aggregation or overall fitness.</p>')
    if not groups:out.append('<p>No standardized metrics in completed verified exports.</p>')
    for (protocol,metric,unit,direction),rows in sorted(groups.items()):
        out.append(f'<details open><summary>{escape(protocol)} · {escape(metric)} · {escape(unit)} ({escape(direction)})</summary><div class="scroll"><table><thead><tr><th>Run</th><th>Candidate</th><th>Value</th><th>Uncertainty</th><th>Evidence</th></tr></thead><tbody>')
        for data,row in rows:
            key=data['index']['run_key'];u=row.get('uncertainty');root=data['root'];evidence=(root/row['evidence']).resolve()
            if not evidence.is_relative_to(root) or not evidence.is_file():raise ValueError('unsafe metric evidence')
            uncertainty=f"{u['confidence']:.0%} [{u['lower']:.6g}, {u['upper']:.6g}], n={u['n']} {u['unit_of_analysis']}; {u['method']}; {u['scope']}" if u else 'not reported'
            out.append(f'<tr data-protocol="{escape(protocol)}" data-search="{escape(key+" "+row["candidate"]+" "+metric+" "+protocol)}"><td>{escape(key)}</td><td>{escape(row["candidate"])}</td><td class="number">{row["value"]:.8g}</td><td>{escape(uncertainty)}</td><td><a href="{escape(evidence.as_uri())}">raw evidence</a></td></tr>')
        out.append('</tbody></table></div></details>')
    out.append('</section><script>'+SCRIPT+'</script></html>')
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    data=render([read(path) for path in a.results])
    with a.out.open('x',encoding='utf-8') as handle:handle.write(data)
