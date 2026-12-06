"""Explicit, versioned experiment admission. Not an automated scientific reviewer."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def load(root=ROOT):
    state=json.loads((root/'ci/research_state.json').read_text())
    protocol_id=state['protocol']
    if not isinstance(protocol_id,str) or not protocol_id.startswith('acceptance-v') or not protocol_id.removeprefix('acceptance-v').isdigit():
        raise ValueError('invalid protocol id')
    protocol=json.loads((root/'ci/protocols'/(protocol_id+'.json')).read_text())
    hypotheses=json.loads((root/'ci/hypotheses.json').read_text())['hypotheses']
    if protocol['id']!=protocol_id or set(protocol['gates'])!=set(state['gates']):
        raise ValueError('protocol/state mismatch')
    ids=[h['id'] for h in hypotheses]
    if len(ids)!=len(set(ids)):
        raise ValueError('duplicate hypothesis')
    for name,row in state['gates'].items():
        if row['status'] not in ('pending','blocked','passed'):
            raise ValueError('invalid gate state')
        if not row.get('reason') or not isinstance(row.get('evidence'),list):
            raise ValueError('gate explanation and evidence required')
        for path in row['evidence']:
            p=root/path
            if not p.resolve().is_relative_to(root.resolve()) or not p.is_file():
                raise ValueError('missing gate evidence: '+path)
        if row['status']=='passed':
            review=row.get('independent_review')
            if not isinstance(review,str) or review not in row['evidence']:
                raise ValueError('passing gate needs explicit independent review evidence')
    if state['qualification'] not in ('none','qualified'):
        raise ValueError('unknown qualification state')
    if state['qualification']=='qualified' and any(state['gates'][g]['status']!='passed' for g in protocol['production_requires']):
        raise ValueError('production prerequisites incomplete')
    return state,protocol,{h['id']:h for h in hypotheses}


def validate_request(request,root=ROOT):
    state,protocol,hypotheses=load(root)
    if not request['experiments']:
        if 'stage' in request or 'hypothesis' in request:
            raise ValueError('regression-only requests omit experiment stage and hypothesis')
        return
    stage=request.get('stage');hid=request.get('hypothesis')
    if stage not in protocol['stage_prerequisites'] or hid not in hypotheses:
        raise ValueError('experimental request requires declared stage and known hypothesis')
    h=hypotheses[hid]
    if h['stage']!=stage or h['status']!='ready':
        raise ValueError('hypothesis stage mismatch or not ready')
    missing=[g for g in protocol['stage_prerequisites'][stage] if state['gates'][g]['status']!='passed']
    if missing:
        raise ValueError('scientific prerequisites blocked: '+', '.join(missing))
    if request.get('runtime','locked')=='stdlib' and (request.get('suite')!='development' or stage not in ('observer','solver','infrastructure','ablation')):
        raise ValueError('stdlib development cannot advance synthesis or qualification')
    if stage in ('synthesis','qualification') and request['suite'] not in ('full','synthesis'):
        raise ValueError('synthesis/qualification requires full independent profile')
