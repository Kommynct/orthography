"""Phase232: coupled exchange of freshly retained joint trajectories.

All proposals, including exchanges, receive actual pair/channel measurements.
Componentwise Pareto dominance keeps count/severity trade-offs distinct.
"""
import json
from itertools import product

import whole_path_restoration as w
import conflict_path_restoration as x

t=w.t
r=w.r
q=w.q
FOCI=("balanced","count","phase","repair")
ROUND_FOCUS=("repair","count","phase","balanced")
FAMILY=w.FAMILY+("nominal",)
# The slots are alternatives to local polls, not extra geometry admissions.
# Rotate the displaced operations to retain their constructive access.
EXCHANGE_SLOTS=("witness_reroute","witness_terminal","witness_link","affine_fill",
                "affine_cut","regularize_sweep")

def state_key(z):
    return json.dumps(z["record"]["state"],sort_keys=True,separators=(",",":"),allow_nan=False)

def exchange_options(archive,parent,i,step,ops):
    if parent is None:return [],set()
    seen={state_key(parent["group"][i])}
    exchanges=[]
    # Only currently retained complete joint trajectories from THIS run.
    # A copied record preserves origin without mutating its earlier archive.
    for other in sorted(archive,key=lambda z:z["id"]):
        if other["id"]==parent["id"]:continue
        z=other["group"][i];key=state_key(z)
        if key in seen:continue
        seen.add(key)
        guide={"retained_source_state":other["id"],"source_identity":i,
               "source_option":z["record"]["number"],"source_operation":z["record"]["operation"]}
        rec={**z["record"],"operation":"portfolio_exchange","identity":i,
             "number":len(ops)+len(exchanges)+1,"decision":"joint_option",
             "constructive_guide":guide}
        exchanges.append({**z,"record":rec})
    if len(exchanges)>len(FOCI)-1:raise ValueError("portfolio exchange cap")
    rotated=EXCHANGE_SLOTS[step%len(EXCHANGE_SLOTS):]+EXCHANGE_SLOTS[:step%len(EXCHANGE_SLOTS)]
    slots=[op for op in rotated if op in ops]
    if len(slots)<len(exchanges):raise ValueError("insufficient exchange slots")
    return exchanges,set(slots[:len(exchanges)])

def coordinates(p):
    # Each individual numerical criterion is independent. In particular,
    # reducing worst phase excess does not erase the count of violations.
    return tuple(z for k in FAMILY for z in p[k])+(p["phase_worst"],p["phase_excess"])

def dominates(left,right):
    a,b=coordinates(left),coordinates(right)
    return all(i<=j for i,j in zip(a,b)) and any(i<j for i,j in zip(a,b))

def order(p,focus,residual=0.):
    phase=tuple(p["phase"])
    count=phase[::-1]
    axis=tuple(p["axis"])
    legacy=tuple(p["legacy"])
    physical=tuple(p["physical"])
    topology=tuple(p["topology"])
    failed=t.failures(p)
    if focus=="balanced":front=(failed,phase,axis,legacy)
    elif focus=="count":front=(failed,count,axis,legacy)
    elif focus=="phase":front=(phase,count,axis,legacy,failed)
    elif focus=="repair":front=(axis[0],legacy,axis,phase,failed)
    else:raise ValueError("unknown portfolio focus")
    # Fully feasible groups always outrank infeasible ones. Preserve
    # physical and topology restoration precedence. No metric weights.
    return (failed!=0,physical,topology,*front,tuple(p["nominal"]),
            p["phase_worst"],p["phase_excess"],tuple(p["persistence"]),
            *(tuple(p[k]) for k in t.PREFER),-residual)

def shortlist(options,nominal,robust,parent):
    # Complete measured product of local edits and retained-state exchange
    # alternatives. Parent protection applies to the resulting whole group.
    support={focus:{} for focus in FOCI}
    numeric={focus:{} for focus in FOCI}
    count=eligible=exchange_choices=complete_choices=0
    for choice in product(*(range(len(z)) for z in options)):
        count+=1
        if parent is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pp=q.group_rows(robust,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        p=w.profile(rr,pp,records)
        if not t.protected(parent,p):continue
        if parent is not None and dominates(parent,p):continue
        eligible+=1
        has_exchange=parent is not None and any(j!=0 and z["operation"]=="portfolio_exchange" for j,z in zip(choice,records))
        exchange_choices+=has_exchange
        complete_choices+=t.failures(p)==0
        sig=x.support_signature(rr,pp,p);num=w.signature(p)
        for focus in FOCI:
            item=(order(p,focus),choice,p,sig,num)
            for bank,key in ((support,sig),(numeric,num)):
                old=bank[focus].get(key)
                if old is None or item[:2]<old[:2]:bank[focus][key]=item
    selected=[];used=set();supports=set()
    for focus in FOCI:
        primary=sorted(support[focus].values(),key=lambda z:z[:2])
        secondary=sorted(numeric[focus].values(),key=lambda z:z[:2])
        if not primary:continue
        # Evaluate each focus's actual best first; a repeated support is
        # allowed when it has a different count/severity optimum.
        candidates=[primary[0]]
        candidates+= [z for z in primary if z[3] not in supports]
        candidates+=secondary
        for _,choice,p,sig,num in candidates:
            if choice in used:continue
            selected.append({"focus":focus,"choice":choice,"profile":p,"conflict_support":sig})
            used.add(choice);supports.add(sig);break
    return selected,{"joint_combinations":count,"eligible_combinations":eligible,
                     "eligible_exchange_combinations":exchange_choices,
                     "simultaneously_feasible_before_affine":complete_choices,
                     "distinct_hard_profiles":len(numeric["balanced"]),
                     "distinct_conflict_supports":len(support["balanced"])}

def representatives(states):
    # Exact-affine gate was applied before this function. Near-affine
    # residual remains a separate preference, not a veto.
    unique={}
    for z in states:
        key=coordinates(z["profile"])
        prior=unique.get(key)
        if prior is None or (-z["residual"],z["id"])<(-prior["residual"],prior["id"]):
            unique[key]=z
    candidates=list(unique.values())
    front=[z for z in candidates if not any(
        a is not z and dominates(a["profile"],z["profile"]) for a in candidates)]
    keep=[]
    for focus in FOCI:
        remaining=[z for z in front if all(z["id"]!=k["id"] for k in keep)]
        if remaining:keep.append(pick_state(remaining,focus))
    return keep,front

def pick_state(states,focus):
    return min(states,key=lambda z:(order(z["profile"],focus,z["residual"]),z["id"]))
