import unittest
import numpy as np
import native_diagnostic as d

class NativeDiagnostic(unittest.TestCase):
    def setUp(self):
        a=np.zeros((3,24,24))
        a[0,5:18,6:9]=1
        a[1,5:8,6:18]=1
        a[2,5:18,6:9]=1
        a[2,14:17,9:16]=1
        self.a=a
    def test_identical_and_duplicate(self):
        a=self.a.copy();a[2]=a[0]
        z=d.row_summary(d.pixel(a,a),"abc")
        self.assertEqual(z["nonpositive"],2)
        self.assertEqual(z["rows"][0]["rival"],"c")
    def test_shift_specificity(self):
        a=self.a
        q=d.shifted(a,0,1)
        self.assertGreater(d.pixel(q,a).diagonal().min(),0)
        np.testing.assert_allclose(d.displacement(q,a).diagonal(),0,atol=1e-12)
    def test_contrast(self):
        a=self.a
        np.testing.assert_allclose(d.optical(a*.5,a),d.optical(a,a),atol=1e-12)
        self.assertGreater(d.pixel(a*.5,a).diagonal().min(),0)
    def test_blank_unavailable(self):
        a=self.a.copy();a[0]=0
        z=d.row_summary(d.optical(a,a),"abc")
        self.assertEqual(z["complete_rows"],0)
    def test_sequence_common_flank(self):
        a=self.a
        strip,crop=d.sequence(a,a[1],18)
        self.assertEqual(strip.shape,(3,24,60))
        self.assertEqual(crop.shape,(3,24,18))
        self.assertLess(d.pixel(strip,strip)[0,2],d.pixel(a,a)[0,2])
    def test_clean_optical(self):
        a=np.tile(self.a,(12,1,1))
        self.assertLess(d.parity(a,d.optical(a,a)),5e-5)
    def test_connector_certificate(self):
        cert=d.connector_certificate()
        self.assertEqual(cert["numeric_values"],1134)
        self.assertEqual(cert["maximum_absolute_error"],0)
        self.assertGreater(cert["hosted_failure"]["maximum_absolute_error"],cert["tolerance"])
    def test_structural_empty(self):
        q=self.a.copy();q[0]=0
        for z in d.structural(q,self.a).values():
            self.assertTrue(np.isnan(z[0]).all())

if __name__=="__main__": unittest.main()
