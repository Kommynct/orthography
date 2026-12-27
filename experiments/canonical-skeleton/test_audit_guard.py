"""Synthetic control records only. No activations, observer calls or workflow operations."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
from subprocess import CompletedProcess,CalledProcessError
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

spec = spec_from_file_location("audit_guard",Path(__file__).resolve().parents[2]/"ci/audit_guard.py")
guard = module_from_spec(spec)
spec.loader.exec_module(guard)


class Guard(TestCase):
    tests = ["test_family.Case.test_alpha","test_family.Case.test_beta"]
    good = ("test_alpha (test_family.Case.test_alpha) ... ok\n"
            "test_beta (test_family.Case.test_beta) ... ok\n"
            "\n----------------------------------------------------------------------\n"
            "Ran 2 tests in 0.01s\n\nOK\n")

    def test_exact_coverage_before_draw(self):
        guard.validate_log(self.good,self.tests)
        self.assertEqual(guard.roster("\n".join(self.tests)),self.tests)
        self.assertRaises(ValueError,guard.roster,"\n".join(self.tests*2))
        for log in [self.good.replace("beta","alpha"),self.good.replace("Case","Trial"),
                    self.good.replace(" ... ok"," ... skipped"),self.good.replace("OK",""),
                    self.good.replace("Ran 2","Ran 1"),self.good.split("\n",1)[1]]:
            self.assertRaises(ValueError,guard.validate_log,log,self.tests)

    def test_missing_inputs_older_tests_and_duplicate_pins(self):
        root = guard.BASE
        items = {str(root/(k+".py")) for k in (*guard.STAGES,"test_family","extra")}
        items.add("prior.txt")
        body = "".join("0"*40+"  "+p+"\n" for p in sorted(items))
        self.assertEqual(guard.parse_pins(body),items)
        self.assertRaises(ValueError,guard.parse_pins,body+body)
        self.assertRaises(ValueError,guard.parse_pins,"0"*40+"  ../a\n")
        def check(s,prior=self.tests):
            guard.coverage(s,{"prior.txt"},{str(guard.WORKFLOW),str(guard.PINS)},
                           {str(root/"extra.py")},self.tests,prior)
        check(items)
        for p in items:
            self.assertRaises(ValueError,check,items-{p})
        self.assertRaises(ValueError,check,items,["test_former.Case.test_other"])

    def test_plan_scope_and_no_draw_in_archive_mode(self):
        folder = guard.BASE/"results/joint-response/example"
        request = dict(id="example",schema=1,source_commit="a"*40,protected="never_read",
                       mode="placement-coverage")
        self.assertEqual(guard.schedule(request,folder),("placement_coverage",))
        self.assertEqual(guard.schedule(dict(request,mode="shared-purchases"),folder),("purchase_study",))
        self.assertEqual(guard.schedule(dict(request,mode="collective-four"),folder),guard.COLLECTIVE)
        for change in [dict(id="wrong"),dict(mode="other"),dict(protected="read"),dict(extra=True)]:
            self.assertRaises(ValueError,guard.schedule,dict(request,**change),folder)
        self.assertRaises(ValueError,guard.schedule,request,Path("example"))

    def test_stop_on_missing_evidence_failure_or_repeat(self):
        with TemporaryDirectory() as tmp,patch.object(guard.subprocess,"run") as proc:
            out = Path(tmp)
            roster = out/"roster"
            roster.write_text("\n".join(self.tests))
            with patch.object(guard,"TESTS",roster):
                guard.record(out,"regressions","start")
                self.assertRaises(ValueError,guard.experiment,out)
                proc.assert_not_called()
                guard.record(out,"regressions","end",code=0)
                guard.record(out,"coverage","verified",
                             roster=guard.sha256(roster.read_bytes()).hexdigest())
                (out/"tests.log").write_text(self.good)
                proc.return_value = CompletedProcess([],2)
                self.assertRaises(CalledProcessError,guard.experiment,out)
                self.assertRaises(ValueError,guard.experiment,out)
                proc.assert_called_once()
