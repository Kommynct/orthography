import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from wse_context import (K, REJECT, MODELS, CANDIDATES, N_FOLDS, crossed,
                         components, fit_error, fit_wrong, fit_reject,
                         fit_mix, predict, metrics, gate, intervals, fold)
from grammar_candidate_audit import comay_sources


def synthetic():
    rng=np.random.default_rng(186)
    d=[]
    for a in range(N_FOLDS):
        for b in range(N_FOLDS):
            for i in range(36):
                t=i%6
                c=i%3
                spacing=0 if c==0 else (-1,0,1)[(i//3)%3]
                f=(t+3)%K
                l=(t+1)%K
                r=(t+2)%K
                alt=(t+4)%K
                u=rng.random()
                y=REJECT if u<.03 else t if u<(.76 if c==0 else .48) else l if c and u<.8 else alt
                d.append((a,b,a,b,c,i%2,spacing,t,y,f,l,r,alt))
    return np.asarray(d,float)


class ContextTests(unittest.TestCase):
    def test_probability_and_identity_support(self):
        d=synthetic()
        q=fit_wrong(d)
        self.assertTrue(np.all(np.diag(q)==0))
        self.assertTrue(np.allclose(q.sum(axis=1),1))
        x=fit_error(d,True)
        rej=fit_reject(d)
        base,_=predict(d,x,True,rej,q)
        for which in CANDIDATES.values():
            a=components(d,q,which)
            self.assertTrue(np.allclose(a.sum(axis=2),1))
            self.assertTrue(np.all(a[np.arange(len(d)),:,d[:,7].astype(int)]==0))
            m=fit_mix(d,q,which)
            f,w=predict(d,x,True,rej,q,which,m)
            self.assertTrue(np.allclose(f.sum(axis=1),1))
            self.assertTrue(np.allclose(w.sum(axis=1),1))
            self.assertTrue(np.allclose(f[d[:,4]==0],base[d[:,4]==0]))
            self.assertTrue(np.allclose(f[np.arange(len(d)),d[:,7].astype(int)],base[np.arange(len(d)),d[:,7].astype(int)]))
            self.assertTrue(np.allclose(f[:,REJECT],base[:,REJECT]))
            self.assertTrue(np.isfinite(metrics(d,f,w)["max_directed_error"]))

    def test_crossed_complete_and_metrics_serializable(self):
        d=synthetic()
        f,w,diags=crossed(d)
        self.assertEqual(len(diags),25)
        self.assertEqual(sum(v["test"] for v in diags),len(d))
        self.assertTrue(all(v["train"]==16*36 and v["test"]==36 for v in diags))
        overall={m:metrics(d,f[m],w[m]) for m in MODELS}
        ci=intervals(d,f,w)
        checks=gate(overall,ci)
        json.dumps({"metrics":overall,"intervals":ci,"checks":checks},allow_nan=False)
        for m in MODELS[1:]:
            self.assertAlmostEqual(overall[m]["absolute_wrong_bias"],overall["context_error"]["absolute_wrong_bias"],places=12)

    def test_identity_fold_determinism(self):
        for i in range(96):
            self.assertEqual(fold("wse-index",i),fold("wse-index",i))
        self.assertEqual(len({fold("wse-index",i) for i in range(96)}),5)

    def test_comay_source_only_regex(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            r=root/"script"
            r.write_text('responses <- read.csv("data.csv")\nload("other.rda")\n')
            manifest={"file_metadata":[{"extension":".r","public_file_id":"abcde","size":r.stat().st_size,"sha256":"a"*64},
                        {"extension":".csv","public_file_id":"fghij","size":100,"sha256":"b"*64}]}
            with patch("grammar_candidate_audit.download",return_value=(r,{})) as dl:
                out=comay_sources(root,manifest)
                self.assertEqual(dl.call_count,1)
                self.assertEqual(len(out["source_files"][0]["source_lines"]),2)
                self.assertFalse(out["response_files_opened"])

if __name__=="__main__":
    unittest.main()
