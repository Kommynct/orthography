"""Bounded inventory of upstream observer/data archives; no external code execution."""
import io
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
import zipfile

MIB = 1024**2
SOURCES = {
    'shapecomp-2021': 'https://www.dropbox.com/scl/fi/gdqt4i1ugsj0qs8i1gzix/shapeComp_31_05_2021.zip?rlkey=239gmqds2kjgaynoe0ibbw8ew&dl=1',
    'shapecomp-data-v2': 'https://zenodo.org/records/4892335/files/shapecomp%20datashare.zip?download=1',
}
OSF = {'huang': 'khgdt', 'baker': 'afh7q'}


class RemoteZip(io.RawIOBase):
    def __init__(self, url, opener=urlopen):
        self.url, self.opener = url, opener
        self.deadline = time.monotonic() + 40
        self.bytes = self.requests = self.pos = 0
        self.total = self.validator = None
        self.headers = {}
        self.fetch(0, 0)

    def fetch(self, start, end):
        count = end - start + 1
        remaining = self.deadline - time.monotonic()
        if remaining <= 0 or self.bytes + count > 12*MIB or self.requests >= 40:
            raise ValueError('range budget exhausted')
        headers = {'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity', 'User-Agent': 'orthography-research/1.0'}
        if self.validator:
            headers['If-Range'] = self.validator
        self.requests += 1
        with self.opener(Request(self.url, headers=headers), timeout=min(8, remaining)) as response:
            match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
            if response.status != 206 or not match:
                raise ValueError(f'expected HTTP 206 with Content-Range, received {response.status}')
            a, b, total = map(int, match.groups())
            validator = response.headers.get('ETag') or response.headers.get('Last-Modified')
            if (a,b) != (start,end) or b >= total or self.total not in (None,total) or (self.total is not None and self.validator != validator):
                raise ValueError('range or source identity mismatch')
            self.total = total
            self.validator = validator
            self.headers = {k: response.headers.get(k) for k in ('ETag','Last-Modified','Accept-Ranges','Content-Type')}
            self.bytes += count
            data = response.read(count+1)
            if len(data) != count:
                raise ValueError('range response length mismatch')
            return data

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0,self.pos,self.total)[whence] + offset
        if self.pos < 0:
            raise OSError('negative position')
        return self.pos

    def read(self, size=-1):
        available = max(0,self.total-self.pos)
        n = available if size < 0 else min(available,size)
        if n == 0:
            return b''
        data = self.fetch(self.pos,self.pos+n-1)
        self.pos += n
        return data


def inventory(url, opener=urlopen):
    out = {'url':url}
    remote = None
    try:
        remote = RemoteZip(url,opener)
        with zipfile.ZipFile(remote) as archive:
            out['members'] = [{'name':f.filename,'size':f.file_size,'compressed':f.compress_size,'crc32':f'{f.CRC:08x}'} for f in archive.infolist()]
        out['status'] = 'listed'
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as error:
        out.update(status='unavailable',error=f'{type(error).__name__}: {error}')
    if remote is not None:
        out.update(size=remote.total, bytes_requested=remote.bytes, requests=remote.requests, headers=remote.headers)
    return out


def osf_list(node):
    url = f'https://api.osf.io/v2/nodes/{node}/files/osfstorage/'
    out = {'url':url}
    try:
        with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'orthography-research/1.0'}),timeout=8) as response:
            raw = response.read(MIB+1)
        if len(raw)>MIB:
            raise ValueError('OSF response exceeds cap')
        body=json.loads(raw)
        out.update(status='listed',next=body['links'].get('next'),members=[{'name':f['attributes']['name'],'kind':f['attributes']['kind'],'size':f['attributes'].get('size'),'id':f['id']} for f in body['data']])
    except (OSError,ValueError,KeyError,TypeError) as error:
        out.update(status='unavailable',error=f'{type(error).__name__}: {error}')
    return out


def selftest():
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('model.h5',b'fake model bytes')
        z.writestr('data/a.txt',b'fixture')
    data=buffer.getvalue()
    class Response(io.BytesIO):
        status=206
    def opener(request,timeout):
        start,end=map(int,request.get_header('Range')[6:].split('-'))
        res=Response(data[start:end+1])
        res.headers={'Content-Range':f'bytes {start}-{end}/{len(data)}','ETag':'"fixture"'}
        return res
    out=inventory('https://example.invalid',opener)
    assert out['status']=='listed',out
    assert [(x['name'],x['size']) for x in out['members']]==[('model.h5',16),('data/a.txt',7)]
    def no_range(request,timeout):
        res=Response(data);res.status=200;res.headers={};return res
    assert inventory('https://example.invalid',no_range)['status']=='unavailable'


if __name__ == '__main__':
    import sys
    selftest()
    if sys.argv[1:]==['--selftest']:
        print('range inventory selftest passed')
    else:
        output=Path('.ci-output/observer-acquisition.json')
        output.parent.mkdir(parents=True,exist_ok=True)
        results={}
        for name,url in SOURCES.items():
            results[name]=inventory(url)
            output.write_text(json.dumps(results,indent=2)+'\n')
            print(name,results[name]['status'],len(results[name].get('members',[])),flush=True)
        for name,node in OSF.items():
            results[name]=osf_list(node)
            output.write_text(json.dumps(results,indent=2)+'\n')
            print(name,results[name]['status'],len(results[name].get('members',[])),flush=True)
