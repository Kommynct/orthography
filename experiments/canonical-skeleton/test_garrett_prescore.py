import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
from garrett_prescore import load_prior,mapping_from_labels,split,gram,competition,select_mapping_files,prior_dot_samples,mapping_check,linkage,C,archived_mapping

class Prescore(unittest.TestCase):
    def test_pins_and_split(self):
        _,x,_,_=load_prior()
        m={0:"arabic",1:"chinese",2:"thai",3:"dots"}
        a,held,counts=split(x,m)
        self.assertEqual(len(a["split"]),114804)
        self.assertEqual(len(counts),4)
        self.assertFalse(set(x[a["split"]==1,1])&set(x[a["split"]==3,1]))
        self.assertFalse(set(a["family"][a["split"]==1])&set(a["family"][a["split"]==3]))
        self.assertTrue(np.all(a["family"][a["split"]==3]==3))
        self.assertTrue(np.all(a["split"][a["family"]==1]==0))
        self.assertTrue(held)

    def test_mapping(self):
        self.assertEqual(mapping_from_labels({0:["eng"],1:["chi"],2:["thai"],3:["dot"]}),{0:"arabic",1:"chinese",2:"thai",3:"dots"})
        with self.assertRaises(ValueError):
            mapping_from_labels({0:["unverified"],1:["chi"],2:["thai"],3:["dot"]})

    def test_stratified_mapping_regression(self):
        # Old first-file-per-cohort policy chooses dots in both cohorts.
        x=np.zeros((8,25))
        x[:,C["file"]]=range(8)
        x[:,C["cohort"]]=[1,2,1,2,1,2,1,2]
        x[:,C["family"]]=[3,3,2,0,0,2,1,1]
        self.assertEqual(select_mapping_files(x),{
            (1,0):4,(1,1):6,(1,2):2,(1,3):0,
            (2,0):3,(2,1):7,(2,2):5,(2,3):1})
        with self.assertRaises(ValueError):
            mapping_from_labels({3:["dot"]})
        with self.assertRaises(ValueError):
            mapping_from_labels({0:["thai"],1:["thai"],2:["arabic"],3:["dot"]})
        with self.assertRaises(ValueError):
            mapping_from_labels({0:["thai","eng"],1:["chi"],2:["eng"],3:["dot"]})

    def test_archived_mapping_strata_and_linkage(self):
        j,x,_,_=load_prior()
        strata=select_mapping_files(x)
        self.assertEqual(set(k for c,k in strata),{0,1,2,3})
        dots=prior_dot_samples(j,x,strata)
        self.assertEqual({v["id"] for v in dots},{"2j9f7","3yntb"})
        report=linkage(j,x)
        self.assertEqual(report["reader_groups"],88)
        self.assertEqual(report["groups_with_multiple_files"],0)
        # Exercise the complete acquisition/merge path with synthetic labels,
        # no access to actual behavioral files in unit tests.
        fake={0:"thai",1:"eng",2:"chi"}
        files={j["files"][i]["id"]:i for i in set(strata.values())}
        def get(url,root,size,sha256):
            ident=url.rstrip("/").split("/")[-1]
            i=files[ident]
            self.assertEqual(size,j["files"][i]["size"])
            self.assertEqual(sha256,j["files"][i]["sha256"])
            return i
        def projection(i,header):
            return x[x[:,C["file"]]==i,2:],None,None,None,None
        def labels(i,header):
            return {int(k):[fake[int(k)]] for k in set(x[x[:,C["file"]]==i,C["family"]])}
        with (patch("garrett_prescore.acquire",side_effect=get) as acq,
              patch("garrett_prescore.project",side_effect=projection),
              patch("garrett_prescore.label_info",side_effect=labels)):
            samples,info=mapping_check(j,x,Path("."),[])
        self.assertEqual(acq.call_count,len(set(strata.values()))-2)
        self.assertEqual(mapping_from_labels(info),{0:"thai",1:"arabic",2:"chinese",3:"dots"})
        self.assertEqual(len(samples),len(set(strata.values())))

    def test_exact_archived_mapping(self):
        j,x,_,_=load_prior()
        with patch("garrett_prescore.acquire",side_effect=AssertionError("no reacquisition")):
            samples,labels=archived_mapping(j,x)
        self.assertEqual(len(samples),8)
        self.assertEqual(labels,{0:["eng"],1:["chn"],2:["thi"],3:["dot"]})
        m=mapping_from_labels(labels)
        self.assertEqual(m,{0:"arabic",1:"chinese",2:"thai",3:"dots"})
        a,held,counts=split(x,m)
        self.assertEqual(len(held),28)
        self.assertEqual(len(counts),4)
        self.assertTrue(np.all(a["family"][a["split"]==3]==3))
        self.assertTrue(np.all(a["split"][a["family"]==1]==0))
        with self.assertRaises(ValueError):
            mapping_from_labels({0:["eng"],1:["chn"],2:["thi","unverified"],3:["dot"]})

    def test_gaussian_basis(self):
        x=np.random.default_rng(1).normal(size=(9,12))
        d=((x[:,None]-x[None,:])**2).sum(axis=2)
        g,L=gram(d)
        np.testing.assert_allclose(L@L.T,g,atol=1e-10)
        z=np.random.default_rng(2).normal(size=(512,9))
        p=competition(d,z,grid=np.array([0.,.2,100.]))
        self.assertEqual(p.shape,(2,3,9,9))
        np.testing.assert_allclose(p.sum(-1),1)
        self.assertTrue(np.all(np.diagonal(p[:,2],axis1=-2,axis2=-1)>.98))
