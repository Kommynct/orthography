"""Dense controls from independent 625-group placement tables.

Undo final purchasing in reverse order. No search result can select
the rows or the possible subsets of members examined by this control.
"""
from itertools import combinations,product

import numpy as np

from verify_shared_purchases import AT_ZERO,validate


def exhaustive(group,unary,binary):
    """All subsets, including larger ones. Return ties in the bounded range."""
    answers = []
    for size in range(len(group)+1):
        for removed in combinations(sorted(group),size):
            kept = set(group).difference(removed)
            if kept.isdisjoint(unary) and not any(kept.issuperset(pair) for pair in binary):
                answers.append(removed)
    m = len(answers[0])
    return [s for s in answers if len(s)==m<=2]


def prefix(values,places,events):
    old,last = events
    data = values.copy()
    shifted = np.setdiff1d(np.arange(25),AT_ZERO)
    for action in reversed(last["requests"]):
        key = tuple(sorted(action["edge"]))
        rows,j = places[key]
        price = action["cost"]
        assert price in (7,18,25)
        cols = {7:AT_ZERO,18:shifted,25:range(25)}[price]
        assert np.isfinite(data[rows,j]).sum()==25*(7 if price==7 else 25)
        data[rows[:,None],j,cols] = np.nan
    assert np.isfinite(data).sum()==(old["units"]+last["paid"])*25
    for e,(rows,j) in places.items():
        if max(e)>=16:
            data[rows,j] = np.nan
    assert np.isfinite(data).sum()==25*old["units"]
    return data


def inspect(group,row,defects,items,record):
    # Physical failures use the independently reconstructed costs.
    failed = [k for k,d in zip(group,defects[:4],strict=True) if d]
    unpaid = [k for k in group if items[k]["phases"]!=2]
    twins,over,missing = [],[],[]
    for (x,y),cells in zip(combinations(group,2),row,strict=True):
        pair = tuple(sorted((x,y)))
        if items[x]["local"]["key"]==items[y]["local"]["key"]:
            twins.append(pair)
        count = np.isfinite(cells).sum()
        assert count in (0,7,25)
        if count<25:
            missing.append(pair)
        if np.any(cells>.74):
            over.append(pair)
    assert len(twins)==defects[4]
    assert record["tags"]==group and record["local"]==sorted(failed)
    assert record["copies"]==sorted(twins) and record["collisions"]==sorted(over)
    assert record["missing"]==sorted(missing) and record["views"]==sorted(unpaid)
    assert record["units"]==np.isnan(row).sum()
    assert record["optimistic"]==exhaustive(group,failed,twins+over)
    assert record["certified"]==exhaustive(group,failed+unpaid,twins+over+missing)


def verify(table,journal,nominal,crossed,early,final):
    tags = table["tags"]
    values = table["partial_scores"]
    defects = table["shifted_defects"]
    intact = table["intact"]
    groups = list(product(*(range(i,20,4) for i in range(4))))
    assert np.array_equal(tags,groups) and set(groups)==set(final)
    assert np.array_equal(table["covered"],np.isfinite(values))
    assert defects.shape==(625,5) and len(early)==256
    places = validate(values,tags,nominal,crossed)
    old,last = journal["events"][3:]
    before = prefix(values,places,(old,last))
    assert np.isfinite(values).sum()==25*last["units"]
    for i,g in enumerate(groups):
        inspect(g,values[i],defects[i],journal["items"],final[g])
        assert (final[g]["certified"]==[()])==bool(intact[i])
        if max(g)<16:
            inspect(g,before[i],defects[i],journal["items"],early[g])
    assert np.array_equal(table["matched"],list(product(*zip(last["start"],last["trial"],strict=True))))
    return dict(groups=len(early)+len(final),subsets=2*16*(len(early)+len(final)),
                intact=int(intact.sum()),cells=int(np.isfinite(values).sum()))
