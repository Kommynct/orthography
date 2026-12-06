"""Reject rival-load policies made redundant by their own pair caps."""
import math


def require_effective_load_constraints(policy, n):
    if type(n) is not int or n < 2:
        raise ValueError('at least two identities required')
    redundant = []
    for channel, (pair_cap, load_cap) in enumerate(zip(policy.pair_caps, policy.load_caps)):
        if not all(math.isfinite(x) and x > 0 for x in (pair_cap, load_cap)):
            raise ValueError('invalid policy threshold')
        bound = (n - 1) * min(1., pair_cap) ** 4
        if load_cap >= bound:
            redundant.append(channel)
    if redundant:
        raise ValueError('redundant rival-load constraints in channels ' + ','.join(map(str, redundant)))
    return True
