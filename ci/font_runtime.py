"""Exact reference font setup, from reviewed Debian packages; no fonts stored in Git."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from run import ROOT, sha

PACKAGES=(
 ('fonts-dejavu','fonts-dejavu-mono_2.37-8_all.deb','3003e98a5debfdeadc7040a7f715fe9fe6fb67f68deacf6049b54e30f07fc014',488808),
 ('fonts-liberation','fonts-liberation_2.1.5-3_all.deb','3d5c47480067b9615f6bf9b0eda6eefcab9d837af609827015445e8e759b5b8c',1475396),
 ('fonts-noto','fonts-noto-mono_20201225-2_all.deb','7636f002caeb4a4082f69e2d9b8eb89da6c50b9c67f55db84e68638049b06006',397580),
)


def observed(env):
    result={}
    reference=json.loads((ROOT/'environment.json').read_text())['fonts']
    for name in reference:
        family,file=subprocess.check_output(['fc-match','-f','%{family}\n%{file}',name],text=True,env=env).splitlines()
        result[name]={'family':family,'sha256':sha(Path(file))}
    return result


def install(directory):
    reference=json.loads((ROOT/'environment.json').read_text())['fonts']
    if observed(os.environ)==reference:return None
    directory=directory.resolve();directory.mkdir(parents=True,exist_ok=False)
    extracted=directory/'packages';extracted.mkdir()
    for package,filename,digest,size in PACKAGES:
        target=directory/filename
        url='https://deb.debian.org/debian/pool/main/f/'+package+'/'+filename
        with urlopen(url,timeout=30) as response:
            payload=response.read(size+1)
        if len(payload)!=size:raise ValueError('unexpected reference package size: '+filename)
        target.write_bytes(payload)
        if sha(target)!=digest:raise ValueError('reference package digest mismatch: '+filename)
        subprocess.run(['dpkg-deb','-x',str(target),str(extracted)],check=True)
        target.unlink()
    config=directory/'fonts.conf'
    doc=ET.Element('fontconfig')
    ET.SubElement(doc,'dir').text=str(extracted/'usr/share/fonts')
    ET.SubElement(doc,'cachedir').text=str(directory/'cache')
    ET.ElementTree(doc).write(config,encoding='utf-8',xml_declaration=True)
    env=dict(os.environ,FONTCONFIG_FILE=str(config))
    if observed(env)!=reference:raise ValueError('reference font identities differ after pinned extraction')
    return config


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    try:
        config=install(a.directory)
        if config and 'GITHUB_ENV' in os.environ:
            with open(os.environ['GITHUB_ENV'],'a') as out:out.write('FONTCONFIG_FILE='+str(config)+'\n')
        print('All three historical reference font hashes verified')
    except (ValueError,OSError,subprocess.CalledProcessError) as e:print(f'font runtime: {e}',file=sys.stderr);raise SystemExit(2)
