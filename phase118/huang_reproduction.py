"""Reproduce pinned Huang discrimination extraction, no raw participant rows retained."""
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
import re
from statistics import NormalDist, correlation, mean
import xml.etree.ElementTree as ET
import zipfile
from empirical_inspection import get, source, sha, NS

N=14
P=200
PREFIX='public data and analysis/'
EXTRACT_SHA='00ec7e8f9b25a65e1bb9c855c18d36a4aaa51ae818afc5d939d62a4fe7a3fa93'
PAIRS=[(i,j) for i in range(N) for j in range(i+1,N)]


def matrix(a):
    n=len(a)
    if n==0:raise ValueError('empty participant sample')
    accuracy=[[sum(x[i][j] for x in a)/(4*n) for j in range(N)] for i in range(N)]
    # Directional d-prime formula in extractdata.m. Diagonal never enters.
    d=[[0.]*N for _ in range(N)]
    for i,j in PAIRS:
        for u,v in ((i,j),(j,i)):
            if not 0<accuracy[u][v]<1:raise ValueError('nonfinite off-diagonal inverse normal')
            d[u][v]=2*NormalDist().inv_cdf(accuracy[u][v])
    sym=[[.5*(d[i][j]+d[j][i]) for j in range(N)] for i in range(N)]
    return accuracy,d,sym


def vector(d):return [d[i][j] for i,j in PAIRS]


def nearest(d,i):
    other=[j for j in range(N) if j!=i]
    v=min(d[i][j] for j in other)
    return [j for j in other if abs(d[i][j]-v)<=1e-12]


def order_agreement(a,b):
    n=0;ag=0.
    for i in range(N):
        r=[j for j in range(N) if i!=j]
        for k,j in enumerate(r):
            for l in r[k+1:]:
                x=a[i][j]-a[i][l];y=b[i][j]-b[i][l]
                if abs(x)<=1e-12 or abs(y)<=1e-12:ag+=.5
                elif x*y>0:ag+=1.
                n+=1
    return ag/n


def nearest_agreement(a,b):
    return mean(len(set(nearest(a,i))&set(nearest(b,i)))/(len(nearest(a,i))*len(nearest(b,i))) for i in range(N))


def table_scan(raw,d):
    # Find numeric 14x14 matrices in original workbook; do not assume its layout.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        book=ET.fromstring(z.read('xl/workbook.xml'))
        names=[s.attrib['name'] for s in book.findall('m:sheets/m:sheet',NS)]
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        rel={v.attrib['Id']:v.attrib['Target'] for v in rels}
        results=[]
        for sheet,name in zip(book.findall('m:sheets/m:sheet',NS),names):
            path=rel[sheet.attrib['{'+NS['r']+'}id']]
            path=path.lstrip('/') if path.startswith('/') else 'xl/'+path
            root=ET.fromstring(z.read(path));cells={}
            for c in root.findall('.//m:sheetData/m:row/m:c',NS):
                v=c.find('m:v',NS)
                if v is None or c.attrib.get('t','n')!='n':continue
                m=re.fullmatch(r'([A-Z]+)(\d+)',c.attrib['r'])
                if not m:continue
                col=0
                for x in m[1]:col=col*26+ord(x)-64
                try:y=float(v.text)
                except ValueError:continue
                if math.isfinite(y):cells[(int(m[2]),col)]=y
            count=0;best=None;matches=[]
            for r,c in sorted(cells):
                if any((r+i,c+j) not in cells for i,j in PAIRS):continue
                x=[cells[r+i,c+j] for i,j in PAIRS]
                # Only check unordered upper triangle. Identify exact match
                # separately from arbitrary similarity to a different table.
                err=max(abs(v-w) for v,w in zip(x,vector(d)))
                count+=1
                if best is None or err<best['max_abs_error']:
                    best={'row':r,'column':c,'max_abs_error':err}
                if err<=1e-8:matches.append({'row':r,'column':c,'max_abs_error':err})
            results.append({'sheet':name,'scanned_upper_triangles':count,'best':best,'matches':matches})
        return results


