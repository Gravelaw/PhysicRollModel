# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec of the band app (SPEC28 package 1): a folder build, no console window.

    python packaging/build_info.py
    pyinstaller packaging/windows/band-app.spec --noconfirm --clean

Output: ``dist/BandScreening/BandScreening.exe`` with its ``_internal`` folder (on Linux, for the
local check, the same without ``.exe``). ``BAND_BUILD_INFO`` names another ``build_info.json``
than ``build/build_info.json``. ``physicroll`` must be installed in the building Python
(``pip install --no-deps .``) so that its metadata is copied: the app reports its version, and
``LICENSE`` and ``NOTICE`` come along in its ``.dist-info`` folder.
"""
import json
import os
from pathlib import Path
import sys

from PyInstaller.utils.hooks import copy_metadata

ROOT = Path(SPECPATH).resolve().parents[1]          # noqa: F821 (SPECPATH is set by PyInstaller)
sys.path.insert(0, str(ROOT))
from physicroll.band_desktop import bundled_examples   # noqa: E402

# the program file and its folder keep their name (issue 99): an update over 0.3.0rc1 replaces the
# same BandScreening.exe, so nothing old is left and a shortcut a person made still works. What a
# person reads (Task Manager, the file's properties) is FileDescription and ProductName below
NAME = 'BandScreening'
BUILD_INFO = Path(os.environ.get('BAND_BUILD_INFO') or ROOT / 'build' / 'build_info.json')
INFO = json.loads(BUILD_INFO.read_text(encoding='utf-8'))

datas = [(str(ROOT / 'physicroll' / '_resources'), 'physicroll/_resources'),
         (str(BUILD_INFO), '.')]
datas += [(str(p), 'scenarios') for p in bundled_examples(ROOT)]   # the eleven worked examples (SPEC30 package 13)
datas += copy_metadata('physicroll')


def version_resource():
    """The Windows version resource from build_info.json (None on other systems)."""
    if sys.platform != 'win32':
        return None
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                     StringTable, VarFileInfo, VarStruct,
                                                     VSVersionInfo)
    nums = tuple(int(x) for x in INFO['file_version'].split('.'))
    strings = [StringStruct('CompanyName', 'PhysicRollModel'),
               StringStruct('FileDescription', 'PhysicRoll'),
               StringStruct('FileVersion', INFO['version']),
               StringStruct('InternalName', NAME),
               StringStruct('OriginalFilename', NAME + '.exe'),
               StringStruct('ProductName', 'PhysicRoll'),
               StringStruct('ProductVersion', INFO['version']),
               StringStruct('Comments', 'commit ' + INFO['commit'][:12] + ', built '
                            + INFO['build_date'])]
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=nums, prodvers=nums, mask=0x3f, flags=0x0, OS=0x40004,
                          fileType=0x1, subtype=0x0, date=(0, 0)),
        kids=[StringFileInfo([StringTable('040904B0', strings)]),
              VarFileInfo([VarStruct('Translation', [0x0409, 1200])])])


a = Analysis(                                           # noqa: F821
    [str(ROOT / 'packaging' / 'windows' / 'band_app_entry.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', '_tkinter'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)                                       # noqa: F821

exe = EXE(                                              # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=version_resource(),
)
coll = COLLECT(                                         # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=NAME,
)
