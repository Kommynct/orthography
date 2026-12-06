"""Comparable evidence, never a single scalar fitness or release gate."""
import json
import math
from pathlib import Path

# These are explicitly the historical aligned Phase85/89/108 audit protocol,
# not a new perceptual benchmark. New protocols must use different identifiers.
PROTOCOL = 'phase109-independent-aligned-v1'
FIELDS = {
    'aligned_optical_min': ('margin', 'higher'),
    'dominant_component_errors': ('cases', 'lower'),
    'native_components': ('count', 'diagnostic'),
    'native_holes': ('count', 'diagnostic'),
    'exact_collision_regressions': ('cases', 'higher'),
    'native_export_topology_mismatches': ('count', 'lower'),
}


def validate(row):
    required = {'candidate','metric','value','unit','direction','protocol','evidence'}
    if not isinstance(row,dict) or set(row)!=required:raise ValueError('invalid metric fields')
    if any(not isinstance(row[k],str) or not row[k] or len(row[k])>512 for k in required-{'value'}):raise ValueError('invalid metric text')
    if type(row['value']) not in (int,float) or not math.isfinite(row['value']):raise ValueError('invalid metric value')
    if row['direction'] not in ('higher','lower','diagnostic'):raise ValueError('invalid metric direction')
    return row


def historical(path, relative):
    m=json.loads(path.read_text())
    if 'independent historical optical and shape audit' not in m.get('scope','') or m.get('release_qualified') is not False: return []
    values = {'aligned_optical_min':m['optical']['2.5']['min'],'dominant_component_errors':m['shape']['dominant']['wrong']}
    values.update({k:m[k] for k in FIELDS if k in m})
    return [validate(dict(candidate=relative.rsplit('/',1)[0],metric=k,value=v,unit=FIELDS[k][0],direction=FIELDS[k][1],protocol=PROTOCOL,evidence=relative)) for k,v in values.items()]


def collect_metrics(root):
    rows=[]
    for path in sorted(root.rglob('independent.json')):
        rows.extend(historical(path,path.relative_to(root).as_posix()))
    for path in sorted(root.rglob('metrics.json')):
        if path == root/'metrics.json':continue
        data=json.loads(path.read_text())
        if not isinstance(data,list):raise ValueError('metrics.json must be a list')
        for row in data:
            row=validate(row)
            evidence=(path.parent/row['evidence']).resolve()
            if not evidence.is_relative_to(root.resolve()) or not evidence.is_file():raise ValueError('metric evidence missing or outside results')
            rows.append(dict(row,evidence=evidence.relative_to(root.resolve()).as_posix(),candidate=f'{path.parent.relative_to(root).as_posix()}/{row["candidate"]}'))
    keys=[(r['candidate'],r['metric'],r['protocol'],r['unit']) for r in rows]
    if len(set(keys))!=len(keys):raise ValueError('duplicate metric measurement')
    return rows


def comparable(rows):
    groups={}
    for r in rows:
        validate(r)
        key=(r['protocol'],r['metric'],r['unit'],r['direction'])
        groups.setdefault(key,[]).append(r)
    return groups


def markdown(rows):
    def escape(x):return str(x).replace('|','\\|').replace('\n',' ')
    if not rows:return ['No standardized metric records; inspect the raw evidence.']
    lines=['| Candidate | Metric | Value | Unit | Protocol |','|---|---|---:|---|---|']
    for key,group in sorted(comparable(rows).items()):
        for r in group:lines.append('| '+' | '.join(map(escape,(r['candidate'],r['metric'],f'{r["value"]:.8g}',r['unit'],r['protocol'])))+' |')
    return lines
