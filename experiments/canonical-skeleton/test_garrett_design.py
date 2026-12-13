import io
import unittest
from unittest.mock import patch
import numpy as np
from scipy.io import savemat
import garrett_design as g

class Design(unittest.TestCase):
    def test_manifest(self):
        data,other,header=g.manifest()
        self.assertEqual(len(data),88)
        self.assertEqual(len(other),5)
        self.assertEqual(len(header),26)
        self.assertFalse(set(g.FIELDS)&g.DENIED)
        self.assertEqual(set(header),set(g.FIELDS)|g.DENIED)
        self.assertIn('SessionTested',g.DENIED)

    def test_projection(self):
        _,_,header=g.manifest()
        fields={k:"UNREAD_OUTCOME" for k in header}
        fields.update(dict(zip(g.NUMERIC_FIELDS,["1","2","1","1","1","9",".1","2","200","100","2000"])))
        fields.update(WheelOrder="[9 8 7 6 5 4 3 2 1]",NoiseMuSigma="[0 .125]",ParticipantID="SECRET_ID",LanuageTested="Thai",NativeLanuage="English")
        h=",".join(header)
        row=",".join(fields[k] for k in header)
        raw=(h+"\n"+row+"\n").encode()
        with patch.object(g,"HEADER_SHA",g.digest(h.encode())):
            a,key,lang,cohort,s=g.project(raw,header)
        self.assertEqual(a.shape,(1,23))
        self.assertEqual(key,(1,"SECRET_ID"))
        self.assertEqual(s["wheel_unresolved"],0)
        self.assertEqual(s["noise_unresolved"],0)
        self.assertEqual(s["participant_outcomes_interpreted"],0)
        self.assertNotIn("UNREAD_OUTCOME",str((a,s)))

    def test_geometry(self):
        cells=np.empty((1,9),dtype=object)
        for i in range(9):
            m=np.zeros((221,221));m[10:20,10+i:20+i]=.1;cells[0,i]=m
        b=io.BytesIO();savemat(b,{"imgarray":cells},do_compression=True)
        masks,meta=g.original(b.getvalue(),(1,9))
        self.assertEqual(masks.shape,(1,9,221,221))
        self.assertEqual(meta[0][0]["foreground_pixels"],100)
        op,pix=g.prescore(masks[0])
        self.assertEqual(op.shape,(9,9))
        self.assertTrue(np.allclose(np.diag(pix),0))

    def test_program(self):
        self.assertEqual(g.program(b"fn = {'Dots','Arabic','Chinese','Thai'};","7zgtb")["family_order"],["dots","arabic","chinese","thai"])
        self.assertEqual(g.program(b"PracRowEnd = find(Data.raw(:,4)==0,1,'last');","3y27s")["practice_boundary"],"last")
