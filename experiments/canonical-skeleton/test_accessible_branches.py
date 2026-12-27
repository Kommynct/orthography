"""Public fixtures only. No draw, former geometry or audit input."""
from copy import deepcopy
from itertools import combinations,product
import json
from types import SimpleNamespace
from unittest import TestCase

import numpy as np

import accessible_branches as grow
from collective_worker import encoded
from dependence_cuts import smallest,report
from development_journal import Journal
from elastic_edit import open_path,q,spread
from terminal_reserve import split,resize
from test_shared_wall import stroke
import verify_accessible_branches as independent
from verify_shoulder_relaxation import verify


SIGNAL = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])


def packet(value):
    return json.loads(encoded(value))


class Branches(TestCase):
    def test_match_at_limit_ties_and_missing(self):
        local = {k:(True,1.) for k in range(4,12)}
        def compare(peaks):
            order = sorted(range(4),key=lambda i:tuple(SIGNAL[i]))
            moves,proof = grow.match(SIGNAL,local,peaks)
            expected,record = independent.eligibility(SIGNAL,local,peaks)
            self.assertEqual(packet(proof),record)
            self.assertEqual(moves,{i:order[j] for i,j in expected.items()})
            return len(moves)
        peaks = {p:.85 for start in (4,8) for p in combinations(range(start,start+4),2)}
        self.assertEqual(compare(peaks),2)
        local[11] = False,1.
        self.assertEqual(compare(peaks),1)
        del peaks[4,5]
        peaks[4,6] = .74
        peaks[9,10] = .73
        self.assertEqual(compare(peaks),0)

    def test_attachment_translation_pixels_and_reserve(self):
        base = spread(stroke(),.28)
        before = q.serial(base)
        trial,meta = grow.extend(base,.31)
        source,target = packet(base.graph.serial()),packet(trial.graph.serial())
        independent.check(source,target,packet(meta),.31)
        endpoint = meta["site"]
        self.assertEqual([x[0] for x in target["edges"][-2:]],[endpoint]*2)
        self.assertEqual(np.bincount(np.ravel(target["edges"]))[endpoint],3)
        moved = q.translated(base,np.array([.75,-.5]))
        other,info = grow.extend(moved,.31)
        self.assertEqual(info["site"],endpoint)
        def relative(g):
            return g.nodes[:,:2]-g.nodes[0,:2]
        np.testing.assert_allclose(relative(other.graph),relative(trial.graph),rtol=0,atol=1.e-10)
        log = Journal(stability=True)
        tag, = log.project([trial],"public terminal")
        log.extend([tag],1,"public shift")
        local = log.local(tag)
        self.assertEqual(len(local["optical"]),6)
        self.assertEqual(len(local["stability"]),6)
        parts = split(trial.graph)
        self.assertTrue(parts[0] and not parts[1].all())
        after,_ = resize(trial,parts,[dict(lengths=[],room=None)],local,.3)
        self.assertEqual(after.graph.edges,trial.graph.edges)
        self.assertEqual(q.serial(base),before)
        for action in ("parent","site","point","link"):
            changed,proof = deepcopy(target),packet(meta)
            if action=="parent":
                proof["options"][0]["parent"] = -1
            elif action=="site":
                proof["site"] = -1
            elif action=="point":
                changed["nodes"][-1][0] += .01
            else:
                changed["edges"][-1][0] = changed["edges"][-1][1]
            self.assertRaises(AssertionError,independent.check,source,changed,proof,.31)

    def test_whole_plan_replay_by_slot_and_nominal_only(self):
        base = stroke()
        ring = q.center(open_path(base,.17,1.))
        fork = q.center(spread(base,.28))
        known = {e for start in (4,8) for e in combinations(range(start,start+4),2)}
        values = {e:np.array([.82,.73,.62,.55,.71,.76,.69]) for e in known}
        previous = None
        for order in ([0,1,2,3],[2,0,3,1]):
            signal = SIGNAL[order]
            current = [8,9,10,11]
            def row(i,j):
                return values[tuple(sorted((i,j)))]
            table = SimpleNamespace(forward={((i,0,0),(j,0,0)):0 for i,j in known},
                                    rows=row,units=84)
            items = [dict(s=s,local=dict(axis=s.graph.serial(),bad=[],unresolved=[],missing=[],
                           score=[0,0,0],margins=[.05*index]))
                     for s in (base,ring,fork) for index in order]
            log = SimpleNamespace(items=items,table=table,budget=12,local=lambda k:items[k]["local"])
            proposed = grow.plan(signal,tuple(range(4)),current,log)
            edits = [r for _,r in proposed]
            self.assertEqual(sum(r["mode"]=="terminal expansion" for r in edits),2)
            states = [q.serial(s) for s,_ in proposed]
            result = [states[order.index(i)] for i in range(4)]
            if previous is not None:
                self.assertEqual(previous,result)
            previous = result
            archive = [dict(local=z["local"]) for z in items]
            archive.extend(dict(local=dict(axis=s.graph.serial())) for s,_ in proposed)
            # These shifts did not yet exist at allocation time.
            archive[8]["local"]["missing"] = [[1,1,1]]
            archive[8]["local"]["score"] = [0,0,1]
            reply = packet(dict(activation=dict(coefficients=signal),journal=dict(items=archive,
                       events=[{},{},dict(start=current,edits=edits)])))
            scores = SimpleNamespace(edge=lambda a,b,full:row(a,b))
            verify(reply,known,scores)
            reply["journal"]["events"][2]["edits"][0]["allocation"]["chosen"].clear()
            self.assertRaises(AssertionError,verify,reply,known,scores)

    def test_minimum_program_removals(self):
        self.assertEqual(smallest([])["count"],0)
        self.assertEqual(smallest([(1,2),(2,3),(3,1)])["count"],2)
        groups = list(product(*[range(i,20,4) for i in range(4)]))
        x = smallest(groups)
        self.assertEqual((x["count"],x["checks"]),(5,6196))
        self.assertEqual(smallest([g for g in groups if 9 in g])["example"],[9])

    def test_access_counts_exact_exports_and_propagation(self):
        graph = packet(stroke().graph.serial())
        items = [dict(export=dict(state=dict(x=i)),local=dict(axis=graph,score=[0,0,0]))
                 for i in range(20)]
        items[12]["export"] = items[0]["export"]
        groups = [(0,1,2,3),(12,5,6,7),(16,9,10,11)]
        facts = {g:dict(excluded=i==0) for i,g in enumerate(groups)}
        def stats(n):
            return dict(complete=dict(supported=n))
        def treatment(tags):
            return dict(tags=tags,without=stats(3-len(tags)),included=stats(len(tags)))
        trace = dict(expansion=dict(direct=treatment([12]),family=treatment([12,16])))
        r = report(items,dict(groups=groups),facts,trace,{})
        self.assertEqual(r["all"]["programs"]["count"],2)
        self.assertEqual(r["remaining"]["groups"],2)
        self.assertEqual(r["family"]["without"]["programs"]["count"],1)
        self.assertEqual(r["direct"]["new"],[])
        self.assertEqual(len(r["changes"][0]["rivals"]),15)
        trace["expansion"]["family"]["without"] = stats(2)
        self.assertRaises(AssertionError,report,items,dict(groups=groups),facts,trace,{})
