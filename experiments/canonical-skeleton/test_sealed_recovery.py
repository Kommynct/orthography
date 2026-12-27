"""Only fabricated records. No measured archive is opened by this test."""
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from response_audit import save
import sealed_recovery as recovery
from test_audit_guard import guard


class Recovery(TestCase):
    def test_only_archived_plan(self):
        request = dict(schema=1,id="unique",source_commit="d"*40,
                       protected="never_read",mode="sealed-recovery")
        folder = guard.BASE/"results/joint-response/unique"
        self.assertEqual(guard.schedule(request,folder),("sealed_recovery",))
        self.assertTrue(set(guard.COLLECTIVE).isdisjoint(guard.schedule(request,folder)))
        self.assertRaises(ValueError,guard.schedule,dict(request,protected="other"),folder)
        self.assertRaises(ValueError,guard.schedule,request,folder.parent/"stale")

    def test_bound_manifest_and_each_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = b"sealed file"
            (root/"a").write_bytes(data)
            digest = sha256(data).hexdigest()
            line = digest+"  a"
            raw = (line+"\n").encode()
            (root/"SHA256SUMS").write_bytes(raw)
            blob = sha1(f"blob {len(raw)}".encode()+b"\0"+raw).hexdigest()
            plan = dict(files=1,manifest_blob=blob,committed={"a":digest})
            self.assertEqual(recovery.original(root,plan),{"a":digest})
            for change in (dict(files=2),dict(manifest_blob="e"*40),dict(committed={"a":"0"*64})):
                self.assertRaises(AssertionError,recovery.original,root,dict(plan,**change))
            (root/"a").write_bytes(b"changed")
            self.assertRaises(AssertionError,recovery.original,root,plan)
            for names in ([line,line],[line+" name"],[line[:66]+"../a"],[line[:66]+"/x"]):
                self.assertRaises(AssertionError,recovery.checksums,names,len(names))

    def test_parity_ignores_timing_but_protects_coverage_and_values(self):
        with TemporaryDirectory() as tmp:
            old,new = (Path(tmp)/s for s in ("old","new"))
            def write(root,key,value=.72):
                np.savez_compressed(root/key/"crossings.npz",covered=np.array([False,True]),
                                    partial=np.array([np.nan,value]))
            for i,r in enumerate((old,new)):
                for arm in "ABCP":
                    (r/arm).mkdir(parents=True)
                    write(r,arm)
                    save(r/arm/"stability.json",dict(seconds=i,peak_KiB=31+i,submitted=[4,1,6,3]))
            recovery.parity(old,new)
            write(new,"B",.720000000000001)
            self.assertRaises(AssertionError,recovery.parity,old,new)
            write(new,"B")
            save(new/"A"/"stability.json",dict(seconds=2,peak_KiB=41,submitted=[0,1,6,3]))
            self.assertRaises(AssertionError,recovery.parity,old,new)
