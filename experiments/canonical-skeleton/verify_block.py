"""Decode the supplied factorial and the sealed edits independently of construction."""
from functools import partial
from hashlib import sha256
import os
from pathlib import Path
import sys

import numpy as np

from feasibility_observations import a, q, t
import opportunity_observations as obs
from recovery_input import read_start
from recovery_task import ROOT, block_plan, block_ready, block_seal
from response_audit import read, save
import verify_opportunity as v
import verify_signed_block as layers


def hidden_observer(group,*,plan):
    plain = list(group)
    if group[0]["record"]["operation"][0]=="0":
        layers.original(plan,group[0])
        s = group[0]["s"]
        plain[0] = dict(group[0],s=q.f.State(s.graph,precision=s.precision))
    return obs.guards(group,v.intended(plain,plan))


def restart_reference(out):
    v.prior.restart(out/"reference",measure_guards=partial(hidden_observer,plan=block_plan(out)),
                    inspect=v.inspect,confirm=v.confirm,parallel=True)


def audit(folder):
    v.directional(folder,False)
    assert folder.name in ("reference","trials")
    v.prior.verify(folder,inspect=v.inspect,require_direction=True,protect_source=True,
                   reuse=396 if folder.name=="reference" else 462)
    proof = read(folder/"restart.json")
    assert proof["parallel"] and proof["independent"]["requests"]==3184
    control = read(folder/"control.json")
    for i,key in enumerate(["10","01"]):
        delta = proof["edits"][key]
        initial,after = (read(folder/(n+"-guards.json")) for n in ("00",key))
        assert len(delta["physical"])==5 and delta["area_delta"]>0
        expected = (not delta["missing"] and initial["regions"][i]!=after["regions"][i] and
                    all(p["area_delta"]>0 and p["envelopes_agree"] and p["export_agrees"]
                        for p in delta["physical"]))
        assert delta["direction_confirmed"]==expected
    clear = all(1 not in pair for pair in control["arms"]["00"]["coverage"]["failed"])
    coupled = (control["decision"]["outcome"]=="coupled_pass_conflict" and
               bool(control["interaction"]["common"]) and clear and
               all(control["moves"][k+"-11"]["replace"] for k in ("10","01")))
    record = read(folder/"verification.json")
    assert record["rows"]==156840 and record["moves"]==5
    record.update(decision=control["decision"],clear=clear,opportunity=coupled,
                  directional_maxima=313680,confirmed_winners=313680)
    save(folder/"verification.json",record)
    return record


def verify_reference(out):
    plan = block_plan(out)
    assert plan["spec"]["radius_step"]==2.**-28
    checked = layers.certify(out,plan)
    assert checked["verified"]
    from verify_hidden_batch import confirm
    confirm(out,plan)
    audit(out/"reference")



