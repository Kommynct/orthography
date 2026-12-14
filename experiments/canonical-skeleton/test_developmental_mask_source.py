import copy
import json
import unittest
from developmental_mask_source import PRIOR,manifest,inspect,select_scripts,INDEXED,SCRIPTS,NODE

class DevelopmentalMaskSourceTest(unittest.TestCase):
    def setUp(self):
        self.prior=json.loads(PRIOR.read_bytes())
        self.pins=manifest(self.prior)
        self.inventory={"complete":True,"outcomes_read":False,"files":[
            {"public_file_id":k,"extension":v,"sha256":self.pins[k]["sha256_versions"][0],"size":100,"node":NODE}
            for k,v in INDEXED.items()]}
    def test_exact_prior(self):
        self.assertEqual(set(self.pins),set(INDEXED))
        bad=copy.deepcopy(self.prior)
        bad["protected_outcomes_read"]=True
        with self.assertRaises(ValueError): manifest(bad)
    def test_select_only_static_scripts(self):
        self.assertEqual(tuple(f["public_file_id"] for f in select_scripts(self.inventory,self.pins)),SCRIPTS)
    def test_wrong_file_or_hash(self):
        bad=copy.deepcopy(self.inventory)
        bad["files"][1]["sha256"]="0"*64
        with self.assertRaises(ValueError): select_scripts(bad,self.pins)
        bad=copy.deepcopy(self.inventory)
        bad["files"][1]["extension"]=".csv"
        with self.assertRaises(ValueError): select_scripts(bad,self.pins)
    def test_incomplete_no_script(self):
        self.inventory["complete"]=False
        with self.assertRaises(ValueError): select_scripts(self.inventory,self.pins)
    def test_ledger_stops_before_fetch(self):
        def denied(*a): self.fail("unexpected metadata or source request")
        r=inspect(self.prior,["source r4uyx already recorded"],fetch=denied,probe=denied)
        self.assertEqual(r["decision"],"possible_prior_exposure_no_payload")
        self.assertFalse(r["participant_payloads_downloaded"])
        self.assertFalse(r["independent_qualified"])
