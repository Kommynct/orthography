"""End-to-end synthetic integration; separate from research requests and acceptance."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import patch
import dashboard
import publish
import registry
import run
import shards
import transport

SHARD='fixture'
KEY='infra-transport'


def fixture(chunk):
    request,_,_,_=run.read_plan()
    request=dict(request,runtime='locked',experiments=[{'id':SHARD,'resume_capable':True,'steps':[]}])
    steps=[run.step('ci/fixture_task.py',30,['--chunk',str(chunk)],evidence='experiment')]
    return request,steps


def task(root,run_key,chunk,prior=None):
    req,steps=fixture(chunk)
    result=root/run_key/'results'
    status=run.run_shard(req,SHARD,steps,result,root/run_key/'scratch',run.git('rev-parse','HEAD'),run_key,prior)
    return result,status,req,steps


def probe(out,synthetic=False):
    source=run.check_source()
    with tempfile.TemporaryDirectory(prefix='orthography-integration-') as temp:
        root=Path(temp)
        first,status,_,_=task(root,'chunk-one',4)
        assert status!=0
        first_manifest=json.loads((first/SHARD/'manifest.json').read_text())
        assert first_manifest['status']=='checkpointed' and first_manifest['steps'][0]['checkpoint_step']==4
        second,status,_,_=task(root,'chunk-two',4,first)
        assert status!=0
        second_manifest=json.loads((second/SHARD/'manifest.json').read_text())
        assert second_manifest['status']=='checkpointed' and second_manifest['steps'][0]['checkpoint_step']==8
        final,status,request,steps=task(root,KEY,4,second)
        assert status==0
        full,status,_,_=task(root,'uninterrupted',10)
        assert status==0
        assert (final/SHARD/'generated/final.json').read_bytes()==(full/SHARD/'generated/final.json').read_bytes()
        manifest=shards.verify(final/SHARD,request,source,SHARD,steps,False,KEY)
        assert manifest['resumed_from']['step']==8 and manifest['resumed_from']['same_recorded_environment']
        if not synthetic:assert manifest['environment']['reference_packages_match']
        plan=(request,{}, {SHARD:steps},{})
        remote=root/'remote.git'
        subprocess.run(['git','init','--bare','--quiet',str(remote)],check=True)
        stage=root/'publish'
        stage.mkdir()
        with patch.object(publish,'read_plan',return_value=plan),patch.object(registry,'read_plan',return_value=plan):
            index=publish.collect(final,KEY,source,stage/'results')
            assert index['status']=='completed-unqualified' and index['fresh_shards']==[SHARD]
            publish.publish(stage,KEY,str(remote))
            match=registry.find_complete(str(remote),source)
            assert match and match['run_key']==KEY
            exported=registry.export(match,str(remote),root/'export')
            report=dashboard.render([dashboard.read(exported)])
            assert 'infra-transport' in report
        out.mkdir(parents=True,exist_ok=False)
        shutil.copytree(final/SHARD,out/SHARD)
        print('Verified synthetic checkpoint/restart parity, publish/export/reuse, dashboard; no science claims')
        if not synthetic:print('Verified actual installed reference package versions')


def downloaded(root):
    request,steps=fixture(4)
    transport.normalize(root,KEY,{SHARD})
    m=shards.verify(root/SHARD,request,run.git('rev-parse','HEAD'),SHARD,steps,False,KEY)
    if m['status']!='completed-unqualified':raise ValueError('downloaded fixture incomplete')
    print('Verified actual Actions artifact roundtrip and original manifest inventory')


if __name__=='__main__':
    p=argparse.ArgumentParser();group=p.add_mutually_exclusive_group(required=True);group.add_argument('--out',type=Path);group.add_argument('--downloaded',type=Path);p.add_argument('--synthetic-environment',action='store_true');a=p.parse_args()
    if a.out and a.synthetic_environment:
        with patch.object(run,'environment',return_value={'scope':'test-only synthetic environment','installed_distributions':[('fixture','1')],'reference_packages_match':None}):probe(a.out.resolve(),True)
    elif a.out:probe(a.out.resolve())
    else:downloaded(a.downloaded.resolve())
