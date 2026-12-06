"""Generate exact observed wheel hash lock using only official index metadata, no wheel downloads."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote,urlsplit,urljoin,parse_qs
from urllib.request import urlopen
from run import ROOT


def fetch(url):
    with urlopen(url,timeout=20) as r:return r.read()


def checked_hash(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):
        raise ValueError('missing official wheel SHA256')
    return value


class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            href=dict(attrs).get('href')
            if href:self.links.append(href)


def generate():
    source=json.loads((ROOT/'ci/hosted_wheels.json').read_text())
    pins=dict(line.strip().split('==') for line in (ROOT/'ci/constraints.txt').read_text().splitlines() if line.strip() and not line.startswith('#'))
    if set(pins)!=set(source['pypi']):raise ValueError('wheel list and pinned closure differ')
    lines=['# Exact CPython 3.13 x86_64 Linux wheels; review before committing.']
    for name,version in sorted(pins.items()):
        meta=json.loads(fetch(f'https://pypi.org/pypi/{name}/{version}/json'))
        rows=[r for r in meta['urls'] if r['filename']==source['pypi'][name] and not r['yanked']]
        if meta['info']['version']!=version or len(rows)!=1:raise ValueError('observed wheel unavailable: '+name)
        lines.append(name+'=='+version+' --hash=sha256:'+checked_hash(rows[0]['digests']['sha256']))
    url='https://download.pytorch.org/whl/cpu/torch/'
    parser=Links();parser.feed(fetch(url).decode())
    rows=[urljoin(url,x) for x in parser.links if unquote(urlsplit(x).path.rsplit('/',1)[-1])==source['torch']]
    if len(rows)!=1:raise ValueError('observed CPU torch wheel unavailable or ambiguous')
    parsed=urlsplit(rows[0]);digest=checked_hash(parse_qs(parsed.fragment).get('sha256',[None])[0])
    if parsed.scheme!='https' or parsed.hostname not in ('download.pytorch.org','download-r2.pytorch.org'):raise ValueError('unexpected Torch download host')
    lines.append('torch @ '+parsed._replace(fragment='').geturl()+' --hash=sha256:'+digest)
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'ci/hosted.lock');a=p.parse_args()
    data=generate()
    with a.out.open('x') as f:f.write(data)
