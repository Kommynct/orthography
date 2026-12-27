"""Freshly re-render the answer and trials, check their bindings and adjudicate separately."""
from hashlib import sha256
import os
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import a, d, q, t
import opportunity_observations as obs
from recovery_input import read_start
from recovery_task import NAMES, ROOT, eligible, load_plan, seal
from response_audit import read, save
import verify_mixed_access as signed
import verify_opportunity as v


def effects(item):
    """Verify that both discarded signs actually altered the start."""
    state = item["s"]
    plain = q.f.State(state.graph,precision=state.precision)
    shapes = [*d.envelope(plain),plain.region(.0025),plain.region(q.v.FINE_TOL)]
    differences = [[x.difference(y).area,y.difference(x).area]
                   for x,y in zip(signed.shapes(item),shapes,strict=True)]
    return differences


def reference_edit(groups,checks):
    edit = v.edge_check(groups,checks)
    edit["signs"] = effects(groups[0][0])
    edit["confirmed"] &= min(map(min,edit["signs"]))>0
    return edit


def restart_reference(out):
    plan = load_plan(out)
    def observe(group):
        name = group[0]["record"]["operation"]
        return obs.guards(group,[
            [[(12.+np.asarray(p)).tolist(),bool(flag==(name=="end"))] for p,flag in slot["switches"]]
            for slot in plan["slots"]])
    def program(group,h):
        signed.prescribed(plan,group,7*h)
    v.audit.restart(out/"reference",program=program,observe=observe,validate=v.inspect,
                    edit_check=reference_edit)


def verify_reference(out):
    folder = out/"reference"
    assert load_plan(out)["spec"]["radius_step"]==2.**-28
    v.directional(folder,True)
    v.audit.verify(folder,validate=v.inspect,reuse=84)
    proof = read(folder/"restart.json")["edit"]
    assert proof["confirmed"]==(not proof["missing"] and min(map(min,proof["signs"]))>0 and
           all(r["area_delta"]>0 and r["envelopes_agree"] and r["export_agrees"] for r in proof["physical"])
           and read(folder/"start-guards.json")["regions"][0]!=read(folder/"end-guards.json")["regions"][0])


