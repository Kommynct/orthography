import tempfile
import unittest
from pathlib import Path
from hobj_design import project

class HOBJDesign(unittest.TestCase):
    def test_oneshot_phase(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"behavior.csv"
            assets={"a":{"manifest_id":"m","category":"A","transformation":"original"},
                    "b":{"manifest_id":"m","category":"B","transformation":"blur"}}
            rows=["trial,assignment_id,slot,worker_id,subtask,image_id,trial_type,stimulus_duration_msec,perf,timed_out,reaction_time_msec"]
            for i in range(20):
                key="a" if i<10 or i in (14,19) else "b"
                rows.append(f'{i},session,0,reader,"A,B",{key},test,100,secret,private,secret')
            p.write_text("\n".join(rows)+"\n")
            r,g,w,s=project(p,"oneshot",assets,{"a":0,"b":1})
            self.assertEqual(s["session_checks"]["exact_20_trial_sessions"],1)
            self.assertEqual(s["session_checks"]["declared_pair_matched_sessions"],1)
            self.assertNotIn("phase_asset_mismatch_rows",s["session_checks"])
            self.assertNotIn("secret",str(s))
            self.assertNotIn("reader",str(s))
    def test_highvar_probe(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"behavior.csv"
            assets={f"a{i}":{"manifest_id":"m","category":"A" if i%2 else "B"} for i in range(100)}
            assets["probe"]={"manifest_id":"catch"}
            rows=["trial,assignment_id,worker_id,subtask,image_id,trial_type,stimulus_duration_msec,perf"]
            rows.extend(f'{i},session,reader,"A,B",a{i},test,100,secret' for i in range(100))
            rows.append('100,session,reader,"A,B",probe,probe,100,secret')
            p.write_text("\n".join(rows)+"\n")
            r,g,w,s=project(p,"highvar",assets,{k:i for i,k in enumerate(assets)})
            self.assertEqual(s["session_checks"]["100_nonprobe_sessions"],1)
            self.assertEqual(s["session_checks"]["two_category_sessions"],1)
            self.assertEqual(s["counts"]["matched_image_rows"],101)
