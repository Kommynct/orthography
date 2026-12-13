import unittest

import numpy as np

from karami_replay import load_prior, source_code, chronology, phase_runs, diagnostic, certify, reader_partitions
from karami_design import geometry

class Replay(unittest.TestCase):
    def test_exact_archive(self):
        d,grid=load_prior()
        coords=geometry(grid)
        for exp,n in ((1,74772),(2,69084)):
            a,j=diagnostic(d[d[:,0]==exp],coords)
            self.assertEqual(len(a),n)
            self.assertEqual(j["actual_encoding_mismatches"],0)
            self.assertEqual(j["documented_encoding_mismatches"],n//2)

    def test_code(self):
        coords=geometry(np.arange(1,37).reshape(6,6))
        np.testing.assert_array_equal(source_code(np.array([1,4,19,36]),coords),[0,2,1,3])

    def fixture(self,phases):
        a=np.zeros((len(phases),9),dtype=np.int64)
        for i,(ph,day) in enumerate(phases):
            a[i,3:5]=ph,day
        return a

    def test_prior_only(self):
        a=self.fixture([(5,-1),(6,1),(6,2),(6,3),(6,4),(6,5),(7,-1)])
        np.testing.assert_array_equal(chronology(a),[[3,0,1,2,3,4,3],[4,0,1,2,3,4,4],[5,0,1,2,3,4,5]])
        self.assertEqual(len(phase_runs(a)),7)
        normal=self.fixture([(5,-1),(6,1),(6,2),(6,3),(6,4),(8,-1)])
        np.testing.assert_array_equal(chronology(normal),np.tile([4,0,1,2,3,4],(3,1)))

    def test_reject_bad_schedule(self):
        for ph in ([(6,1),(5,-1),(6,2),(6,3),(6,4),(7,-1)],
                   [(5,-1),(6,2),(6,1),(6,3),(6,4),(7,-1)],
                   [(5,-1),(6,1),(6,2),(6,3),(6,4),(7,-1),(8,-1)]):
            with self.assertRaises(ValueError):
                chronology(self.fixture(ph))

    def test_full_conditional_design(self):
        d,grid=load_prior()
        coords=geometry(grid)
        for exp,n in ((1,74772),(2,69084)):
            raw,j=diagnostic(d[d[:,0]==exp],coords)
            a,sc,meta=certify(raw,coords)
            self.assertEqual(a.shape,(n,11))
            self.assertEqual(sc.shape,(3,n))
            self.assertEqual(meta["uncertain_schedule_readers"],3)
            self.assertTrue(np.all(sc[:,a[:,3]==6]==sc[0,a[:,3]==6]))
            self.assertTrue(np.any(sc[0]!=sc[2]))
            self.assertEqual(meta["held_readers"],6)

    def test_stratified_partition_archive(self):
        d,grid=load_prior()
        coords=geometry(grid)
        failed_original=False
        from karami_design import held_groups
        for exp,n in ((1,19),(2,18)):
            raw,_=diagnostic(d[d[:,0]==exp],coords)
            held,p=reader_partitions(raw)
            self.assertEqual(len(held),6)
            self.assertEqual(p["original_held_groups"],sorted(held_groups(exp,list(range(n)))))
            self.assertEqual(len(p["reader_membership"]),n)
            self.assertEqual(sorted(r["reader"] for r in p["reader_membership"]),list(range(n)))
            self.assertEqual({r["reader"] for r in p["reader_membership"] if r["held"]},held)
            for phase in ("7","8"):
                counts=p["transfer_reader_counts"][phase]
                self.assertEqual(counts["stratified"][1],3)
                self.assertGreater(counts["stratified"][0],0)
                failed_original |= min(counts["original"])==0
            # Row order cannot change the reader/transfer-based partition.
            self.assertEqual(reader_partitions(raw[::-1]),(held,p))
            a,_,meta=certify(raw,coords)
            self.assertEqual(meta["partition"],p)
            for row in p["reader_membership"]:
                self.assertTrue(np.all(a[a[:,2]==row["reader"],8]==int(row["held"])))
        self.assertTrue(failed_original)

    def test_partition_rejects_impossible_support(self):
        a=np.zeros((18,9),dtype=np.int64)
        a[:,0]=1
        a[:,2]=np.arange(18)
        a[:,3]=7
        a[-1,3]=8
        with self.assertRaisesRegex(ValueError,"stratified allocation support"):
            reader_partitions(a)
