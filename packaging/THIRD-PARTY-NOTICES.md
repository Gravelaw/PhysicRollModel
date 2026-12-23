PhysicRoll: third-party notices
===================================

PhysicRoll (the PhysicRollModel band app), Copyright 2026 Akshay Jain / Gravelaw, is licensed
under the Apache License 2.0 (the files LICENSE and NOTICE). The installed program also carries
the third-party software listed below. Nothing in it connects to the internet.

This list was taken from what the PyInstaller build collected (its warn and xref files and the
contents of the built folder; first taken from the Linux check build of SPEC28 package 1 and
the first Windows build, run 47618279862). Each Windows build is checked
against it: the workflow prints the list of files in the built folder.

Python 3.12 runtime and standard library
  Licence: Python Software Foundation License 2.0 (PSF-2.0).
  Files: python312.dll, base_library.zip, the standard library extension modules (*.pyd).
  https://docs.python.org/3/license.html

PyInstaller bootloader (the program file BandScreening.exe that starts the bundled Python)
  Licence: GPL-2.0-or-later with the PyInstaller bootloader exception, which allows the built
  program to be distributed under any licence.
  https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt

OpenSSL 3 (libcrypto-3, libssl-3; behind the standard modules hashlib and ssl)
  Licence: Apache License 2.0.  https://www.openssl.org/source/license.html

libffi (libffi-8; behind the standard module ctypes)
  Licence: MIT.  https://github.com/libffi/libffi/blob/master/LICENSE

bzip2 (behind the standard module bz2)
  Licence: bzip2 licence (BSD-style).  https://sourceware.org/bzip2/

XZ Utils / liblzma (behind the standard module lzma)
  Licence: 0BSD (earlier versions: public domain).  https://tukaani.org/xz/

zlib (inside the Python runtime)
  Licence: zlib licence.  https://zlib.net/zlib_license.html

Expat (behind the standard module pyexpat)
  Licence: MIT.  https://libexpat.github.io/

mpdecimal (behind the standard module decimal)
  Licence: BSD-2-Clause.  https://www.bytereef.org/mpdecimal/

Microsoft Visual C++ runtime (vcruntime140.dll, vcruntime140_1.dll; Windows only, as shipped
with Python for Windows)
  Licence: Microsoft Visual C++ redistributable licence terms (distributable with programs
  built with it).

Microsoft Universal C Runtime (ucrtbase.dll and the api-ms-win-*.dll forwarders; Windows only,
collected from the build machine: seen in the first Windows build of SPEC28 package 1)
  Licence: Microsoft redistributable terms of the Windows SDK / Universal CRT (distributable
  with programs that use it).

SQLite (sqlite3.dll; only if a build collects it)
  Licence: public domain.  https://www.sqlite.org/copyright.html

Apache ECharts 6.1.0 (physicroll/_resources/vendor/echarts.min.js; the charts of the result
pages, SPEC28 package 10.2: the first of the two vendored libraries the band app allows, each by a
written exception)
  Licence: Apache License 2.0; its NOTICE ships beside it.
  Files beside it: echarts.LICENSE, echarts.NOTICE (from the npm package echarts@6.1.0: LICENSE,
  NOTICE).  https://echarts.apache.org/
  A custom build made once with esbuild 0.25.0 from packaging/echarts/ (line, bar, scatter,
  heatmap and custom series; grid, tooltip, legend, dataZoom, markLine, markArea, aria,
  visualMap and title components; the SVG renderer). It bundles:
  - ZRender 6.1.0 (the drawing library of ECharts). Licence: BSD-3-Clause. File:
    zrender.LICENSE (from the npm package zrender@6.1.0: LICENSE).
  - tslib 2.3.0 (TypeScript's runtime helpers). Licence: 0BSD. File: tslib.LICENSE (from the
    npm package tslib@2.3.0: LICENSE.txt).
  - Parts of d3 that ECharts carries (named in ECharts' LICENSE). Licence: BSD-3-Clause. File:
    echarts.LICENSE-d3 (from the npm package echarts@6.1.0: licenses/LICENSE-d3).
  The page loads it from the app itself (/vendor/echarts.min.js); it fetches nothing.

three.js 0.183.2 (physicroll/_resources/vendor/three.min.js; the 3D view of the mill, issue 97,
SPEC28 amendment A13: the second of the two vendored libraries)
  Licence: MIT. File beside it: three.LICENSE (from the npm package three@0.183.2: LICENSE).
  https://threejs.org/
  Source: the npm registry tarball https://registry.npmjs.org/three/-/three-0.183.2.tgz
  (integrity sha512-di3BsL2FEQ1PA7Hcvn4fyJOlxRRgFYBpMTcyOgkwJIaDOdJMebEFPA+t98EvjuljDx4hNulAGwF6KIjtwI5jgQ==,
  pinned in packaging/three/package-lock.json).
  A custom build made once with esbuild 0.25.0 from packaging/three/ (the WebGL renderer, the
  scene, camera, lights, simple shapes and materials, and the picking the view needs), one file
  that sets window.THREE; SHA-256 of the built file:
  3a7ba10cbc3f4eccc4db8004e4bc9ef18b7efdbbb753e4c4db7bf56d04eca107.
  The page loads it from the app itself (/vendor/three.min.js), only when the 3D view is turned
  on; it fetches nothing.

The installer
  The installer is made with Inno Setup (https://jrsoftware.org/isinfo.php). Its licence lets
  the installer it makes be distributed freely; the Inno Setup project asks commercial users to
  buy a commercial licence, which the project owner does before the first release outside the
  pilot (SPEC28, open point O17).
