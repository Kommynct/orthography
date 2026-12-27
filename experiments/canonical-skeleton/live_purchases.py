"""Protect every possible use of an edge, then spend savings separately."""
from completion_order import purchase
from shared_purchases import certify


def allocate(book,retained,scope,required,remaining,completion):
    table = book.log.table
    before = table.units
    needed = required-book.full
    assert needed.isdisjoint(book.known) and len(needed)<=18
    priority = {k:(book.priority[k%4],k//4) for k in range(20)}
    order = sorted(needed,key=lambda e:sorted(priority[k] for k in e))
    for e in order:
        book.known[e] = table.rows(*e)
    assert table.units-before==7*len(needed)
    proof = certify(retained,scope,book.full,needed,book.lower,
                    lambda e:max(book.known[e]),book.complete,priority)
    paid = table.units-before
    assert paid+proof["saved"]==25*len(needed)
    # A group containing an omitted crossing already fails and cannot
    # improve even the matched leader. It cannot enter either queue.
    cap = table.limit-proof["saved"]
    leader,base = purchase(book,remaining,cap)
    checkpoint = dict(limit=cap,units=base["units"],count=len(base["requests"]),
                      selected=leader,tested=base["tested"],known=base["known"],key=base["key"])
    chosen,final = completion(book,remaining,table.limit)
    final.update(certificate=proof,allowance=checkpoint,
                 requests=base["requests"]+final["requests"])
    assert book.full.isdisjoint(proof["skipped"])
    assert book.lower(chosen)<=book.lower(leader)
    return proof["leader"],paid,chosen,final
