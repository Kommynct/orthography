import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from aligned_source import project,safe_path,checkpoint,git_blob
class Source(unittest.TestCase):
    def test_design_only(self):
        b=b"subj,session,trial,rt,object_response,category,condition,imagename\ns,session-1,1,UNREAD,UNREAD,cat,NaN,cat.png\n"
        self.assertEqual(project(b),[("session-1","1","cat.png","cat","NaN")])
    def test_unsafe_path(self):
        with self.assertRaises(ValueError):safe_path("../x")
    def test_checkpoint_metadata(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"weights.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("adapter/adapter_config.json",json.dumps({"r":8,"lora_alpha":16}))
                z.writestr("weights.pth",b"not executable")
            a=checkpoint(p)
            self.assertFalse(a["weights_loaded"]);self.assertEqual(a["adapter_configs"][0]["r"],8)
    def test_git_hash(self):
        self.assertEqual(git_blob(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
