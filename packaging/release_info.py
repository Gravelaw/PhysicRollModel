"""What a release of the version in ``pyproject.toml`` is called and where its notes are.

    python packaging/release_info.py [--tag TAG] [--check-notes] [--github-output FILE]

Prints ``key=value`` lines: ``version`` (from ``pyproject.toml``), ``tag`` (``v<version>``),
``notes`` (``docs/releases/<version>.md``), ``prerelease`` (``true`` for a PEP 440 pre-release
or development release: ``a``, ``b``, ``rc`` or ``dev``; ``false`` otherwise), ``title``,
``wheel`` (the wheel's file name) and ``setup`` (the installer's name on a release build,
without ``.exe``). ``--github-output`` appends the same lines to that file (the step outputs of
the release job in ``.github/workflows/windows-app.yml``).

The exit code is 1, with the reason, when the version is not in the canonical PEP 440 form this
project releases (``N.N.N``, then optionally ``aN``, ``bN`` or ``rcN``, ``.postN``, ``.devN``),
when ``--tag`` differs from ``v<version>``, or, with ``--check-notes``, when the notes file is
missing, empty, does not name the version or still holds placeholder text.

Standard library only; runs on Python 3.10 (no ``tomllib`` needed).
"""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
APP_NAME = 'PhysicRoll'                 # as physicroll.app_name (tested)
PACKAGE = 'physicroll'

# canonical PEP 440 public versions only: what the wheel name and the tag must spell the same
VERSION_RE = re.compile(r'(?P<release>\d+(?:\.\d+)*)'
                        r'(?:(?P<pre>a|b|rc)(?P<pre_n>\d+))?'
                        r'(?:\.post(?P<post>\d+))?'
                        r'(?:\.dev(?P<dev>\d+))?')
# words that mark a notes file as not written yet
PLACEHOLDERS = ('TODO', 'TBD', 'FIXME', 'XXX', 'lorem ipsum', '<version>', '{{', 'to be written')
_STAGES = {'a': 0, 'b': 1, 'rc': 2}
_HIGH = float('inf')


def pyproject_version(path=None):
    """The ``version`` of the ``[project]`` table (a plain reader; ``tomllib`` is 3.11+)."""
    text = Path(path or ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    m = re.search(r'^\[project\]\s*$(.*?)(?=^\[|\Z)', text, re.M | re.S)
    v = m and re.search(r'^version\s*=\s*"([^"]+)"\s*$', m.group(1), re.M)
    if not v:
        raise ValueError('no version in the [project] table of pyproject.toml')
    return v.group(1)


def parse(version):
    m = VERSION_RE.fullmatch(version)
    if not m:
        raise ValueError(f'{version!r} is not a canonical PEP 440 version '
                         '(N.N.N[aN|bN|rcN][.postN][.devN])')
    return m


def is_prerelease(version):
    """PEP 440: a pre-release (a, b, rc) or a development release (dev) is a pre-release."""
    m = parse(version)
    return bool(m.group('pre') or m.group('dev') is not None)


def sort_key(version):
    """PEP 440 order for the versions ``parse`` accepts: 0.3.0.dev1 < 0.3.0a1 < 0.3.0rc1 <
    0.3.0 < 0.3.0.post1 < 0.3.1.dev1."""
    m = parse(version)
    release = [int(x) for x in m.group('release').split('.')]
    while len(release) > 1 and release[-1] == 0:
        release.pop()
    if m.group('pre'):
        pre = (_STAGES[m.group('pre')], int(m.group('pre_n')))
    elif m.group('dev') is not None and m.group('post') is None:
        pre = (-_HIGH, 0)                   # N.devM sorts before N's pre-releases
    else:
        pre = (_HIGH, 0)
    post = int(m.group('post')) if m.group('post') is not None else -_HIGH
    dev = int(m.group('dev')) if m.group('dev') is not None else _HIGH
    return (tuple(release), pre, post, dev)


def info(version):
    parse(version)
    return {'version': version, 'tag': 'v' + version,
            'notes': f'docs/releases/{version}.md',
            'prerelease': 'true' if is_prerelease(version) else 'false',
            'title': f'{APP_NAME} {version}',
            'wheel': f'{PACKAGE}-{version}-py3-none-any.whl',
            'setup': f'physicroll-setup-{version}'}


def notes_problems(version, root=None):
    """What is wrong with ``docs/releases/<version>.md``; an empty list when nothing is."""
    path = Path(root or ROOT) / info(version)['notes']
    if not path.is_file():
        return [f'{info(version)["notes"]} is missing']
    text = path.read_text(encoding='utf-8')
    problems = []
    if not text.strip():
        problems.append(f'{path.name} is empty')
    if version not in text:
        problems.append(f'{path.name} does not name the version {version}')
    lower = text.lower()
    problems += [f'{path.name} holds the placeholder {p!r}' for p in PLACEHOLDERS
                 if (p in text if p.isupper() else p.lower() in lower)]
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--tag', help='fail unless this tag is "v" + the pyproject.toml version')
    parser.add_argument('--check-notes', action='store_true',
                        help='fail unless docs/releases/<version>.md is written')
    parser.add_argument('--github-output', type=Path,
                        help='also append the key=value lines to this file')
    args = parser.parse_args(argv)
    try:
        data = info(pyproject_version())
    except ValueError as e:
        print(f'error: {e}', file=sys.stderr)
        return 1
    errors = []
    if args.tag is not None and args.tag != data['tag']:
        errors.append(f'the tag {args.tag} differs from the pyproject.toml version '
                      f'{data["version"]} (expected tag {data["tag"]})')
    if args.check_notes:
        errors += notes_problems(data['version'])
    lines = ''.join(f'{k}={v}\n' for k, v in data.items())
    sys.stdout.write(lines)
    for e in errors:
        print(f'error: {e}', file=sys.stderr)
    if errors:
        return 1
    if args.github_output:
        with open(args.github_output, 'a', encoding='utf-8') as f:
            f.write(lines)
    return 0


if __name__ == '__main__':
    sys.exit(main())
