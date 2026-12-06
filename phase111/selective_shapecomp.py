"""Acquire minimal original ShapeComp reference files by verified ZIP member."""
import hashlib
import json
from pathlib import Path
import zipfile
from urllib.request import Request, urlopen
from observer_acquisition import RemoteZip, SOURCES

# Exact sizes/CRCs from verified run 47706120584-1.
MODEL = {
    'ShapeComp Readme.rtf': (3741, '568e5102'),
    'loadShapeComp.m': (700, 'e1306168'),
    'demo2b_ShapeImage2ShapeComp.m': (1712, 'f331f259'),
    'ShapeComp_src/getShapeComp22netimagekeras.m': (1131, '20c32e7d'),
    'ShapeComp_src/image2shape.m': (1784, '3a787029'),
    'net/keras/im2sc22d.json': (3602, '7563f245'),
    'net/keras/im2sc22d.h5': (2811864, 'fb33ea48'),
}
DATA = {
    'README.txt': (1678, 'ab052b6a'),
    'Figure 5 and 11A/Figure5B_rating_expt.m': (1187, '02217e81'),
    'Figure 5 and 11A/view_rating_expt_stim_and_resp.m': (1480, '0ad3ff97'),
    'Figure 5 and 11A/rating_expt/results/ShapeSimRatings.mat': (9651, 'f48c2d31'),
    'Figure 5 and 11A/rating_expt/stim/Fig5B_shapeStim4RatingExpt.mat': (1766943, '4fda227b'),
    'Figure 8/Figure8.m': (1054, '5f709e34'),
    'Figure 8/data/Figure8NetComparison.mat': (4008874, 'aef2cdf9'),
}
OSF = {
    'huang': ('khgdt', '5e0a8806fbb1ef004cd7e2bb', 155866),
    'baker': ('afh7q', '60f838204d94910116231265', 15092),
}


def fetch_json(url):
    with urlopen(Request(url, headers={'Accept':'application/json','User-Agent':'orthography-research/1.0'}), timeout=8) as r:
        data = r.read(1024**2+1)
    if len(data)>1024**2:
        raise ValueError('JSON response too large')
    return json.loads(data)


def acquire_zip(key, prefix, wanted, output, licensed):
    info = {'url':SOURCES[key], 'members':{}, 'license':licensed}
    remote = RemoteZip(SOURCES[key])
    with zipfile.ZipFile(remote) as z:
        for name,(size,crc) in wanted.items():
            path = prefix+'/'+name
            entry = z.getinfo(path)
            if (entry.file_size, f'{entry.CRC:08x}') != (size,crc):
                raise ValueError('upstream member changed: '+path)
            raw = z.read(entry)
            row = {'path':path,'size':len(raw),'crc32':crc,'sha256':hashlib.sha256(raw).hexdigest()}
            if licensed:
                destination=output/key/name
                destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_bytes(raw)
                row['retained']=destination.relative_to(output).as_posix()
            elif name.endswith('.h5'):
                row['retained']=False
            elif name.endswith('.json'):
                row['architecture']=json.loads(raw)
            else:
                # Small original source excerpts for private code/terms review, never execute.
                row['source_review']=raw.decode('utf-8',errors='replace')
            info['members'][name]=row
    info.update(total_archive_bytes=remote.total,range_bytes=remote.bytes,range_requests=remote.requests)
    return info


def acquire_osf(key,node,file_id,expected,output):
    n=fetch_json(f'https://api.osf.io/v2/nodes/{node}/')['data']
    f=fetch_json(f'https://api.osf.io/v2/files/{file_id}/')['data']
    lic=n['relationships'].get('license',{}).get('data')
    if lic is None:
        link=n['relationships'].get('license',{}).get('links',{}).get('related')
        if isinstance(link,dict):link=link.get('href')
        if isinstance(link,str) and link.startswith('https://api.osf.io/'):
            lic=fetch_json(link).get('data')
    name=f['attributes']['name']
    link=f['links']['download']
    if f['attributes']['size']!=expected or not isinstance(link,str) or not link.startswith('https://'):
        raise ValueError('OSF file identity changed')
    with urlopen(Request(link,headers={'User-Agent':'orthography-research/1.0'}),timeout=8) as r:
        raw=r.read(expected+1)
    if len(raw)!=expected:raise ValueError('OSF size mismatch')
    row={'name':name,'file_id':file_id,'node':node,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'license_metadata':lic,'node_license':n['attributes'].get('node_license'),'download_url':link}
    if name.endswith(('.xlsx','.zip')):
        import io
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            row['members']=[{'name':x.filename,'size':x.file_size,'crc32':f'{x.CRC:08x}'} for x in z.infolist()]
    # Author's public study files are used for research; raw copies only if terms verified.
    label=(lic or {}).get('attributes',{}).get('name','').lower() if isinstance(lic,dict) else ''
    if label.startswith(('cc0','cc-by','creative commons attribution','mit license')):
        destination=output/key/Path(name).name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(raw)
        row['retained']=destination.relative_to(output).as_posix()
    else:
        row['retained']=False
    return row


def main():
    output=Path('.ci-output')
    output.mkdir(exist_ok=True)
    report={}
    sources=[
        ('shapecomp-2021',lambda:acquire_zip('shapecomp-2021','shapeComp_31_05_2021',MODEL,output,None)),
        ('shapecomp-data-v2',lambda:acquire_zip('shapecomp-data-v2','shapecomp datashare',DATA,output,'CC BY 4.0; https://doi.org/10.5281/zenodo.4892335')),
        *((k,lambda k=k,v=v:acquire_osf(k,*v,output)) for k,v in OSF.items()),
    ]
    for key,task in sources:
        try:report[key]={'status':'acquired',**task()}
        except (OSError,ValueError,KeyError,RuntimeError,zipfile.BadZipFile,TypeError) as e:
            report[key]={'status':'unavailable','error':f'{type(e).__name__}: {e}'}
        (output/'selective-acquisition.json').write_text(json.dumps(report,indent=2)+'\n')
        print(key,report[key]['status'],flush=True)


if __name__=='__main__':
    main()
