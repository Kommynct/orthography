import unittest
from public_recognition_followup import allowed,migrated,XIE_SHARES

class Followup(unittest.TestCase):
    def test_exact_migration(self):
        for u in XIE_SHARES:
            target=migrated(u)
            token=u.rsplit("/",1)[-1]
            self.assertEqual(target,"https://figshare.le.ac.uk/s/"+token)
            self.assertTrue(allowed(target,token))
            for path in ("https://example.com/s/"+token,target+"?view_only=private",
                         "https://figshare.le.ac.uk/files/123",target+"/download",
                         "https://figshare.le.ac.uk/s/00000000000000000000"):
                self.assertFalse(allowed(path,token))
        with self.assertRaises(ValueError):
            migrated("https://example.com/")