def huang():
    with source('huang') as z:
        raw=z.read(PREFIX+'extractdata.m')
        if sha(raw)!=EXTRACT_SHA:raise ValueError('source changed')
        code=raw.decode('utf-8',errors='replace')
        statements=[(i+1,l.strip()) for i,l in enumerate(code.splitlines()) if 12<=i+1<=49 and l.strip() and not l.lstrip().startswith('%')]
        required=('raw_data=reshape(raw_data.correct_num/4,14,14,200);','participant_accuracy=squeeze(sum(sum(raw_data)))/13/14;','excluded_participant=sum(participant_accuracy<0.6);','if participant_accuracy(count1)>0.6','accuracy_matrix=accuracy_matrix/(200-excluded_participant);','dprime_directional = 2*norminv(accuracy_matrix\');','dprime_final = (dprime_directional+dprime_directional\')/2;','dprime_final(x,y)=0;')
        if not all(x in code for x in required):raise ValueError('unreviewed author formula')
        reader=csv.DictReader(io.StringIO(z.read(PREFIX+'raw_data.csv').decode('utf-8-sig')))
        if reader.fieldnames!=['participant_ID','background','target','correct_num']:raise ValueError('header changed')
        keyed={};sequence=[]
        for r in reader:
            pid=r['participant_ID'];b=int(r['background'])-1;t=int(r['target'])-1;y=int(r['correct_num'])
            if not (0<=b<N and 0<=t<N and 0<=y<=4):raise ValueError('invalid condition')
            k=(t,b)
            a=keyed.setdefault(pid,{})
            if k in a:raise ValueError('duplicate condition')
            a[k]=y;sequence.append((pid,t,b,y))
        if len(keyed)!=P or len(sequence)!=P*N*N or any(len(v)!=N*N for v in keyed.values()):raise ValueError('incomplete participants')
        ids=list(keyed);data=[[[keyed[pid][i,j] for j in range(N)] for i in range(N)] for pid in ids]
        # Verify the orientation of the actual source's MATLAB column-major reshape.
        target_row_match=all(pid==ids[k//(N*N)] and t==(k//N)%N and b==k%N for k,(pid,t,b,y) in enumerate(sequence))
        background_row_match=all(pid==ids[k//(N*N)] and b==(k//N)%N and t==k%N for k,(pid,t,b,y) in enumerate(sequence))
        if target_row_match==background_row_match:raise ValueError('unverified reshape ordering')
        if any(a[i][i]!=0 for a in data for i in range(N)):raise ValueError('nonzero diagonal')
        ncorrect=[sum(sum(r) for r in a) for a in data]
        # Use exact integer comparisons to the author's 0.6 threshold.
        include=[a for a,n in zip(data,ncorrect) if 5*n>3*4*N*(N-1)]
        ties=sum(5*n==3*4*N*(N-1) for n in ncorrect)
        excluded=sum(5*n<3*4*N*(N-1) for n in ncorrect)
        if ties or len(include)+excluded!=P:raise ValueError('author threshold equality needs review')
        accuracy,d,sym=matrix(include)
        # The author's source may transpose relative to target/background,
        # but symmetric unordered values must agree.
        reshape=[[[sequence[k*N*N+i*N+j][3] for j in range(N)] for i in range(N)] for k in range(P)]
        rinclude=[a for a,n in zip(reshape,ncorrect) if 5*n>3*4*N*(N-1)]
        _,rd,rs=matrix(rinclude)
        parity=max(abs(rs[i][j]-sym[i][j]) for i,j in PAIRS)
        if parity>1e-12:raise ValueError('reshape parity')
        splits=[];rng=random.Random(118011)
        for k in range(128):
            order=list(range(len(include)));rng.shuffle(order);n=len(order)//2
            try:
                aa,_,a=matrix([include[i] for i in order[:n]])
                bb,_,b=matrix([include[i] for i in order[n:]])
                splits.append({'split':k,'pearson':correlation(vector(a),vector(b)),'nearest_fraction':nearest_agreement(a,b),'anchored_order_agreement':order_agreement(a,b),'accuracy_pearson':correlation(vector(aa),vector(bb))})
            except ValueError as e:splits.append({'split':k,'failure':str(e)})
        good=[x for x in splits if 'failure' not in x]
        stats={}
        for k in ('pearson','nearest_fraction','anchored_order_agreement','accuracy_pearson'):
            v=sorted(x[k] for x in good)
            stats[k]={'mean':mean(v),'min':v[0],'max':v[-1],'q05':v[int(.05*(len(v)-1))],'q95':v[int(.95*(len(v)-1))]} if v else None
        return {'source_sha256':sha(raw),'source_formula_review':statements,'participants':P,'included':len(include),'excluded':excluded,'threshold_ties':ties,'rows':len(sequence),'diagonal_zero':True,'matlab_reshape_order':'target-slow/background-fast' if target_row_match else 'background-slow/target-fast','symmetric_reshape_max_error':parity,'directional_accuracy':accuracy,'directional_dprime':d,'symmetric_dprime':sym,'nearest_rivals_1based':[[j+1 for j in nearest(sym,i)] for i in range(N)],'asymmetry_mean_abs':mean(abs(d[i][j]-d[j][i]) for i,j in PAIRS),'asymmetry_max_abs':max(abs(d[i][j]-d[j][i]) for i,j in PAIRS),'splits':splits,'split_summary':stats,'workbook':table_scan(z.read(PREFIX+'results of analysis.xlsx'),sym),'raw_retained':False}


def kim():
    def j(url):
        if not url.startswith('https://api.osf.io/'):raise ValueError('unexpected OSF API host')
        return json.loads(get(url,1024**2))
    id='674b163c9653311e81ccfef3'
    f=j('https://api.osf.io/v2/files/'+id+'/')['data']
    if f['attributes']['name']!='6. License.txt' or f['attributes']['size']!=12838:raise ValueError('license metadata changed')
    b=get(f['links']['download'],12838)
    if len(b)!=12838:raise ValueError('license length')
    s=b.decode('utf-8-sig',errors='replace')
    findings=[l.strip()[:240] for l in s.splitlines() if re.search(r'creative commons|CC BY|public license|attribution|noncommercial|copyright|general public license|SPDX',l,re.I)][:15]
    dirs=[]
    for name,id in [('processed','6677fd0253d5b9032bf657d4'),('figures','6677fd0c6ef99d034f2d7a13'),('results','6677fd12993d15037c049766')]:
        f=j('https://api.osf.io/v2/files/'+id+'/')['data']
        link=f['relationships']['files']['links']['related']
        if isinstance(link,dict):link=link['href']
        out=[]
        for _ in range(2):
            if not link:break
            q=j(link)
            out.extend({'name':x['attributes']['name'],'kind':x['attributes']['kind'],'size':x['attributes'].get('size'),'id':x['id']} for x in q['data'])
            link=q['links'].get('next')
        dirs.append({'directory':name,'files':out,'truncated':bool(link)})
    return {'license_sha256':sha(b),'license_header':s[:350],'license_indicators':findings,'directories':dirs,'raw_retained':False}


def main():
    out=Path('.ci-output');out.mkdir(exist_ok=True);report={}
    for key,fn in (('huang',huang),('kim',kim)):
        try:report[key]={'status':'computed',**fn()}
        except Exception as e:report[key]={'status':'failed','error':f'{type(e).__name__}: {e}'}
        (out/'huang-reproduction.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print(key,report[key]['status'],flush=True)
    if report['huang']['status']!='computed':raise SystemExit(1)


if __name__=='__main__':main()
