import unittest
from novel_choice_source import candidates

class CandidateTest(unittest.TestCase):
    def test_bounded_and_hash_required(self):
        valid={"extension":".csv","size":100,"public_file_id":"abcde","sha256":"a"*64,"role_hints":["trial"]}
        files=[dict(valid,public_file_id=f"x{i:04d}") for i in range(20)]
        files += [dict(valid,sha256=None),dict(valid,size=25_000_001),dict(valid,extension=".mat")]
        self.assertEqual(len(candidates({"files":files})),8)
        self.assertTrue(all(m["sha256"] for m in candidates({"files":files})))

    def test_role_priority(self):
        base={"extension":".csv","size":100,"sha256":"a"*64,"role_hints":[]}
        files=[dict(base,public_file_id=f"x{i:04d}") for i in range(12)]
        files.append(dict(base,public_file_id="zzzzz",role_hints=["response","trial"],size=200))
        self.assertEqual(candidates({"files":files})[0]["public_file_id"],"zzzzz")
