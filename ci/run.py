"""Execute committed research requests in an isolated checkout; retain evidence, not release decisions."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / '.ci-output'
REGRESSIONS = (
    ('smoke_check.py', [], 300),
    ('phase104/solver_regression.py', [], 300),
    ('phase105/test_path_evidence.py', [], 180),
    ('phase105/test_path_pruning.py', [], 180),
    ('phase105/test_sampling_guard.py', [], 300),
    ('phase106/test_medial.py', [], 300),
    ('phase106/test_envelope.py', [], 600),
    ('phase107/test_geometry.py', [], 600),
    ('phase108/test_correspondence.py', [], 300),
    ('phase109/replay.py', [], 300),
    ('phase109/attribution.py', [], 300),
)


def plan(path):
    data = json.loads(path.read_text())
    if set(data) != {'request_id', 'steps'} or not isinstance(data['request_id'], str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', data['request_id']):
        raise ValueError('invalid request id or fields')
    steps = data['steps']
    if not isinstance(steps, list) or len(steps) > 12:
        raise ValueError('expected at most 12 steps')
    for row in steps:
        if not isinstance(row, dict) or set(row) != {'script', 'args', 'timeout_seconds'}:
            raise ValueError('invalid step fields')
        script = row['script']
        if not isinstance(script, str) or not re.fullmatch(r'(?:phase[0-9]+|ci)/[a-zA-Z0-9_/-]+\.py', script) or not (ROOT / script).is_file() or not (ROOT / script).resolve().is_relative_to(ROOT):
            raise ValueError('expected an existing repository Python script')
        if not isinstance(row['args'], list) or not all(isinstance(a, str) for a in row['args']):
            raise ValueError('args must be strings')
        if type(row['timeout_seconds']) is not int or not 1 <= row['timeout_seconds'] <= 3600:
            raise ValueError('timeout must be 1 to 3600 seconds')
    if sum(row['timeout_seconds'] for row in steps) > 7200:
        raise ValueError('total experiment budget exceeds 120 minutes')
    return data


def environment():
    packages = ('numpy', 'scipy', 'torch', 'scikit-image', 'shapely', 'pillow', 'cairosvg', 'cairocffi', 'fonttools')
    fonts = {}
    for name in ('DejaVu Sans Mono', 'Liberation Mono', 'Noto Sans Mono'):
        family, file = subprocess.check_output(['fc-match', '-f', '%{family}\n%{file}', name], text=True).splitlines()
        if name not in family.split(','):
            raise ValueError(f'font fallback: {name} -> {family}')
        fonts[name] = {'family': family, 'sha256': hashlib.sha256(Path(file).read_bytes()).hexdigest()}
    return {'python': platform.python_version(), 'platform': platform.platform(), 'packages': {p: metadata.version(p) for p in packages}, 'fonts': fonts}


def execute(label, command, seconds):
    log = OUTPUT / 'logs' / (label + '.log')
    start = time.monotonic()
    with log.open('wb') as f:
        process = subprocess.Popen(command, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout=seconds)
            status = 'pass' if code == 0 else 'fail'
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            code, status = 124, 'timeout'
    row = {'name': label, 'command': command, 'exit_code': code, 'status': status, 'seconds': round(time.monotonic() - start, 3), 'log': str(log.relative_to(OUTPUT))}
    print(f'{label}: {status} ({row["seconds"]}s)', flush=True)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--validate-only', action='store_true')
    args = ap.parse_args()
    request = plan(ROOT / 'ci/experiment.json')
    if args.validate_only:
        print(json.dumps(request, indent=2))
        return 0
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / 'logs').mkdir(exist_ok=True)
    result = {'source_commit': os.environ.get('GITHUB_SHA', 'local'), 'run_id': os.environ.get('GITHUB_RUN_ID'), 'attempt': os.environ.get('GITHUB_RUN_ATTEMPT'), 'request': request, 'environment': None, 'status': 'incomplete', 'release_qualified': False, 'regressions': [], 'experiments': []}
    def save():
        tmp = OUTPUT / 'manifest.tmp'
        tmp.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
        tmp.replace(OUTPUT / 'manifest.json')
    save()
    try:
        result['environment'] = environment()
        save()
        result['regressions'].append(execute('historical-integrity', ['sha256sum', '-c', 'SHA256SUMS_PHASE109'], 120))
        save()
        if result['regressions'][0]['status'] != 'pass':
            result['status'] = 'historical-integrity-failed'
            return 2
        for i, (script, argv, seconds) in enumerate(REGRESSIONS):
            result['regressions'].append(execute(f'regression-{i:02d}-{Path(script).stem}', [sys.executable, script, *argv], seconds))
            save()
        if any(x['status'] != 'pass' for x in result['regressions']):
            result['status'] = 'regressions-failed'
            return 3
        for i, row in enumerate(request['steps']):
            r = execute(f'experiment-{i:02d}-{Path(row["script"]).stem}', [sys.executable, row['script'], *row['args']], row['timeout_seconds'])
            result['experiments'].append(r)
            save()
            if r['status'] != 'pass':
                result['status'] = 'experiment-incomplete'
                return 4
        result['status'] = 'completed-unqualified' if request['steps'] else 'regressions-passed'
        return 0
    except Exception as e:
        result['status'] = 'runner-error'
        result['error'] = f'{type(e).__name__}: {e}'
        print(result['error'], file=sys.stderr)
        return 5
    finally:
        save()


if __name__ == '__main__':
    raise SystemExit(main())
