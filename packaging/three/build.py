"""Remake the vendored three.js file of the band app (issue 97, the 3D view).

Runs ``npm ci`` here and esbuild on ``entry.js``, writes
``physicroll/_resources/vendor/three.min.js`` (three.js 0.183.2, the parts the 3D view uses, one
IIFE file that sets ``window.THREE``) with its licence beside it, and prints its size and
SHA-256.  ``--check`` builds into a temporary folder instead and fails when the result differs
from the committed file, so the committed file is always what this recipe makes.  Node and npm
are needed only here, never to build or run the app.  The package comes from the npm registry
only (``package-lock.json`` pins its tarball and integrity).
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
TARGET = VENDOR / 'three.min.js'
ESBUILD_ARGS = ['--bundle', '--minify', '--format=iife', '--legal-comments=eof']
# The licence file that ships beside the built file: (target, source in node_modules).
LICENCES = (
    ('three.LICENSE', 'three/LICENSE'),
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
            data = build(Path(tmp) / 'three.min.js')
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
            print('The committed three.min.js is not what this recipe makes.')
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
