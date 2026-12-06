"""Keep observed collisions independent of conserved-source path evidence."""
import math


def assess(evidence, caps):
    names = ('retained', 'observed')
    if set(evidence) != set(names) or set(caps) != set(names):
        raise ValueError('both retained and observed evidence are required')
    residuals, missing = {}, []
    for name in names:
        item, cap = evidence[name], caps[name]
        if not math.isfinite(cap) or cap <= 0:
            raise ValueError('invalid experimental path cap')
        score = item['score']
        if item['available'] is not (score is not None):
            raise ValueError('inconsistent path evidence availability')
        if score is None:
            if item['witness'] is not None:
                raise ValueError('unavailable evidence has a witness')
            residuals[name] = None
            missing.append(name)
            continue
        if not math.isfinite(score) or not 0 <= score <= 1 + 1e-12 or item['witness'] is None:
            raise ValueError('invalid path score or missing witness')
        residuals[name] = score / cap - 1
    violations = [name for name, value in residuals.items() if value is not None and value > 1e-8]
    return {'residuals': residuals, 'unavailable': missing, 'violations': violations,
            'observed_collision_flagged': 'observed' in violations,
            'separation_established': False, 'release_qualified': False}
