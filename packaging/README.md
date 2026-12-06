# Building the frozen band app and its Windows installer

SPEC28 package 1. The installed program is today's band app (`physicroll.band_app`) started by
`physicroll.band_desktop` and frozen with PyInstaller (a folder build, Python 3.12, no console
window), wrapped in an Inno Setup installer that installs for the current user only (no
administrator rights). `python -m physicroll.band_app`, the launch scripts and the wheel are
unchanged; the build tools are never a dependency of the wheel.

| File | What it is |
|---|---|
| `physicroll/band_desktop.py` | the desktop entry: data folder, default runs folder, log, window, quit route (desktop mode of `band_app.make_server`) |
| `packaging/windows/band_app_entry.py` | the frozen program's entry: `multiprocessing.freeze_support()` first, then `band_desktop.main()` |
| `packaging/windows/band-app.spec` | the PyInstaller spec (folder build, `console=False`, the worked examples, the package metadata, `build_info.json`) |
| `packaging/windows/band-app.iss` | the Inno Setup script (per-user install, Start menu entry, uninstaller) |
| `packaging/windows/smoke_installed.py` | the smoke test of the built or installed program (standard library only) |
| `packaging/build_info.py` | writes `build/build_info.json` (version, commit, build date, Python) |
| `packaging/build-requirements.txt` | the pinned build tools |
| `packaging/THIRD-PARTY-NOTICES.md` | the licences of what the installer carries |
| `.github/workflows/windows-app.yml` | the CI job that builds, installs, smoke-tests and keeps the installer |

## In CI

The workflow `Windows app` runs on every pull request, on a push to `main`, `dev/**` or
`claude/**` that touches one of the files above (or `band_app.py`, `band_app_assets.py`,
`pyproject.toml`), and by hand (`workflow_dispatch`). One job on `windows-latest`: a clean venv
with the pinned tools, `build_info.py`, PyInstaller, Inno Setup (`ISCC.exe` from the runner
image, found on `PATH`, through its uninstall registry key or in `Program Files (x86)\Inno Setup
6`; installed with Chocolatey at version 6.7.1 only if absent), then `smoke_installed.py
--installer`, which installs silently into a temporary folder, runs the checks S1 to S9 and
uninstalls. The installer is kept as the artifact `band-screening-setup-<version>-<commit>`
(90 days); the logs, the PyInstaller warnings file and the folder listing as
`frozen-app-diagnostics`. Sizes and times are in the job summary.

## Locally on Windows

From the repository root, in PowerShell, with Python 3.12 and Inno Setup 6 installed:

```
py -3.12 -m venv build\venv
build\venv\Scripts\python -m pip install -r packaging\build-requirements.txt
build\venv\Scripts\python -m pip install --no-deps .
build\venv\Scripts\python packaging\build_info.py
build\venv\Scripts\python -m PyInstaller packaging\windows\band-app.spec --noconfirm --clean
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=0.3.0.dev1 /DFileVersion=0.3.0.0 packaging\windows\band-app.iss
python packaging\windows\smoke_installed.py --installer build\installer\band-screening-setup-0.3.0.dev1.exe
```

The program is `dist\BandScreening\BandScreening.exe`; the installer
`build\installer\band-screening-setup-<version>.exe`. `build\` and `dist\` are ignored by git.

## Locally on Linux (the check before a push)

The same spec builds a Linux folder build (no installer, no Edge); the smoke test runs against
it with `--program`. Keep the build outside the repository:

```
S=/some/scratch/folder
python3.12 -m venv $S/venv
$S/venv/bin/pip install -r packaging/build-requirements.txt
mkdir -p $S/src && cp -r pyproject.toml LICENSE physicroll $S/src/ && \
    $S/venv/bin/pip install --no-deps $S/src
$S/venv/bin/python packaging/build_info.py --out $S/build/build_info.json
BAND_BUILD_INFO=$S/build/build_info.json $S/venv/bin/pyinstaller packaging/windows/band-app.spec \
    --noconfirm --clean --workpath $S/build/work --distpath $S/dist
python3 packaging/windows/smoke_installed.py --program $S/dist/BandScreening/BandScreening \
    --data-home $S/data --out $S/smoke
```

(`pip install --no-deps .` from the checkout would write `build/` and an `.egg-info` folder into
it; installing from a copy keeps the checkout clean.)

## What the program does

- Data folder: `%LOCALAPPDATA%\Band Screening` on Windows (`$XDG_DATA_HOME/band-screening` or
  `~/.local/share/band-screening` elsewhere) with `runs\` (the default runs folder) and `logs\`
  (`band-app.log`, 1 MB × 5, and `crash.log`). The uninstaller leaves it as it is.
- Options: `--runs-dir`, `--port` (default a free one), `--window auto|edge|browser|none`
  (`auto` is the default browser until the Edge trial of SPEC28 package 1 has passed on the
  runner and on a plant PC).
- It stops through `POST /api/quit` (desktop mode only; the page has no button for it yet, that
  is package 7), when the Edge app window closes (`--window edge`), or Ctrl-C / SIGTERM.
- When it stops during a run it ends the run's pool workers first (they run from the program
  folder and would hold its files); the next start lists that run as interrupted ("This run was
  interrupted: the app was closed before it finished. Start it again.").
- While it runs it holds a named mutex (`band_desktop.APP_MUTEX`, the installer's `AppMutex`):
  the installer and the uninstaller then ask the person to close it first; run silently, they
  stop without changing the installed program (smoke checks I3 and S7a).
- If the engine's process pool cannot start, the run is computed in one process and the log says
  `process pool failed` (SPEC28 O7). The smoke test fails then.

## Licences

`THIRD-PARTY-NOTICES.md` lists what the installer carries; it is shown by the installer after
the install. When the build collects a new binary (the CI log lists every `.dll`, `.pyd` and
`.exe`), add it there. Inno Setup asks commercial users to buy a licence (SPEC28 O17).