def check_selection(folder,data,answer):
    evidence = read(folder/"observations.json")
    assert evidence["offsets"]==[[0.,0.],[24/112/3,-24/112/4],[-24/112/3,24/112/4]]
    site = answer["slot"]
    records,decision = evidence["records"],answer["selection"]
    assert decision["others"]==[k for k in range(4) if k!=site]
    assert decision["order"]==[[c,h] for c in range(7) for h in range(1 if not c else 3)]
    pool = answer["pool"]
    assert len(pool)==5 and len(set(p["probe"] for p in pool))==5
    assert pool[0]["probe"]==answer["history"][-1]
    ranks,views = [],[]
    with np.load(folder/"pixels.npz",allow_pickle=False) as pixels:
        for i,(candidate,item,rows) in enumerate(zip(pool,records,decision["scores"],strict=True)):
            assert len(rows)==19 and len(item["paths"])==3
            assert pixels[f"ink_{i}"].shape==(3,112,112)
            masks = pixels[f"masks_{i}"]
            assert masks.shape==(3,3,2,64,64)
            clouds = item["clouds"]
            assert len(clouds)==7 and len(clouds[0])==1
            for j in range(6):
                for k in range(3):
                    assert np.array_equal(clouds[j+1][k],np.argwhere(masks[k,j//2,j%2])[:,::-1])
            veto = bool(item["physical"]["bad"] or item["physical"]["legacy"])
            assert veto==item["veto"]
            values = np.asarray([z["directed"] for z in rows])
            assert values.shape==(19,3,2) and np.isfinite(values).all()
            for key,lo,hi in (("indices",0,1199),("ties",1,1200)):
                field = np.asarray([z[key] for z in rows])
                assert field.shape==values.shape and lo<=field.min()<=field.max()<=hi
            initial = answer["tape"][candidate["probe"]]["predicted"][::7]
            assert np.max(abs(values[0].max(1)-initial))<=1e-12
            ranks.append([veto,float(values.max())])
            views.append(dict(clouds=clouds,veto=veto))
    assert ranks==decision["ranks"]
    k = min(range(len(pool)),key=lambda i:ranks[i])
    assert k==decision["selected"] and pool[k]["program"]==answer["attempt"]
    assert pool[k]["curvature"]==answer["curvatures"]
    for label in ("controls","generated-axes","raw-controls","minimized-controls"):
        assert (folder/(label+".png")).stat().st_size>0
    return dict(site=site,maps=data["maps"],pairs=data["pairs"],views=views)


def sealed(out):
    plan = load_plan(out)
    order = plan["order"]
    assert read(out/"commitment.json")==seal(out)
    data = read_start(out/"reference",order)
    assert t.f.wire(data)==t.f.wire(read(out/"inputs.json"))
    source = (ROOT/"recovery_method.py").read_text()+"\n"+(ROOT/"path_response.py").read_text()
    answers = {}
    for name in NAMES[1:]:
        first = read(out/(name+"-answer.json"))
        run = first["worker"]
        replay = read(out/(name+"-replay.json"))
        def validate(label,method,payload):
            wire = t.f.wire([method,payload]).encode()
            for batch in (run,replay):
                record = batch[label]
                assert record["payload_sha256"]==sha256(wire).hexdigest()
                assert record["method_sha256"]==sha256(method.encode()).hexdigest()
                assert record["payload_bytes"]==len(wire) and 0<record["seconds"]<=batch["seconds"]<=45
                assert record["filter_checks"]==["checkout","directory","process","socket"]
        validate("generate",source,dict(data,policy=name))
        proposal = answers[name] = first["answer"]
        if proposal["attempt"] is None:
            assert proposal["reason"]
            continue
        slot = proposal["slot"]
        assert order[slot]==0 and proposal["policy"]==name
        assert proposal["transforms"]==1200
        dim = proposal["rank"]
        assert dim==8 and proposal["screened"]==len(proposal["tape"])==1+6*dim
        assert len(proposal["order"])==len(proposal["included"])==21
        assert sorted(proposal["order"])==[[i,c] for i in range(4) if i!=slot for c in range(7)]
        assert all(proposal["included"])
        assert proposal["history"][0]==0 and len(proposal["history"])==4
        payload = check_selection(out/name,data,proposal)
        validate("rank",source+"\npropose = choose\n",payload)
        for j,(old,new) in enumerate(zip(proposal["history"],proposal["history"][1:])):
            trials = range(1+j*2*dim,1+(j+1)*2*dim)
            assert new==min([old,*trials],key=lambda h:proposal["tape"][h]["value"])
    return answers


def trial_edits(groups,checks):
    start = checks[0]
    offset = 0
    result = {}
    signs = effects(groups[0][0])
    assert min(map(min,signs))>0
    for name,group,guard in zip(NAMES[1:],groups[1:],checks[1:],strict=True):
        n = len(guard["switches"][0])
        if n==0:
            assert t.snapshot(groups[0])==t.snapshot(group)
            result[name] = dict(confirmed=False,abstain=True)
            continue
        assert n==3
        first = dict(start,switches=[start["switches"][0][offset:offset+3],[],[],[]])
        offset += 3
        edit = v.edge_check([groups[0],group],[first,guard])
        result[name] = dict(edit,signs=signs,abstain=False)
    assert offset==len(start["switches"][0])
    return result


def restart(out):
    if not eligible(out):
        return
    answers = sealed(out)
    start = read(out/"reference/start.json")
    declarations = read(out/"switches.json")
    def program(group,h):
        assert v.prior.saved([x["record"] for x in group[1:]])==v.prior.saved(start[1:])
        if h==0 or answers[NAMES[h]]["attempt"] is None:
            assert t.snapshot(group)==v.prior.saved(start)
            return
        trial = answers[NAMES[h]]["attempt"]
        state = group[0]["s"]
        assert state.precision==1e-9 and trial["added"]==trial["cut"]==""
        assert state.added.is_empty and state.cut.is_empty
        graph = state.graph
        assert graph.nodes.tolist()==trial["nodes"] and list(map(list,graph.edges))==trial["edges"]
        assert [p.tolist() for p,r in a.curves(graph)]==trial["controls"]
        answer = answers[NAMES[h]]
        index = answer["selection"]["selected"]
        folder = out/NAMES[h]
        record = read(folder/"observations.json")["records"][index]
        assert group[0]["record"]["path"]==record["paths"][0]
        assert a.axis_points(graph).tolist()==record["clouds"][0][0]
        with np.load(folder/"pixels.npz",allow_pickle=False) as saved:
            assert saved[f"ink_{index}"][0].tobytes()==group[0]["d"]["ink"].tobytes()
            assert np.array_equal(saved[f"masks_{index}"][0],group[0]["d"]["stages"])
        assert len(graph.edges)==len(graph.nodes) and len(declarations[NAMES[h]][0])==3
    def observe(group):
        return obs.guards(group,declarations[group[0]["record"]["operation"]])
    v.audit.restart(out/"trials",program=program,observe=observe,validate=v.inspect,
                    edit_check=trial_edits,names=NAMES)


def conclude(folder,answers,proof,control,x,y):
    assert read(folder.parent/"reference/verification.json")["decision"]["replace"]
    for name,status in answers.items():
        if proof["edit"][name]["abstain"]:
            assert not status["progress"] and not status["replace"]
    expected = dict(repairs=[n for n in answers if answers[n]["replace"]],
                    progress=[n for n in answers if answers[n]["progress"]])
    assert expected==control["decision"]
    return expected


def verify(out):
    plan = load_plan(out)
    reference = read(out/"reference/verification.json")
    assert reference["verified"] and reference["rows"]==78420
    result = dict(reference=reference["decision"],tested=eligible(out),repairs=[],progress=[])
    rows = reference["rows"]
    reuse = 84
    if eligible(out):
        sealed(out)
        folder = out/"trials"
        trial_reuse = 2*3*28
        reuse += trial_reuse
        v.directional(folder,True,variants=NAMES)
        v.audit.verify(folder,validate=v.inspect,names=NAMES,conclude=conclude,reuse=trial_reuse)
        proof = read(folder/"verification.json")
        assert proof["verified"] and proof["rows"]==117630
        rows += proof["rows"]
        result.update(proof["decision"])
        with (np.load(out/"reference/full.npz",allow_pickle=False) as f,
              np.load(folder/"full.npz",allow_pickle=False) as g):
            parity = {}
            for k in ("values","directed"):
                old,new = f[k][::2],g[k][::3]
                parity[k] = v.audit.compare(old,new)
                assert np.array_equal(old>.74,new>.74)
            for k in ("choices","tie_counts"):
                parity[k] = int((f[k][::2]!=g[k][::3]).sum())
            for k in ("values","directed","choices","tie_counts","transform","reverse"):
                assert f[k][::2].tobytes()==g[k][::3].tobytes(), "public reduction drift "+k
            save(out/"starting-parity.json",parity)
        from recovery_prediction import compare
        compare(out)
    else:
        assert not (out/"trials").exists() and not list(out.glob("*-answer.json"))
    info = dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
                source=read(ROOT/"response-audit-request.json")["source_commit"],
                rows=rows,reused_placements=reuse,decision=result)
    save(out/"summary.json",info)
    save(out/"verification.json",dict(verified=True,rows=rows,directional_maxima=2*rows,
         confirmed_winners=2*rows,decision=result))


if __name__=="__main__":
    modes = {f.__name__:f for f in (restart_reference,verify_reference,restart,verify)}
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in modes:
        raise ValueError("verification mode")
    modes[sys.argv[2]](Path(sys.argv[1]))
