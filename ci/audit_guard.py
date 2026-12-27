"""Public hosted response audit only. Validate the reviewed inputs and regression roster.

No discovery in the experimental checkout, automatic dispatch, retries or interpretation.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
from time import monotonic_ns

BASE = Path("experiments/canonical-skeleton")
PINS = Path("ci/response-audit-inputs.txt")
TESTS = Path("ci/response-audit-tests.txt")
WORKFLOW = Path(".github/workflows/response-audit.yml")
REQUEST = BASE/"response-audit-request.json"
BOOTSTRAP = "75a7570c6a2f9cec9911a9e95701c61c7a708d83"
COLLECTIVE = ("collective_starts","collective_transaction","verify_collective_transaction",
              "verify_turn_pixels","stability_evidence","live_targets")
PLANS = {"collective-four":COLLECTIVE,"placement-coverage":("placement_coverage",),
         "shared-purchases":("purchase_study",),"sealed-recovery":("sealed_recovery",),
         "repair-targets":("repair_study",)}
STAGES = tuple(dict.fromkeys(s for plan in PLANS.values() for s in plan))


def require(test,why):
    if not test:
        raise ValueError(why)


def parse_pins(body):
    names = []
    for line in body.splitlines():
        match = re.fullmatch(r"[0-9a-f]{40}  ([A-Za-z0-9_./-]+)",line)
        require(match,"invalid input line")
        name = match[1]
        require(str(Path(name))==name and not Path(name).is_absolute()
                and ".." not in Path(name).parts,"invalid input path")
        names.append(name)
    require(names and names==sorted(set(names)),"duplicate or unordered input")
    return set(names)


def roster(body):
    names = body.splitlines()
    require(names and all(re.fullmatch(r"test_\w+\.\w+\.test_\w+",name) for name in names),
            "malformed regression roster")
    require(len(names)==len(set(names)),"duplicate regression")
    return names


def coverage(names,previous,changed,files,tests,prior_tests):
    required = previous | changed | files | {str(BASE/(s+".py")) for s in STAGES}
    required |= {str(BASE/(t.split(".")[0]+".py")) for t in tests}
    missing = sorted(required-names-{str(WORKFLOW),str(PINS)})
    require(not missing,("unpinned source or lost input",missing))
    require(set(prior_tests)<=set(tests),("dropped regression",sorted(set(prior_tests)-set(tests))))


def git(*args):
    return subprocess.check_output(["git",*args],text=True).rstrip("\n")


def inventory():
    names = parse_pins(PINS.read_text())
    previous = parse_pins(git("show","HEAD^^:"+str(PINS)))
    changed = set(git("diff","--name-only","--no-renames","HEAD^^","HEAD^").splitlines())
    files = {str(p) for p in BASE.glob("*.py")}
    tests = roster(TESTS.read_text())
    root = git("rev-parse","HEAD^^")
    if root==BOOTSTRAP:
        log = BASE/"results/joint-response/response-audit-20261227-41/tests.log"
        validate_log(log.read_text(),tests[:359])
        prior = tests[:359]
    else:
        prior = roster(git("show","HEAD^^:"+str(TESTS)))
    coverage(names,previous,changed,files,tests,prior)
    for name in sorted(names|set(map(str,(WORKFLOW,PINS,REQUEST)))):
        path = Path(name)
        require(path.resolve()==path.absolute() and path.is_file(),("irregular input",name))
        print(sha256(path.read_bytes()).hexdigest()+"  "+name)


def validate_log(body,tests):
    lines = body.splitlines()
    actual = []
    for line in lines:
        if line.startswith("test"):
            match = re.fullmatch(r"(\w+) \((test_\w+\.\w+\.\1)\) \.\.\. ok",line)
            require(match,("unsuccessful or ambiguous regression",line[:150]))
            actual.append(match[2])
    require(sorted(actual)==sorted(tests),("regression coverage",len(actual),len(tests),
             sorted(set(tests)-set(actual)),sorted(set(actual)-set(tests))))
    require(lines[-1:]==["OK"] and any(line.startswith(f"Ran {len(tests)} tests in ")
            for line in lines),"missing successful regression summary")


def record(root,stage,event,**data):
    with (root/"progress.jsonl").open("a") as f:
        print(json.dumps(dict(stage=stage,event=event,ns=monotonic_ns(),**data),
                         sort_keys=True,allow_nan=False),file=f)


def timed(root,stage,args,**streams):
    record(root,stage,"start")
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = subprocess.run([sys.executable,*args],**streams)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    record(root,stage,"end",code=result.returncode,
           user=after.ru_utime-before.ru_utime,system=after.ru_stime-before.ru_stime,
           child_peak_KiB_to_date=after.ru_maxrss)
    result.check_returncode()


def regress(root):
    tests = roster(TESTS.read_text())
    modules = list(dict.fromkeys(name.split(".")[0] for name in tests))
    target = root/"tests.log"
    with target.open("x") as f:
        timed(root,"regressions",["-m","unittest",*modules,"-v"],
              stdout=f,stderr=subprocess.STDOUT)
    validate_log(target.read_text(),tests)
    record(root,"coverage","verified",modules=len(modules),cases=len(tests),
           roster=sha256(TESTS.read_bytes()).hexdigest())


def schedule(request,root):
    require(set(request)=={"id","mode","schema","source_commit","protected"}
            and request["id"]==root.name and root.parent==BASE/"results/joint-response"
            and request["mode"] in PLANS and request["schema"]==1
            and request["protected"]=="never_read","unrecognized plan")
    return PLANS[request["mode"]]


def experiment(root,plan=COLLECTIVE):
    events = [json.loads(line) for line in (root/"progress.jsonl").read_text().splitlines()]
    require([(r["stage"],r["event"]) for r in events]==[
            ("regressions","start"),("regressions","end"),("coverage","verified")]
            and events[1]["code"]==0 and events[-1]["roster"]==sha256(TESTS.read_bytes()).hexdigest(),
            "missing successful pre-draw record or already started")
    validate_log((root/"tests.log").read_text(),roster(TESTS.read_text()))
    require(plan in PLANS.values(),"unreviewed stages")
    for stage in plan:
        timed(root,stage,[str(BASE/(stage+".py")),str(root)])


if __name__=="__main__":
    require(__debug__,"optimized interpreter")
    if sys.argv[1:]==["inventory"]:
        inventory()
    else:
        mode,directory = sys.argv[1:]
        target = Path(directory)
        plan = schedule(json.loads(REQUEST.read_text()),target)
        if mode=="regress":
            regress(target)
        else:
            require(mode=="experiment","command")
            experiment(target,plan)
