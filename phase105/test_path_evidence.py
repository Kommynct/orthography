"""Actual born-path and decoration-dilution cases cannot lose observed risk."""
import copy
import json
from pathlib import Path
import sys

from path_evidence import assess


def run():
    root = Path(__file__).parent
    review = json.loads((root / 'path_registration_review.json').read_text())
    dilution = json.loads((root / 'path_dilution_audit.json').read_text())
    born = review['pair_results']['dots_8/dots_6']
    if 'result' in born:
        born = born['result']
    caps = {'retained': .9, 'observed': .9}
    outcomes = {}
    for name, evidence in [('born_path', born), ('decoration_dilution', dilution['pair'])]:
        result = assess(evidence, caps)
        assert result['observed_collision_flagged']
        assert not result['separation_established']
        outcomes[name] = result
    assert outcomes['born_path']['residuals']['retained'] is None
    assert outcomes['decoration_dilution']['residuals']['retained'] < 0
    try:
        assess({'retained': dilution['pair']['retained']}, {'retained': .9})
    except ValueError:
        outcomes['retained_only_input_rejected'] = True
    else:
        raise AssertionError('retained-only evidence accepted')
    broken = copy.deepcopy(born)
    broken['retained']['score'] = 0.
    try:
        assess(broken, caps)
    except ValueError:
        outcomes['missing_as_zero_rejected'] = True
    else:
        raise AssertionError('unavailable provenance converted to zero')
    (root / 'path_evidence_validation.json').write_text(json.dumps(outcomes, indent=2) + '\n')
    return outcomes


if __name__ == '__main__':
    try:
        print(json.dumps(run(), indent=2))
    except Exception as error:
        print('path evidence: ' + str(error or type(error).__name__).replace('\n', ' '), file=sys.stderr)
        raise SystemExit(2)
