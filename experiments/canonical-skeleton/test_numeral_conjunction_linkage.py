import io
import unittest
import numpy as np
from scipy.io import savemat
from numeral_conjunction_linkage import manifest,mat_metadata,code_linkage,documentation

class Linkage(unittest.TestCase):
    def test_manifest(self):
        files,z=manifest()
        self.assertEqual(len(files),12)
        self.assertEqual(sum(f["extension"]==".mat" for f in files),4)
        self.assertEqual(z["file_count"],59)

    def test_mat_headers(self):
        b=io.BytesIO()
        savemat(b,{"response":np.array([[123456789,987654321]]),"stim":np.zeros((3,4,9))},do_compression=True)
        r=mat_metadata(b.getvalue())
        self.assertEqual(r,[{"name":"response","shape":[1,2],"class":"int64"},{"name":"stim","shape":[3,4,9],"class":"double"}])
        self.assertNotIn("123456789",str(r))
        self.assertNotIn("987654321",str(r))

    def test_source_code(self):
        raw=b"Stim = load('StimArray.mat'); % PRIVATE.response\nresponse = data(:,3);\nload('SECRET.csv');\n"
        r=code_linkage(raw,"s_StimArray.m")
        self.assertIn("StimArray.mat",str(r))
        self.assertNotIn("PRIVATE",str(r))
        self.assertNotIn("SECRET",str(r))
        self.assertFalse(r["source_executed"])

    def test_docs(self):
        r=documentation(b"column 1: target\ncolumn 2: choice\n123 45 67\nData /home/PRIVATE\n")
        self.assertEqual(len(r["schema_documentation"]),2)
        self.assertNotIn("PRIVATE",str(r))
        self.assertNotIn("123",str(r))
