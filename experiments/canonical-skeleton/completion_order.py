"""Pay for a possible improvement before completing a group already behind.

Only the last purchases change. Every trial, including the incumbent,
requires the same six fully crossed edges to be submitted.
"""
from collections import Counter

from joint_routing import links


def purchase(book,groups,limit):
    table = book.log.table
    eligible = {g:links(g) for g in groups if set(g)<=book.shifted}
    requests = []
    while True:
        remaining = limit-table.units
        order = {g:book.lower(g) for g in eligible}
        tested = sorted((g for g,e in eligible.items() if e<=book.full),key=order.get)
        incumbent = tested[0]
        choices = []
        reuse = Counter()
        for group,edges in eligible.items():
            due = edges-book.full
            if not due:
                continue
            better = order[group]<order[incumbent]
            possible = not any(order[group][0][:4])
            if not better and not possible:
                continue
            reuse.update(due)
            bill = 18*len(due)+7*len(due-book.known.keys())
            if remaining>=18 or (remaining>=7 and due-book.known.keys()):
                choices.append(((bill>remaining,not better,bill,order[group]),group))
        if not choices:
            break
        (short,behind,bill,bound),target = min(choices,key=lambda z:z[0])
        def priority(edge):
            unseen = edge not in book.known
            return (unseen,reuse[edge],0. if unseen else max(book.known[edge]),
                    sorted(book.priority[i%4] for i in edge))
        edge = max(eligible[target]-book.full,key=priority)
        price = 18 if edge in book.known else 7
        assert price<=remaining
        requests.append(dict(target=target,edge=edge,cost=price,lower=bound[0],
                             bill=bill,improve=not behind,affordable=not short,
                             reuse=reuse[edge],leader=incumbent))
        before = table.units
        if price==7:
            book.known[edge] = table.rows(*edge)
        else:
            book.complete(edge)
        assert table.units==before+price
    return incumbent,dict(tested=tested,requests=requests,known=sorted(book.full),
                          key=order[incumbent][0],units=table.units)
