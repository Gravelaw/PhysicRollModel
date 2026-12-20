"""Write ``build/build_info.json`` for the frozen band app (SPEC28 package 1).

    python packaging/build_info.py [--out build/build_info.json]

Keys: ``version`` (from ``pyproject.toml``), ``file_version`` (four numbers for the Windows
version resource and the installer), ``commit`` (``BAND_BUILD_COMMIT``, else ``GITHUB_SHA``
in GitHub Actions, else ``git rev-parse HEAD``; ``unknown`` without any), ``build_date`` (UTC),
``python``. Prints the JSON. Standard
library only (``tomllib`` needs Python 3.11; the build uses 3.12).
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def file_version(version):
    """'0.3.0rc1' -> '0.3.0.0': the leading release numbers, padded to four.

    A development release, a release candidate and the final release of one version share the
    file version ('0.3.0.dev1', '0.3.0rc1' and '0.3.0' all give '0.3.0.0'): the installer
    compares neither it nor AppVersion (every file is copied, ``ignoreversion``), and smoke
    check S11 asks only that the AppVersion shown in the uninstall entry changes.
    """
    m = re.match(r'(\d+(?:\.\d+)*)', version)
    nums = [int(x) for x in m.group(1).split('.')][:4] if m else []
    return '.'.join(str(n) for n in nums + [0] * (4 - len(nums)))


def commit():
    sha = os.environ.get('BAND_BUILD_COMMIT') or (
        os.environ.get('GITHUB_SHA') if os.environ.get('GITHUB_ACTIONS') == 'true' else None)
    if sha:
        return sha
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'


def info():
    import tomllib                      # 3.11+; here, so file_version is testable on 3.10
    with open(ROOT / 'pyproject.toml', 'rb') as f:
        version = tomllib.load(f)['project']['version']
    return {'version': version, 'file_version': file_version(version), 'commit': commit(),
            'build_date': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'python': platform.python_version()}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--out', type=Path, default=ROOT / 'build' / 'build_info.json')
    args = parser.parse_args()
    data = info()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(data, sort_keys=True))


if __name__ == '__main__':
    main()