def observations(folder,data,answer):
    rank = answer["selection"]
    sites = answer["sites"]
    assert len(set(sites))==len(sites)==2
    fixed = [k for k in range(len(data["members"])) if k not in sites]
    assert fixed==answer["fixed"] and len(fixed)==2
    cross = rank["cross"]
    expected = [[c,i,j] for c in range(7) for i in range(3 if c else 1) for j in range(3 if c else 1)]
    assert cross["order"]==expected and len(expected)==55
    def ranges(row,shape):
        for key in ("directed","indices","ties"):
            arr = np.array(row[key])
            assert arr.shape==shape and np.isfinite(arr).all()
            if key=="indices":
                assert arr.dtype.kind in "iu" and 0<=arr.min()<=arr.max()<1200
            elif key=="ties":
                assert arr.dtype.kind in "iu" and 1<=arr.min()<=arr.max()<=1200
    ranges(cross,(4,55,2))
    views = []
    cost = 21+1+4*19*3+4*55
    for index,(name,site,block,solo) in enumerate(zip(("first","second"),sites,answer["blocks"],
                                                         rank["singles"],strict=True)):
        d = block["dimension"]
        tape = block["tape"]
        h = block["history"]
        assert 0<=block["rank"]<=d and len(h)==(2 if index else 4)
        assert len(tape)==1+2*d*(len(h)-1) and h[0]==0
        cost += 15*(len(tape)-(1-index))
        for shift,(prev,new) in enumerate(zip(h,h[1:])):
            batch = [prev,*range(1+shift*2*d,1+(shift+1)*2*d)]
            assert new==min(batch,key=lambda k:tape[k]["value"])
        for rec in tape:
            ranges(rec["evidence"],(14,2))
            ranges(rec["cross"],(2,))
            assert len(rec["step"])==d and len(rec["response"])==15
        others = [k for k in range(4) if k!=site]
        assert solo["others"]==others
        assert solo["order"]==[[c,j] for c in range(7) for j in range(3 if c else 1)]
        root = folder/name
        evidence = read(root/"observations.json")
        assert evidence["offsets"]==[[0.,0.],[24/112/3,-24/112/4],[-24/112/3,24/112/4]]
        records = evidence["records"]
        group = []
        pool = block["pool"]
        assert len(pool)==len(records)==2 and pool[0]["probe"]==h[-1]
        assert pool[0]["probe"]!=pool[1]["probe"]
        with np.load(root/"pixels.npz",allow_pickle=False) as arrays:
            for k,(z,item,rows) in enumerate(zip(records,pool,solo["scores"],strict=True)):
                assert len(rows)==19 and len(z["paths"])==3 and len(z["clouds"][0])==1
                assert arrays["ink_"+str(k)].shape==(3,112,112)
                masks = arrays["masks_"+str(k)]
                assert masks.shape==(3,3,2,64,64)
                for j in range(6):
                    for u in range(3):
                        assert np.array_equal(z["clouds"][j+1][u],np.argwhere(masks[u,j//2,j%2])[:,::-1])
                for row in rows:
                    ranges(row,(3,2))
                pred = tape[item["probe"]]["evidence"]
                # The first entry per fixed rival is the generating axis, unchanged by placement.
                for pos,rival in enumerate(fixed):
                    actual = rows[0]["directed"][others.index(rival)]
                    assert np.max(np.abs(np.asarray(actual)-pred["directed"][7*pos]))<=1e-12
                bad = bool(z["physical"]["bad"] or z["physical"]["legacy"])
                assert bad==z["veto"]
                group.append(dict(clouds=z["clouds"],veto=bad or z["area"]<=data["members"][site]["area"]))
        for title in ("controls","generated-axes","raw-controls","minimized-controls"):
            assert (root/(title+".png")).stat().st_size>0
        views.append(group)
    assert cost==answer["units"]<=1314
    return dict(sites=sites,maps=data["maps"],pairs=data["pairs"],views=views)


def judge_selection(payload,answer):
    """Reconstruct all three intervention choices and their shared shadow controls."""
    rank = answer["selection"]
    sites = payload["sites"]
    singles = rank["singles"]
    choices = rank["options"]
    assert {tuple(x["picks"]) for x in choices}=={
        (l,r) for l in (None,0,1) for r in (None,0,1) if l is not None or r is not None}
    assert len(choices)==8
    for option in choices:
        l,r = picks = option["picks"]
        changed = [sites[k] for k,v0 in enumerate(picks) if v0 is not None]
        assert option["active"]==changed
        veto = any(payload["views"][k][j]["veto"] for k,j in enumerate(picks) if j is not None)
        peaks,new = [],[]
        for row in payload["pairs"]:
            hit = set(row["pair"]) & set(changed)
            if not hit:
                peak = max(row["peaks"])
            elif len(hit)==2:
                peak = np.max(rank["cross"]["directed"][l*2+r])
            else:
                k = sites.index(next(iter(hit)))
                q0 = next(i for i in row["pair"] if i not in hit)
                v0 = singles[k]
                col = v0["others"].index(q0)
                peak = np.max([z["directed"][col] for z in v0["scores"][picks[k]]])
            peaks.append(float(peak))
            if peak>.74 and row["failures"]==0:
                new.append(row["pair"])
        assert option["new"]==new and option["peaks"]==peaks
        assert option["key"]==[veto,len(new),max(max(peaks)-.74,0.),len(changed),max(peaks),sum(peaks)]
    winner = min(range(8),key=lambda i:choices[i]["key"])
    offered = choices[winner]
    assert winner==rank["selected"] and offered["active"]==answer["active"]==rank["active"]
    pairs = [i for i,c in enumerate(choices) if None not in c["picks"] and
             all(a0 is None or a0==b0 for a0,b0 in zip(offered["picks"],c["picks"],strict=True))]
    k = min(pairs,key=lambda i:choices[i]["key"])
    assert k==rank["pair"] and choices[k]["picks"]==rank["picks"]
    assert answer["attempts"]==[b["pool"][i]["program"] for b,i in
                                 zip(answer["blocks"],rank["picks"],strict=True)]


def sealed(out):
    assert block_seal(out)==read(out/"commitment.json")
    order = block_plan(out)["order"]
    data = read_start(out/"reference",order,name="00",width=4,areas=True)
    assert t.f.wire(data)==t.f.wire(read(out/"inputs.json"))
    text = "\n".join((ROOT/z).read_text() for z in ("recovery_method.py","path_response.py","block_search.py"))
    result = read(out/"block-answer.json")
    replay = read(out/"block-replay.json")
    answer = result["answer"]
    def receipt(name,source,payload):
        blob = t.f.wire([source,payload]).encode()
        for run in (result["worker"],replay):
            item = run[name]
            assert item["method_sha256"]==sha256(source.encode()).hexdigest()
            assert item["payload_sha256"]==sha256(blob).hexdigest() and item["payload_bytes"]==len(blob)
            assert item["filter_checks"]==["checkout","directory","process","socket"]
            assert 0<item["seconds"]<=run["seconds"]<=45
    # Source hashes from R3, frozen before this draw. No reference data enter the worker.
    assert result["worker"]["generate"]["method_sha256"]=="85bea57cfc90581f1cb2506b8ccea1a02df3915f3c262578203d9ffca85249c3"
    receipt("generate",text,data)
    if not answer["abstain"]:
        assert answer["transforms"]==len(data["maps"])==1200
        assert result["worker"]["rank"]["method_sha256"]=="43b271c0090339b67af398e48d72b999c41a1a594be54b9234a6e0de11359279"
        selection = observations(out/"screen",data,answer)
        receipt("rank",text+"\npropose = rank_block\n",selection)
        judge_selection(selection,answer)
    return answer


def ready(out):
    return block_ready(out) and not read(out/"block-answer.json")["answer"]["abstain"]


def proposed_observer(group,*,switches,expected):
    name = group[0]["record"]["operation"]
    assert t.snapshot(group)==expected[name]
    return obs.guards(group,switches[name])


def restart(out):
    if not block_ready(out):
        return
    answer = sealed(out)
    if answer["abstain"]:
        return
    folder = out/"trials"
    order = block_plan(out)["order"]
    by_site = dict(zip((order[k] for k in answer["sites"]),answer["attempts"],strict=True))
    assert sorted(by_site)==[0,1]
    expected = {}
    original = read(out/"reference/00.json")
    for name in v.ARMS:
        records = read(folder/(name+".json"))
        expected[name] = v.prior.saved(records)
        t.reload_bytes(expected[name])
        for i,r in enumerate(records):
            if i not in by_site or name[i]=="0":
                assert v.prior.saved([r])==v.prior.saved([original[i]])
            else:
                s = t.f.restore(r["state"])
                declaration = by_site[i]
                assert s.precision==original[i]["state"]["precision"]
                assert s.added.is_empty and s.cut.is_empty and not declaration["added"] and not declaration["cut"]
                assert np.array_equal(s.graph.nodes,declaration["nodes"])
                assert np.array_equal(s.graph.edges,declaration["edges"])
                assert np.array_equal([p for p,w in a.curves(s.graph)],declaration["controls"])
    # Requested programs and each optical observation meet at the nominal export.
    with np.load(folder/"11-audit-pixels.npz",allow_pickle=False) as measured:
        for j,key in enumerate(("first","second")):
            i = order[answer["sites"][j]]
            pick = str(answer["selection"]["picks"][j])
            where = out/"screen"/key
            with np.load(where/"pixels.npz",allow_pickle=False) as old:
                assert np.array_equal(measured["ink"][i,0],old["ink_"+pick][0])
                for k,size in enumerate((14,18,24)):
                    assert np.array_equal(measured["masks_"+str(size)][i,0],old["masks_"+pick][0,k])
            record = read(where/"observations.json")["records"][int(pick)]
            item = read(folder/"11.json")[i]
            assert record["paths"][0]==item["path"] and record["physical"]==item["physical"]
            assert np.array_equal(record["clouds"][0][0],a.axis_points(t.f.restore(item["state"]).graph))
    switches = read(out/"switches.json")
    for name in v.ARMS:
        assert switches[name][2:]==[[],[]]
        for i in (0,1):
            assert switches[name][i]==switches["11" if name[i]=="1" else "00"][i]
    v.prior.restart(folder,measure_guards=partial(proposed_observer,switches=switches,expected=expected),
                    inspect=v.inspect,confirm=v.confirm,parallel=True)


def parity(out):
    with (np.load(out/"reference/full.npz",allow_pickle=False) as f,
          np.load(out/"trials/full.npz",allow_pickle=False) as g):
        equal = {}
        for k in ("values","directed","choices","tie_counts","transform","reverse"):
            x,y = f[k][::4],g[k][::4]
            assert x.dtype==y.dtype and x.shape==y.shape and x.tobytes()==y.tobytes(), k
            equal[k] = True
        save(out/"starting-parity.json",equal)


def verify(out):
    block_plan(out)
    first = read(out/"reference/verification.json")
    assert first["verified"] and first["rows"]==156840
    response = read(out/"response/verification.json")
    assert response["verified"] and min(map(min,response["signed"]))>0
    result = dict(reference=first["decision"],eligible=first["opportunity"],submitted=ready(out),
                  flat=response["flat"],
                  recovered=False,joint=False)
    count = 1
    if block_ready(out):
        answer = sealed(out)
        if ready(out):
            second = audit(out/"trials")
            count += 1
            parity(out)
            from recovery_prediction import compare_block
            compare_block(out)
            order = block_plan(out)["order"]
            active = {order[i] for i in answer["active"]}
            key = "".join(str(int(i in active)) for i in (0,1))
            assert key in ("10","01","11")
            moves = read(out/"trials/control.json")["moves"]
            step = moves["00-"+key]
            result.update(chosen=key,observed=second["decision"],progress=step["progress"],
                          recovered=step["replace"],joint=bool(key=="11" and second["opportunity"]))
        else:
            assert answer["abstain"] and answer["reason"]
    else:
        assert not list(out.glob("*-answer.json"))
    assert (out/"trials").exists()==ready(out)
    rows = count*156840
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
         source=read(ROOT/"response-audit-request.json")["source_commit"],rows=rows,
         reused_placements=396+(count-1)*462,decision=result))
    save(out/"verification.json",dict(verified=True,rows=rows,directional_maxima=rows*2,
         confirmed_winners=rows*2,decision=result))


if __name__=="__main__":
    modes = {f.__name__:f for f in (restart_reference,verify_reference,restart,verify)}
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in modes:
        raise ValueError("verification mode")
    modes[sys.argv[2]](Path(sys.argv[1]))
