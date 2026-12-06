"""Fast, dependency-free tests of the execution and evidence transport contract."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import publish
import run
import checkpoint
import registry
import metrics
import transport
import cache
import lease
import science
import shards
import dashboard
import restore
import budget
import dispatch
import source_bundle
import connector_bridge
import runtime_parity
import history
import status
from test_witness_contract import WitnessContract


class Contract(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_plan(self):
        plan,_,_,info=run.read_plan()
        self.assertLessEqual(info['reserved_runner_minutes'],plan['max_runner_minutes'])
        if info['strategy']=='batch':
            self.assertLessEqual(info['batch_timeout_minutes'],info['matrix_compute_minutes'])
        self.assertGreater(info['reserved_compute_micros'],0)
        path=self.root/'request.json'
        malformed=[]
        for key,value in [('max_runner_minutes',1),('request_id','../../escape'),('suite','unknown'),('max_runner_minutes',True)]:
            malformed.append({**plan,key:value})
        for script in ['../ci/run.py','/tmp/task.py','ci/../ci/run.py','not-a-file.py']:
            malformed.append({**plan,'experiments':[{'id':'exp','steps':[{'script':script,'args':[],'timeout_seconds':1}]}]})
        malformed.append({**plan,'experiments':[{'id':'core','steps':[]}]})
        for row in malformed:
            path.write_text(json.dumps(row))
            with self.assertRaises(ValueError):run.read_plan(path)

    def test_explicit_dispatch(self):
        p=self.root/'request.json';marker=self.root/'marker.json'
        request={'request_id':'dev-fixture','suite':'development','runtime':'stdlib','max_runner_minutes':35,'experiments':[]}
        run.atomic_json(p,request)
        with self.assertRaises(ValueError):dispatch.verify(p,marker,'hosted')
        run.atomic_json(marker,dispatch.expected(p,'hosted'))
        self.assertEqual(dispatch.verify(p,marker,'hosted')['request_id'],'dev-fixture')
        run.atomic_json(marker,dispatch.expected(p,'hosted',True))
        self.assertTrue(dispatch.verify(p,marker,'hosted')['export_source'])
        run.atomic_json(marker,dispatch.expected(p,'hosted',True,True))
        self.assertTrue(dispatch.verify(p,marker,'hosted')['source_only'])
        with self.assertRaises(ValueError):dispatch.expected(p,'hosted',False,True)
        with self.assertRaises(ValueError):dispatch.expected(p,'local',True)
        with self.assertRaises(ValueError):dispatch.verify(p,marker,'local')
        run.atomic_json(p,{**request,'request_id':'new'})
        with self.assertRaises(ValueError):dispatch.verify(p,marker,'hosted')

    def test_idle_and_compact_status(self):
        request={'request_id':'idle','suite':'development','runtime':'stdlib','max_runner_minutes':20,'experiments':[]}
        path=self.root/'idle.json';run.atomic_json(path,request)
        _,_,_,plan=run.read_plan(path)
        with self.assertRaises(ValueError):run.require_active(request)
        with self.assertRaises(ValueError):dispatch.expected(path,'hosted')
        self.assertTrue(dispatch.expected(path,'hosted',True,True)['source_only'])
        state,_,hypotheses=science.load()
        result=status.summary(state,hypotheses,request,plan,'fixture')
        self.assertTrue(result['request']['idle'])
        self.assertNotIn('plan',result)
        self.assertNotIn('reserved_runner_minutes',result['request'])
        self.assertIn('plan',status.summary(state,hypotheses,request,plan,'fixture',True))

    def test_targeted_history(self):
        root=self.root
        for phase in (1,109):
            folder=root/f'phase{phase}';folder.mkdir()
            (folder/'REPORT.md').write_text('# Report\n\nOther text.\n\nGraph witness rejects duplicates.\n')
        found=history.search('graph witness',1,root)
        self.assertEqual(found[0]['path'],'phase109/REPORT.md')
        self.assertEqual(found[0]['lines'],[5,5])
        self.assertEqual(len(history.search('graph witness',6,root,'phase1')),1)
        self.assertEqual(history.index(root),['phase1/REPORT.md','phase109/REPORT.md'])
        with self.assertRaises(ValueError):history.search('graph',51,root)

    def test_portable_source_bundle(self):
        source=self.root/'source';subprocess.run(['git','init','--quiet','-b','main',str(source)],check=True)
        (source/'ci').mkdir();(source/'ci/experiment.json').write_text('{}\n')
        def git(*args):return run.git(*args,root=source)
        git('add','ci/experiment.json');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture')
        commit=git('rev-parse','HEAD');tree=git('rev-parse','HEAD^{tree}')
        info=source_bundle.export(self.root/'bundle',source,commit)
        self.assertEqual(info['source_tree'],tree)
        recovered=self.root/'restored'
        source_bundle.restore(self.root/'bundle',recovered,commit,tree)
        again=source_bundle.export(self.root/'bundle-again',recovered,commit)
        self.assertEqual((again['source_commit'],again['source_tree']),(commit,tree))
        self.assertEqual(run.git('rev-parse','HEAD',root=recovered),commit)
        with self.assertRaises(ValueError):source_bundle.restore(self.root/'bundle',self.root/'wrong','a'*40,tree)
        with (self.root/'bundle'/'orthography-source.bundle').open('ab') as handle:handle.write(b'tamper')
        with self.assertRaises(ValueError):source_bundle.restore(self.root/'bundle',self.root/'tamper',commit,tree)

    def test_connector_delta(self):
        import base64
        from datetime import datetime,timezone
        source=self.root/'source';subprocess.run(['git','init','--quiet','-b','main',str(source)],check=True)
        def git(*args):return run.git(*args,root=source)
        (source/'old.txt').write_bytes(b'old')
        git('add','old.txt')
        git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','base')
        parent=git('rev-parse','HEAD')
        (source/'old.txt').unlink();(source/'new.txt').write_bytes(b'new')
        git('add','-A');tree=git('write-tree')
        identity={'name':'Fixture','email':'fixture@example.invalid','date':'2026-12-06T12:00:00Z'}
        epoch=int(datetime.fromisoformat(identity['date'].replace('Z','+00:00')).timestamp())
        raw=f'tree {tree}\nparent {parent}\nauthor Fixture <fixture@example.invalid> {epoch} +0000\ncommitter Fixture <fixture@example.invalid> {epoch} +0000\n\nnew\n'.encode()
        commit=connector_bridge.object_sha('commit',raw)
        git('reset','--hard',parent)
        (source/'new.txt').unlink(missing_ok=True)
        packet={'schema':1,'commit':{'sha':commit,'tree':{'sha':tree},'parents':[{'sha':parent}],'author':identity,'committer':identity,'message':'new','verification':{'reason':'unsigned','signature':None,'payload':None}},'changes':[{'path':'old.txt','delete':True},{'path':'new.txt','mode':'100644','sha':connector_bridge.object_sha('blob',b'new'),'base64':base64.b64encode(b'new').decode()}]}
        broken=copy.deepcopy(packet);broken['changes'].pop()
        with self.assertRaises(ValueError):connector_bridge.apply_delta(broken,commit,tree,source)
        self.assertEqual(git('rev-parse','HEAD'),parent)
        connector_bridge.apply_delta(packet,commit,tree,source)
        self.assertEqual(git('rev-parse','HEAD'),commit)
        self.assertEqual((source/'new.txt').read_bytes(),b'new')
        self.assertFalse((source/'old.txt').exists())

    def test_execution_backend(self):
        for backend in lease.BACKENDS:
            with patch.dict('os.environ',{'ORTHOGRAPHY_EXECUTION_BACKEND':backend}):
                self.assertEqual(run.execution_backend(),backend)
        with patch.dict('os.environ',{'ORTHOGRAPHY_EXECUTION_BACKEND':'unknown'}):
            with self.assertRaises(ValueError):run.execution_backend()

    def test_development_runner_and_budget(self):
        from datetime import datetime,timezone
        req,_,_,_=run.read_plan()
        path=self.root/'development.json'
        request={'request_id':'dev-fixture','suite':'development','runtime':'stdlib','max_runner_minutes':35,'experiments':[]}
        path.write_text(json.dumps(request))
        _,reg,_,plan=run.read_plan(path)
        self.assertEqual(set(reg),{'development-core'})
        self.assertEqual(plan['batch_runner'],'ubuntu-slim')
        self.assertEqual(plan['strategy'],'batch')
        self.assertEqual(plan['reserved_compute_micros'],plan['reserved_runner_minutes']*2000)
        self.assertEqual(plan['reserved_artifact_bytes'],run.POLICY['max_result_bytes']+1024**2)
        self.assertFalse(run.environment('stdlib')['reference_packages_match'])
        for bad in ({**request,'runtime':'locked'},{**request,'suite':'full'},{**request,'stage':'synthesis','hypothesis':'H110-synthesis'}):
            path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):run.read_plan(path)
        month=datetime(2026,12,1,tzinfo=timezone.utc)
        job={'labels':['ubuntu-slim'],'started_at':'2026-12-01T00:00:00Z','completed_at':'2026-12-01T00:01:01Z','conclusion':'success'}
        self.assertEqual(budget.job_cost(job,month),4000)
        self.assertEqual(budget.job_cost({**job,'conclusion':'skipped'},month),0)
        self.assertEqual(budget.job_cost({**job,'labels':['self-hosted']},month),0)
        with self.assertRaises(ValueError):budget.job_cost({**job,'labels':['unknown']},month)
        self.assertTrue(budget.admission(8_900_000,100_000))
        self.assertFalse(budget.admission(8_900_000,100_001))

    def test_evidence(self):
        req,reg,exp,_=run.read_plan();name,steps=next(iter(reg.items()))
        folder=self.root/'incoming'/name;folder.mkdir(parents=True)
        for i,s in enumerate(steps):
            log=f'{i:02d}-{Path(s["script"]).stem}.log';(folder/log).write_text('test-only synthetic output\n')
        manifest={'schema':2,'source_commit':'test-sha','request_id':req['request_id'],'request_sha256':run.sha(run.ROOT/'ci/experiment.json'),'run_key':'test-run','shard':name,'release_qualified':False,'environment':{'test':True},'status':'assertions-completed','steps':[dict(s,status='pass',exit_code=0,log=f'{i:02d}-{Path(s["script"]).stem}.log') for i,s in enumerate(steps)],'files':run.inventory(folder)}
        def collect(m,tag):
            run.atomic_json(folder/'manifest.json',m)
            return publish.collect(folder.parent,'test-run','test-sha',self.root/tag)['shards'][name]['status']
        self.assertEqual(collect(manifest,'valid'),'assertions-completed')
        for key,value in [('source_commit','other'),('run_key','other'),('release_qualified',True),('steps',[]),('status','unknown'),('environment',None)]:
            self.assertEqual(collect({**manifest,key:value},'bad-'+key),'invalid')
        m=copy.deepcopy(manifest);m['steps'][0]['log']='nonexistent.log'
        self.assertEqual(collect(m,'missing-log'),'invalid')
        (folder/manifest['steps'][0]['log']).write_text('altered\n')
        self.assertEqual(collect(manifest,'tamper'),'invalid')

    def test_scientific_admission(self):
        # Synthetic states avoid coupling contract tests to the active scientific phase.
        root=self.root/'science';(root/'ci/protocols').mkdir(parents=True)
        protocol={'id':'acceptance-v1','gates':{'observer':{},'solver':{}},'stage_prerequisites':{'observer':[],'synthesis':['observer','solver']},'production_requires':['observer','solver']}
        state={'protocol':'acceptance-v1','qualification':'none','gates':{g:{'status':'blocked','reason':'test fixture','evidence':[]} for g in protocol['gates']}}
        hypotheses={'hypotheses':[{'id':'develop','stage':'observer','status':'ready'},{'id':'generate','stage':'synthesis','status':'ready'}]}
        for name,value in [('protocols/acceptance-v1.json',protocol),('research_state.json',state),('hypotheses.json',hypotheses)]:
            run.atomic_json(root/'ci'/name,value)
        base={'request_id':'fixture','suite':'observer','max_runner_minutes':120,'experiments':[{'id':'witness','steps':[]}]}
        science.validate_request({**base,'stage':'observer','hypothesis':'develop'},root)
        for stage,hypothesis in [('synthesis','generate'),('observer','generate'),('observer','missing')]:
            with self.assertRaises(ValueError):
                science.validate_request({**base,'stage':stage,'hypothesis':hypothesis},root)
        with self.assertRaises(ValueError):science.validate_request(base,root)
        science.load()

    def test_partial_recovery(self):
        req,reg,exp,_=run.read_plan()
        name,steps=next(iter(reg.items()));source=run.git('rev-parse','HEAD')
        old=self.root/'old';folder=old/name;folder.mkdir(parents=True)
        for i,s in enumerate(steps):
            (folder/f'{i:02d}-{Path(s["script"]).stem}.log').write_text('synthetic recovery fixture')
        manifest={'schema':2,'source_commit':source,'request_id':req['request_id'],'request_sha256':run.sha(run.ROOT/'ci/experiment.json'),'run_key':'old','shard':name,'release_qualified':False,'environment':{'test':True},'status':'assertions-completed','steps':[dict(s,status='pass',exit_code=0,log=f'{i:02d}-{Path(s["script"]).stem}.log') for i,s in enumerate(steps)],'files':run.inventory(folder)}
        run.atomic_json(folder/'manifest.json',manifest)
        original=(folder/'manifest.json').read_bytes()
        incoming=self.root/'incoming';incoming.mkdir()
        self.assertEqual(set(shards.prepare(old,incoming,req,source,'new',reg,exp)),{name})
        self.assertEqual((incoming/name/'manifest.json').read_bytes(),original)
        result=publish.collect(incoming,'new',source,self.root/'verified')
        self.assertEqual(result['inherited_shards'],[name])
        self.assertEqual(result['fresh_shards'],[])
        self.assertEqual(result['shards'][name]['origin_run_key'],'old')
        self.assertEqual((self.root/'verified'/name/'manifest.json').read_bytes(),original)
        report=dashboard.render([dashboard.read(self.root/'verified')])
        self.assertIn('inherited from old',report)
        self.assertIn('No cross-protocol aggregation',report)
        (incoming/name/manifest['steps'][0]['log']).write_text('tamper')
        self.assertEqual(publish.collect(incoming,'new',source,self.root/'tamper')['shards'][name]['status'],'invalid')
        (folder/manifest['steps'][0]['log']).write_text('tamper')
        empty=self.root/'empty';empty.mkdir()
        with self.assertRaises(ValueError):shards.prepare(old,empty,req,source,'next',reg,exp)
        self.assertEqual(list(empty.iterdir()),[])

    def test_artifact_layouts(self):
        def fixture(folder, shard):
            folder.mkdir(parents=True)
            (folder/'task.log').write_text('test-only output\n')
            run.atomic_json(folder/'manifest.json', {'run_key':'fixture', 'shard':shard, 'files':run.inventory(folder)})
        flat=self.root/'flat'
        fixture(flat,'core')
        original=(flat/'manifest.json').read_bytes()
        transport.normalize(flat,'fixture',{'core'})
        self.assertEqual((flat/'core'/'manifest.json').read_bytes(),original)
        self.assertEqual(list(flat.iterdir()),[flat/'core'])
        multiple=self.root/'multiple'
        fixture(multiple/'research-fixture-core','core')
        fixture(multiple/'research-fixture-structure','structure')
        transport.normalize(multiple,'fixture',{'core','structure'})
        self.assertEqual({p.name for p in multiple.iterdir()},{'core','structure'})
        batch=self.root/'batch'
        fixture(batch/'research-fixture-__batch'/'core','core')
        fixture(batch/'research-fixture-__batch'/'structure','structure')
        transport.normalize(batch,'fixture',{'core','structure'})
        self.assertEqual({p.name for p in batch.iterdir()},{'core','structure'})
        transport.normalize(batch,'fixture',{'core','structure'})
        self.assertTrue((batch/'core'/'manifest.json').is_file())
        bad=self.root/'bad'
        fixture(bad,'core')
        (bad/'task.log').write_text('tampered')
        with self.assertRaises(ValueError):
            transport.normalize(bad,'fixture',{'core'})
        duplicate=self.root/'duplicate'
        fixture(duplicate/'research-fixture-core','core')
        fixture(duplicate/'core','core')
        with self.assertRaises(ValueError):
            transport.normalize(duplicate,'fixture',{'core'})

    def test_timeout(self):
        log=self.root/'timeout.log'
        row=run.execute([sys.executable,'-c','import time;time.sleep(30)'],self.root,log,.05)
        self.assertEqual(row['status'],'timeout')
        self.assertTrue(log.is_file())

    def test_cache_contract(self):
        key=cache.key('a'*40,'protocol-v1',{'python':'3.13'},{'geometry':'b'*64})
        self.assertIsNone(cache.get(self.root,key))
        path=cache.put(self.root,key,b'result')
        self.assertEqual(cache.get(self.root,key),b'result')
        cache.put(self.root,key,b'result')
        self.assertNotEqual(key,cache.key('a'*40,'protocol-v2',{'python':'3.13'},{'geometry':'b'*64}))
        with self.assertRaises(ValueError):cache.put(self.root,key,b'different')
        path.write_bytes(path.read_bytes()+b'tamper')
        with self.assertRaises(ValueError):cache.get(self.root,key)

    def test_shared_lease(self):
        remote=self.root/'claim-remote.git'
        subprocess.run(['git','init','--bare','--quiet',str(remote)],check=True)
        with patch.object(lease,'check_source',return_value=run.git('rev-parse','HEAD')):
            owner=lease.acquire(str(remote),'first','local')
            self.assertEqual(lease.owner(str(remote)),owner)
            with self.assertRaises(ValueError):lease.acquire(str(remote),'second','hosted')
            with self.assertRaises(ValueError):lease.release(str(remote),'a'*40)
            lease.release(str(remote),owner)
            self.assertIsNone(lease.owner(str(remote)))
            released,record=lease.record(str(remote));self.assertEqual(record['state'],'released')
            self.assertEqual(record['released_claim'],owner)
            next_claim=lease.acquire(str(remote),'third','chatgpt')
            self.assertNotEqual(next_claim,released)
            with self.assertRaises(ValueError):lease.release(str(remote),owner)
            lease.release(str(remote),next_claim)

    def test_claim_races(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        remote=self.root/'race.git'
        subprocess.run(['git','init','--bare','--quiet',str(remote)],check=True)
        real=lease.append
        for epoch in range(2):
            barrier=Barrier(6)
            def contested(*args):
                barrier.wait(timeout=15)
                return real(*args)
            def acquire(i):
                try:return lease.acquire(str(remote),f'race-{epoch}-{i}','chatgpt')
                except (ValueError,subprocess.CalledProcessError):return None
            # All clients observe the same absent or released claim before CAS.
            with patch.object(lease,'check_source',return_value=run.git('rev-parse','HEAD')),patch.object(lease,'append',side_effect=contested):
                with ThreadPoolExecutor(max_workers=6) as pool:
                    winners=[x for x in pool.map(acquire,range(6)) if x]
            self.assertEqual(len(winners),1)
            owner=winners[0];self.assertEqual(lease.owner(str(remote)),owner)
            barrier=Barrier(2)
            def release(i):
                try:return lease.release(str(remote),owner)
                except (ValueError,subprocess.CalledProcessError):return None
            with patch.object(lease,'append',side_effect=contested):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    releases=[x for x in pool.map(release,range(2)) if x]
            self.assertEqual(len(releases),1)
            self.assertIsNone(lease.owner(str(remote)))
        self.assertEqual(run.git('for-each-ref','--format=%(refname)','refs/orthography-fetch/'),'')

    def test_bundle_restore(self):
        source=self.root/'source'
        subprocess.run(['git','init','--quiet','-b','main',str(source)],check=True)
        (source/'proof.txt').write_text('fixture')
        def git(*args):return run.git(*args,root=source)
        git('add','proof.txt')
        git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture')
        git('branch','results/fixture')
        git('tag','research/fixture')
        bundle=self.root/'test.bundle'
        git('bundle','create',str(bundle),'--all')
        dest=self.root/'restored.git'
        refs=restore.restore_bundle(bundle,dest)
        self.assertEqual(set(refs),{'refs/heads/main','refs/heads/results/fixture','refs/tags/research/fixture'})
        self.assertEqual(run.git('show','refs/heads/main:proof.txt',root=dest),'fixture')
        with self.assertRaises(ValueError):restore.restore_bundle(bundle,dest)

    def test_size_guard(self):
        (self.root/'manifest.json').write_text('x'*128)
        with patch.dict(run.POLICY,{'max_result_bytes':100}):
            with self.assertRaises(ValueError):run.check_size(self.root)

    def test_publish_and_no_overwrite(self):
        remote=self.root/'remote.git';subprocess.run(['git','init','--bare','--quiet',str(remote)],check=True)
        stage=self.root/'stage';(stage/'results').mkdir(parents=True);source=run.git('rev-parse','HEAD'); original=json.dumps({'source_commit':source});(stage/'results/index.json').write_text(original)
        ref=publish.publish(stage,'test-run',str(remote))
        data=subprocess.check_output(['git','--git-dir='+str(remote),'show',ref+':results/index.json'],text=True)
        self.assertEqual(data,original)
        self.assertEqual(registry.refs(str(remote),source)[0]['run_key'],'test-run')
        # Even a second identical result must not silently replace the existing immutable ref.
        (stage/'results/index.json').write_text(json.dumps({'source_commit':source,'different':True}))
        with self.assertRaises(subprocess.CalledProcessError):publish.publish(stage,'test-run',str(remote))
        self.assertEqual(subprocess.check_output(['git','--git-dir='+str(remote),'show',ref+':results/index.json'],text=True),original)


    def test_checkpoint(self):
        identity={'source_commit':'a'*40,'request_sha256':'b'*64,'shard':'solver','task':'0'}
        path=self.root/'checkpoint.bin'
        checkpoint.save(b'first',3,'fixture',path,identity)
        h,data=checkpoint.load(path,identity,'fixture')
        self.assertEqual((h['step'],data),(3,b'first'))
        with self.assertRaises(ValueError):checkpoint.save(b'old',2,'fixture',path,identity)
        with self.assertRaises(ValueError):checkpoint.load(path,{**identity,'shard':'other'})
        with self.assertRaises(ValueError):checkpoint.load(path,identity,'wrong-format')
        checkpoint.save(b'next',4,'fixture',path,identity)
        self.assertEqual(checkpoint.load(path,identity)[1],b'next')
        path.write_bytes(path.read_bytes()+b'tamper')
        with self.assertRaises(ValueError):checkpoint.load(path,identity)

    def test_environment_json_parity(self):
        environment={'installed_distributions':[('numpy','2.3.5')], 'threads':{'OMP_NUM_THREADS':'1'}}
        self.assertTrue(run.same_environment(environment,json.loads(json.dumps(environment))))
        self.assertFalse(run.same_environment(environment,{'installed_distributions':[['numpy','2.3.6']], 'threads':environment['threads']}))

    def test_checkpoint_yield_and_mirror(self):
        identity={'source_commit':'a'*40,'request_sha256':'b'*64,'shard':'solver','task':'0'}
        primary=self.root/'primary'/'checkpoint.bin'
        mirror=self.root/'mirror'/'checkpoint.bin'
        env=dict(zip(checkpoint.ENV,identity.values()))
        env.update(ORTHOGRAPHY_CHECKPOINT=str(primary),ORTHOGRAPHY_CHECKPOINT_MIRROR=str(mirror))
        with patch.dict('os.environ',env):
            with self.assertRaises(SystemExit) as exc:checkpoint.yield_run(b'complete state',7,'fixture')
            self.assertEqual(exc.exception.code,75)
        self.assertEqual(primary.read_bytes(),mirror.read_bytes())
        self.assertEqual(checkpoint.load(mirror,identity)[0]['step'],7)

    def test_metric_protocol(self):
        row={'candidate':'a','metric':'error','value':1,'unit':'cases','direction':'lower','protocol':'p1','evidence':'raw.json'}
        self.assertEqual(len(metrics.comparable([row,{**row,'protocol':'p2'}])),2)
        with self.assertRaises(ValueError):metrics.validate({**row,'value':float('nan')})
        with self.assertRaises(ValueError):metrics.validate({**row,'value':True})

    def test_duplicate_run_lookup(self):
        remote=self.root/'remote.git';subprocess.run(['git','init','--bare','--quiet',str(remote)],check=True)
        req,reg,exp,_=run.read_plan();source=run.git('rev-parse','HEAD')
        incoming=self.root/'incoming';incoming.mkdir()
        for name,steps in {**reg,**exp}.items():
            folder=incoming/name;folder.mkdir()
            for i,step in enumerate(steps):
                (folder/f'{i:02d}-{Path(step["script"]).stem}.log').write_text('synthetic transport fixture\n')
            manifest={'schema':2,'source_commit':source,'request_id':req['request_id'],'request_sha256':run.sha(run.ROOT/'ci/experiment.json'),'run_key':'lookup-test','shard':name,'release_qualified':False,'environment':{'test':True},'status':'assertions-completed' if name in reg else 'completed-unqualified','steps':[dict(s,status='pass',exit_code=0,log=f'{i:02d}-{Path(s["script"]).stem}.log') for i,s in enumerate(steps)],'files':run.inventory(folder)}
            run.atomic_json(folder/'manifest.json',manifest)
        stage=self.root/'stage';stage.mkdir()
        self.assertEqual(publish.collect(incoming,'lookup-test',source,stage/'results')['status'],'completed-unqualified')
        publish.publish(stage,'lookup-test',str(remote))
        self.assertEqual(registry.find_complete(str(remote),source)['run_key'],'lookup-test')
        self.assertIsNone(registry.find_complete(str(remote),'c'*40))
        row=registry.refs(str(remote),source)[0]
        def remote_git(*args):return subprocess.check_output(['git','--git-dir='+str(remote),*args],text=True).strip()
        branch='refs/heads/evidence/'+source+'/lookup-test'
        remote_git('update-ref',branch,row['result_commit'])
        self.assertEqual(len(registry.refs(str(remote),source)),1)
        remote_git('update-ref','-d',row['ref'])
        self.assertEqual(registry.find_complete(str(remote),source)['ref'],branch)

    def test_runtime_parity_completeness(self):
        reference=json.loads((run.ROOT/'environment.json').read_text())
        solver=json.loads((run.ROOT/'phase104/solver_regression.json').read_text())
        controls={name:{'outline_metadata':{'sha256':font['sha256']},'areas':[1.0]*36,'normalized_wkb':['a'*64]*36,'raster':{size:[[ch,[1,2],'b'*64,1.0] for ch in runtime_parity.CH] for size in runtime_parity.SIZES}} for name,font in reference['fonts'].items()}
        record={'schema':1,'scope':'test-only fixture','source_commit':'a'*40,'environment':reference,'freetype':'test','controls':controls,'full_resume':True,'solver':solver,'numeric_checkpoint_arrays':{k:{'sha256':'c'*64,'dtype':'float64','shape':[1]} for k in runtime_parity.ARRAYS},'solver_resources':{'status':'pass','exit_code':0}}
        a=self.root/'a.json';b=self.root/'b.json';run.atomic_json(a,record);run.atomic_json(b,record)
        self.assertTrue(runtime_parity.compare(a,b)['exact_fixture_parity'])
        name=next(iter(controls));bad=copy.deepcopy(record);bad['controls'][name]['areas'].pop();run.atomic_json(b,bad)
        with self.assertRaises(ValueError):runtime_parity.compare(a,b)
        bad=copy.deepcopy(record);bad['numeric_checkpoint_arrays'].pop('parameters');run.atomic_json(b,bad)
        with self.assertRaises(ValueError):runtime_parity.compare(a,b)
        bad=copy.deepcopy(record);bad['controls'][name]['raster']['12'][0][2]='d'*64;run.atomic_json(b,bad)
        self.assertFalse(runtime_parity.compare(a,b)['exact_fixture_parity'])


if __name__=='__main__':unittest.main()
