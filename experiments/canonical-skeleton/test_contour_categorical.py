import hashlib
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import numpy as np

from contour_categorical_source import (parse_design_and_training, training_aggregate,
    reconcile, feature_group, DESIGN_NAMES, HISTORY_NAMES)
from contour_categorical import fit_predict, group_ci, directed_cells, loss_arrays

class Categorical(unittest.TestCase):
    def test_no_test_choice_or_rt_projection(self):
        lines=["Data for subject 271 in condition 8",
               "First images in groups 0, 1 and 2. Second are 3, 4 and 5",
               "271 8 1 1 1 2 3 0 PRIVATE a01.gif 1 q",
               "271 8 3 1 5 PRIVATE 3 PRIVATE PRIVATE a02.gif q 1"]
        loc=[[2,"a01.gif"],[3,"a02.gif"]]
        old={"complete_schedule":True,
             "source_row_filename_sha256":hashlib.sha256(json.dumps(loc,separators=(",",":")).encode()).hexdigest()}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"trial.dat";path.write_text("\n".join(lines)+"\n")
            s,groups,rows,n=parse_design_and_training(path,old,{"a01.gif","a02.gif"})
        self.assertEqual(s,(271,8))
        self.assertEqual(groups,[(0,1,2,3,4,5)])
        self.assertEqual(rows[0][9:],(2,0))
        self.assertEqual(rows[1][9:],(None,None))
        self.assertEqual(n,2)

    def test_author_membership_and_training_aggregate_ignores_rt(self):
        readers=[];rows=[]
        for i in range(60):
            structure="high" if i<28 else "low"
            sid=i+1 if i<28 else i-27
            suffix="X" if i<28 else "Y"
            halves=[]
            for h,schedule in enumerate(("blocked","interleaved")):
                blocks=[]
                for b in range(4):
                    hits=30+(i%24)+b+h
                    blocks.append({"index":b,"raw":b+1,"hits":hits})
                    frac=(Decimal(hits)/72).quantize(Decimal("0.000000000000001"))
                    rows.append(f"{sid}_{suffix},{b+1},{schedule},{structure}_sim,{frac},PRIVATE")
                halves.append({"half":h,"schedule":schedule,"blocks":blocks})
            readers.append({"file_index":i,"subject":sid,"structure":structure,"halves":halves,"eligible":True})
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"summary.csv"
            path.write_text("subject,block,schedule,cat_structure,mean_acc,mean_rt\n"+"\n".join(rows)+"\n")
            agg=training_aggregate(path)
        np.testing.assert_array_equal(reconcile(agg,readers),np.arange(60))
        bad=list(agg);bad[0]=(*bad[0][:4],Decimal(0))
        with self.assertRaisesRegex(ValueError,"accuracy mapping"):
            reconcile(bad,readers)

    def test_study_features_actual_exposure_and_novelty(self):
        g=np.zeros((336,10),np.int32)
        g[:,2]=np.arange(336)
        g[:,5]=np.arange(336)%3
        g[:,4]=g[:,5]*16+(np.arange(336)//3)%8
        g[288:,4]=g[288:,5]*16+(np.arange(48)//3)
        g[288:,6]=1
        g[:,7:10]=[0,1,2]
        offers=np.array([4,6,2]);target=offers[g[:288,5]]
        h={"design":g,"cats":(0,1,2),"offers":offers,"target":target,
           "selected":target.copy(),"half":0,"schedule":"blocked"}
        x,old=feature_group(h)
        self.assertEqual(x.shape,(48,3,len(DESIGN_NAMES)+len(HISTORY_NAMES)))
        self.assertEqual(int(old.sum()),24)
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(np.all(x[:, :, 0].sum(axis=1)==1))
        self.assertTrue(np.all(x[~old,:,9]==0))
        self.assertGreater(x[0,0,14],x[0,1,14])

    def test_fit_uses_only_training_outcomes(self):
        rng=np.random.default_rng(42)
        x=rng.normal(size=(120,3,4))
        y=rng.integers(0,3,size=120)
        train=np.arange(80);test=np.arange(80,120)
        p,a=fit_predict(x,y,train,test)
        y[test]=(y[test]+1)%3
        q,b=fit_predict(x,y,train,test)
        np.testing.assert_array_equal(p,q)
        self.assertEqual(a,b)
        np.testing.assert_allclose(p.sum(axis=1),1)
        np.testing.assert_allclose(group_ci(np.ones(8),np.repeat(np.arange(4),2),42,20),[1,1])

    def test_pair_denominator_and_conditional_wrong(self):
        rec=np.zeros((60,10),np.int32);rec[:,5]=0
        rec[:30,7:10]=[0,1,2];rec[30:,7:10]=[0,1,3]
        y=np.ones(60,dtype=int)
        g={"records":rec,"fold":np.zeros(60,dtype=int),"blocked":np.zeros(60,dtype=int)}
        p=np.tile([.6,.3,.1],(60,1))
        r=directed_cells(p,y,g,np.ones(60,bool))
        self.assertEqual(r["supported_pairs"],1)
        self.assertEqual(r["severe_recall"],1)
        self.assertAlmostEqual(r["max_directed_error"],.7)
        f,w,c,pw,wrong=loss_arrays(p[None],y,np.zeros(60,dtype=int))
        np.testing.assert_allclose(c,-np.log(.3/.4))
        np.testing.assert_allclose(w,-np.log(.4))
