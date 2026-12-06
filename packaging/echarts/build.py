"""Remake the vendored ECharts file of the band app (SPEC28 package 10.2).

Runs ``npm ci`` here and esbuild on ``entry.js``, writes
``physicroll/_resources/vendor/echarts.min.js`` and prints its size and
SHA-256.  ``--check`` builds into a temporary folder instead and fails
when the result differs from the committed file, so the committed file is
always what this recipe makes.  Node and npm are needed only here, never
to build or run the app.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VENDOR = ROOT / 'physicroll' / '_resources' / 'vendor'
TARGET = VENDOR / 'echarts.min.js'
ESBUILD_ARGS = ['--bundle', '--minify', '--format=iife', '--legal-comments=eof']
# The licence files that ship beside the built file: (target, source in node_modules).
LICENCES = (
    ('echarts.LICENSE', 'echarts/LICENSE'),
    ('echarts.NOTICE', 'echarts/NOTICE'),
    ('zrender.LICENSE', 'zrender/LICENSE'),
    ('tslib.LICENSE', 'tslib/LICENSE.txt'),
    ('echarts.LICENSE-d3', 'echarts/licenses/LICENSE-d3'),
)
FORBIDDEN = (b'eval(', b'new Function')


def _run(cmd: list[str]) -> None:
    exe = shutil.which(cmd[0])
    if exe is None:
        sys.exit(f'{cmd[0]} was not found; Node 22 and npm are needed to remake the file.')
    subprocess.run([exe, *cmd[1:]], cwd=HERE, check=True)


def build(out: Path) -> bytes:
    _run(['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'])
    esbuild = HERE / 'node_modules' / 'esbuild' / 'bin' / 'esbuild'
    node = shutil.which('node')
    if node is None:
        sys.exit('node was not found.')
    subprocess.run([node, str(esbuild), 'entry.js', *ESBUILD_ARGS, f'--outfile={out}'],
                   cwd=HERE, check=True)
    data = out.read_bytes()
    for word in FORBIDDEN:
        if word in data:
            sys.exit(f'The built file contains {word.decode()!r}; the content policy forbids it.')
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true',
                        help='build into a temporary folder and compare with the committed file')
    args = parser.parse_args(argv)
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            data = build(Path(tmp) / 'echarts.min.js')
        made = hashlib.sha256(data).hexdigest()
        committed = hashlib.sha256(TARGET.read_bytes()).hexdigest() if TARGET.exists() else '(missing)'
        print(f'built     {len(data)} bytes  sha256 {made}')
        print(f'committed {TARGET.stat().st_size if TARGET.exists() else 0} bytes  sha256 {committed}')
        for name, src in LICENCES:
            want = (HERE / 'node_modules' / src).read_bytes()
            have = (VENDOR / name).read_bytes() if (VENDOR / name).exists() else b''
            if want != have:
                print(f'{name} differs from node_modules/{src}')
                return 1
        if made != committed:
            print('The committed echarts.min.js is not what this recipe makes.')
            return 1
        print('The committed file is what the recipe makes.')
        return 0
    VENDOR.mkdir(parents=True, exist_ok=True)
    data = build(TARGET)
    for name, src in LICENCES:
        shutil.copyfile(HERE / 'node_modules' / src, VENDOR / name)
    print(f'{TARGET.relative_to(ROOT)}: {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
