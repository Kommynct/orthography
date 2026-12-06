"""Transient inspection of pinned human discrimination sources; no participant rows retained."""
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

SOURCES={
    'huang':('https://osf.io/download/435yk/',155866,'4b7e87a80034444c0ba3b32251906adf27b06a9cc693bc00a9fd09b88078859b'),
    'baker':('https://osf.io/download/npa3g/',15092,'34c47ec8ab9885a96fe4e49a2d65446dd76ee60a6e415abcb76e92bb48eb5fd4')
}
UA={'User-Agent':'orthography-research/1.0'}
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
SAFE_HEADERS={'shape','shape1','shape2','condition','stimulus','response','correct','accuracy','target','distractor','trialtype','trial_type','answer','same','different','hit','fa','pair','position','orientation','block','type','task'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def get(url,limit,expected=None):
    with urlopen(Request(url,headers=UA),timeout=12) as r:
        b=r.read(limit+1)
    if len(b)>limit or (expected is not None and (len(b)!=limit or sha(b)!=expected)):
        raise ValueError('response size/digest mismatch')
    return b


def source(key):
    url,n,d=SOURCES[key]
    return zipfile.ZipFile(io.BytesIO(get(url,n,d)))


def numeric(s):
    try:
        x=float(s)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):
        return None


def huang():
    with source('huang') as z:
        prefix='public data and analysis/'
        member=prefix+'raw_data.csv'
        if z.getinfo(member).file_size!=438078:raise ValueError('raw size')
        raw=z.read(member).decode('utf-8-sig')
        reader=csv.reader(io.StringIO(raw))
        rows=list(reader)
        if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows):raise ValueError('ragged or empty CSV')
        # Determine numeric first row without assuming a header.
        header=not all(numeric(v) is not None for v in rows[0])
        names=rows[0] if header else [f'col_{i+1}' for i in range(len(rows[0]))]
        data=rows[1:] if header else rows
        cols=[]
        for i,name in enumerate(names):
            vals=[r[i] for r in data];nums=[numeric(v) for v in vals if v.strip()!='']
            counts=collections.Counter(vals)
            col={'index_1based':i+1,'name':name,'missing':sum(not v.strip() for v in vals),'unique':len(counts),'numeric_nonempty':sum(v is not None for v in nums)}
            # Never retain the unique levels/range of unknown participant columns.
            if name.strip().lower() in SAFE_HEADERS and len(counts)<=32:
                col['level_counts']={v:n for v,n in counts.items() if numeric(v) is not None or re.fullmatch(r'[A-Za-z_ -]{1,20}',v)}
            cols.append(col)
        scripts={}
        for name in ('extractdata.m','main_analysis.m','calculate_fitting_index.m','leave_one_out.m','out_of_sample.m'):
            b=z.read(prefix+name)
            code=b.decode('utf-8',errors='replace')
            # Limited source review for schema and formula, never execute downloaded MATLAB.
            hits=[(i+1,line.strip()) for i,line in enumerate(code.splitlines()) if line.strip() and not line.lstrip().startswith('%') and re.search(r'csv|readmatrix|xlsread|load|raw|norminv|dprime|d_prime|hit|false|correct|subject|participant|response|data\(|mean\(|sqrt\(|corrcoef|log\(|reshape|unique|sum\(',line,re.I)]
            scripts[name]={'sha256':sha(b),'line_count':len(code.splitlines()),'relevant_lines':hits[:30]}
        return {'rows':len(data),'header':header,'columns':cols,'members':z.namelist(),'source_review':scripts,'raw_retained':False}


def baker():
    with source('baker') as z:
        root=ET.fromstring(z.read('xl/workbook.xml'))
        names=[s.attrib['name'] for s in root.findall('m:sheets/m:sheet',NS)]
        stringroot=ET.fromstring(z.read('xl/sharedStrings.xml'))
        strings=[''.join(t.text or '' for t in si.findall('.//m:t',NS)) for si in stringroot]
        out=[]
        for i,name in enumerate(names,1):
            p=f'xl/worksheets/sheet{i}.xml'
            root=ET.fromstring(z.read(p))
            cells=root.findall('.//m:sheetData/m:row/m:c',NS)
            labels=[]
            for c in cells:
                v=c.find('m:v',NS)
                if c.attrib.get('t')=='s' and v is not None and re.match(r'^[A-Z]+[1-4]$',c.attrib.get('r','')):
                    label=strings[int(v.text)]
                    if re.fullmatch(r'[A-Za-z0-9 ()/_+.-]{1,80}',label) and not re.search(r'(subject|participant|name|email|id\b)',label,re.I):
                        labels.append((c.attrib['r'],label))
            out.append({'name':name,'dimension':root.find('m:dimension',NS).attrib.get('ref'),'numeric_cells':sum(c.attrib.get('t','n')=='n' and c.find('m:v',NS) is not None for c in cells),'top_labels':labels})
        return {'sheets':out,'members':z.namelist(),'raw_retained':False}


def kim():
    def j(u):return json.loads(get(u,1024**2))
    n=j('https://api.osf.io/v2/nodes/ewp68/')['data']
    a=n['attributes'];lic=n['relationships'].get('license',{}).get('data')
    out={'title':a.get('title'),'license':lic,'node_license':a.get('node_license'),'files':[],'truncated':False}
    u='https://api.osf.io/v2/nodes/ewp68/files/osfstorage/'
    for _ in range(3):
        if not u:break
        if not u.startswith('https://api.osf.io/'):raise ValueError('unexpected OSF pagination host')
        q=j(u)
        out['files'].extend({'name':v['attributes']['name'],'kind':v['attributes']['kind'],'size':v['attributes'].get('size'),'id':v['id']} for v in q['data'])
        u=q['links'].get('next')
    out['truncated']=bool(u)
    return out


def main():
    out=Path('.ci-output');out.mkdir(exist_ok=True)
    report={}
    for key,f in (('huang',huang),('baker',baker),('kim',kim)):
        try:report[key]={'status':'inspected',**f()}
        except Exception as e:report[key]={'status':'failed','error':f'{type(e).__name__}: {e}'}
        (out/'empirical-inspection.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print(key,report[key]['status'],flush=True)
    if all(v['status']=='failed' for v in report.values()):raise SystemExit(1)


if __name__=='__main__':main()
