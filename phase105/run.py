"""Public Phase105 script launcher with concise process failures."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def fail(message, code=2):
    print('phase105: ' + ' '.join(str(message).splitlines()), file=sys.stderr)
    return code


def main(arguments):
    if arguments in (['--help'], ['-h']):
        print('Usage: python phase105/run.py SCRIPT.py [arguments]')
        return 0
    if not arguments:
        return fail('script filename required')
    name = arguments[0]
    path = (ROOT / name).resolve()
    if (Path(name).name != name or path.parent != ROOT or path.suffix != '.py'
            or path == Path(__file__).resolve() or not path.is_file()):
        return fail('script unavailable inside phase105: ' + name)
    completed = subprocess.run([sys.executable, str(path), *arguments[1:]],
                               stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
    if completed.returncode:
        lines = completed.stderr.splitlines()
        detail = next((line.strip() for line in reversed(lines) if line.strip()),
                      'process exited with status ' + str(completed.returncode))
        status = completed.returncode if completed.returncode > 0 else 128 - completed.returncode
        return fail(detail if detail.startswith(name + ':') else name + ': ' + detail, status)
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        raise SystemExit(fail('interrupted', 130))
    except Exception as error:
        raise SystemExit(fail(str(error) or type(error).__name__))
